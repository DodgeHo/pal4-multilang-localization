#!/usr/bin/env python3
"""Upload AI English proofreading items to Crowdin API v2 as non-destructive suggestions and comments."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any

import requests

API_BASE = "https://api.crowdin.com/api/v2"
TAG_RE = re.compile(r"</?[a-zA-Z0-9_]+(?:\s+[^>]*)?>")


def load_key_map(root: Path) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for p in sorted(root.rglob("*.json")):
        data = json.loads(p.read_text(encoding="utf-8"))
        for k, v in data.items():
            mapping[k] = v["message"]
    return mapping


def api_request(
    session: requests.Session,
    method: str,
    url: str,
    **kwargs: Any,
) -> requests.Response:
    last_exc: Exception | None = None
    for attempt in range(8):
        try:
            resp = session.request(method, url, timeout=30, **kwargs)
        except requests.RequestException as exc:
            last_exc = exc
            wait = min(20, 2 ** min(attempt, 4))
            print(f"  [net retry {attempt + 1}] {type(exc).__name__}, sleeping {wait}s...", file=sys.stderr, flush=True)
            time.sleep(wait)
            continue
        if resp.status_code == 429:
            wait = min(30, 2 ** attempt)
            print(f"  [429] rate-limited, sleeping {wait}s...", file=sys.stderr, flush=True)
            time.sleep(wait)
            continue
        return resp
    if last_exc is not None:
        raise last_exc
    return resp


def fetch_string_id_map(session: requests.Session, project_id: str) -> dict[str, int]:
    """Fetch paginated Crowdin strings and return {identifier: stringId}."""
    id_map: dict[str, int] = {}
    offset = 0
    limit = 500
    while True:
        url = f"{API_BASE}/projects/{project_id}/strings?limit={limit}&offset={offset}"
        resp = api_request(session, "GET", url)
        resp.raise_for_status()
        batch = resp.json().get("data", [])
        if not batch:
            break
        for row in batch:
            d = row["data"]
            ident = d.get("identifier")
            if ident:
                id_map[ident] = int(d["id"])
        if len(batch) < limit:
            break
        offset += limit
    return id_map


def run_dry_run(repo: Path, items: list[dict[str, Any]]) -> None:
    src_map = load_key_map(repo / "source" / "zh-CN")
    en_map = load_key_map(repo / "locales" / "en")

    missing_src = [it["id"] for it in items if it["id"] not in src_map]
    missing_en = [it["id"] for it in items if it["id"] not in en_map]
    primary_posts = 0
    alt_posts = 0
    primary_tag_warns = 0
    alt_tag_warns = 0

    for it in items:
        src_tags = TAG_RE.findall(src_map.get(it["id"], ""))
        orig_en = it.get("orig_en", "")
        sug = (it.get("suggestion") or "").strip()
        alt = (it.get("alt_suggestion") or "").strip()
        if sug and sug != orig_en:
            primary_posts += 1
            if TAG_RE.findall(sug) != src_tags:
                primary_tag_warns += 1
        if alt and alt != orig_en and alt != sug:
            alt_posts += 1
            if TAG_RE.findall(alt) != src_tags:
                alt_tag_warns += 1

    print("=== DRY RUN SUMMARY ===")
    print(f"Total AI review items       : {len(items)}")
    print(f"Missing in source/zh-CN     : {len(missing_src)}")
    print(f"Missing in locales/en       : {len(missing_en)}")
    print(f"Primary suggestions to post : {primary_posts} (tag mismatches vs zh-CN: {primary_tag_warns})")
    print(f"Alt suggestions to post     : {alt_posts} (tag mismatches vs zh-CN: {alt_tag_warns})")
    print(f"Comments/issues to post     : {len(items)}")
    if missing_src:
        print(f"ERROR: missing source IDs: {missing_src[:10]}", file=sys.stderr)
        sys.exit(1)
    print("Dry run PASS. No network requests were sent.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Import AI review suggestions & comments into Crowdin API v2.")
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--data", type=Path, default=None, help="Path to en_ai_review_1784.json")
    parser.add_argument("--project-id", default=os.environ.get("CROWDIN_PROJECT_ID", ""))
    parser.add_argument("--language-id", default="en")
    parser.add_argument("--state-file", type=Path, default=Path(".crowdin_ai_review_state.json"))
    parser.add_argument("--as-issue", action="store_true", help="Post notes as unresolved Crowdin issues instead of comments.")
    parser.add_argument("--limit", type=int, default=0, help="Process at most N items (0 = all).")
    parser.add_argument("--dry-run", action="store_true", help="Validate locally without sending API requests.")
    args = parser.parse_args()

    repo = args.repo_root.resolve()
    data_path = (args.data or (repo / "data" / "en_ai_review_1784.json")).resolve()
    bundle = json.loads(data_path.read_text(encoding="utf-8"))
    items: list[dict[str, Any]] = bundle["items"]
    if args.limit > 0:
        items = items[: args.limit]

    if args.dry_run:
        run_dry_run(repo, items)
        return

    token = os.environ.get("CROWDIN_PERSONAL_TOKEN", "").strip()
    if not token:
        sys.exit("ERROR: Set CROWDIN_PERSONAL_TOKEN environment variable before running live mode.")
    if not args.project_id:
        sys.exit("ERROR: Set CROWDIN_PROJECT_ID environment variable or pass --project-id.")

    state: dict[str, dict[str, bool]] = {}
    if args.state_file.exists():
        state = json.loads(args.state_file.read_text(encoding="utf-8"))

    session = requests.Session()
    session.headers.update({"Authorization": f"Bearer {token}", "Content-Type": "application/json"})

    print(f"Fetching Crowdin string IDs for project {args.project_id}...")
    str_map = fetch_string_id_map(session, args.project_id)
    print(f"Loaded {len(str_map)} strings from Crowdin.")

    posted_sug = 0
    posted_alt = 0
    posted_cmt = 0
    skipped = 0
    missing = 0

    for idx, it in enumerate(items, 1):
        rid = it["id"]
        rec_key = f"{rid}:{it['batch']}:{it['issue_type']}"
        st = state.setdefault(rec_key, {})
        if st.get("done"):
            skipped += 1
            continue

        sid = str_map.get(rid)
        if not sid:
            missing += 1
            print(f"  [MISS] {rid} not found on Crowdin", file=sys.stderr)
            continue

        orig_en = it.get("orig_en", "")
        sug = (it.get("suggestion") or "").strip()
        alt = (it.get("alt_suggestion") or "").strip()

        if sug and sug != orig_en and not st.get("sug"):
            r = api_request(
                session,
                "POST",
                f"{API_BASE}/projects/{args.project_id}/translations",
                json={"stringId": sid, "languageId": args.language_id, "text": sug},
            )
            if r.status_code in (200, 201):
                st["sug"] = True
                posted_sug += 1
            elif r.status_code in (400, 409):
                # Identical translation may already exist on Crowdin
                st["sug"] = True
            else:
                print(f"  [ERR sug] {rid}: {r.status_code} {r.text[:200]}", file=sys.stderr)

        if alt and alt != orig_en and alt != sug and not st.get("alt"):
            r = api_request(
                session,
                "POST",
                f"{API_BASE}/projects/{args.project_id}/translations",
                json={"stringId": sid, "languageId": args.language_id, "text": alt},
            )
            if r.status_code in (200, 201):
                st["alt"] = True
                posted_alt += 1
            elif r.status_code in (400, 409):
                st["alt"] = True
            else:
                print(f"  [ERR alt] {rid}: {r.status_code} {r.text[:200]}", file=sys.stderr)

        if not st.get("cmt"):
            payload: dict[str, Any] = {
                "stringId": sid,
                "targetLanguageId": args.language_id,
                "text": f"[AI Proofread · {it['severity']} · {it['issue_type']}]\n{it['note']}",
                "type": "issue" if args.as_issue else "comment",
            }
            if args.as_issue:
                payload["issueType"] = "translation_mistake"
            r = api_request(
                session,
                "POST",
                f"{API_BASE}/projects/{args.project_id}/comments",
                json=payload,
            )
            if r.status_code in (200, 201):
                st["cmt"] = True
                posted_cmt += 1
            else:
                print(f"  [ERR cmt] {rid}: {r.status_code} {r.text[:200]}", file=sys.stderr)

        if st.get("cmt") and (not sug or sug == orig_en or st.get("sug")) and (not alt or alt == orig_en or alt == sug or st.get("alt")):
            st["done"] = True

        if idx % 25 == 0:
            args.state_file.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"  progress {idx}/{len(items)}: sug={posted_sug}, alt={posted_alt}, cmt={posted_cmt}, skip={skipped}")

    args.state_file.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Done: sug={posted_sug}, alt={posted_alt}, cmt={posted_cmt}, skipped={skipped}, missing={missing}")


if __name__ == "__main__":
    main()
