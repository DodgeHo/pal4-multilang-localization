#!/usr/bin/env python3
"""Upload OpenPAL4 source catalogs and initial 4-language translations to Crowdin API v2."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

import requests

API_BASE = "https://api.crowdin.com/api/v2"
TARGET_LANGUAGES = ["zh-TW", "en", "ja", "it"]
DEFAULT_BRANCH = "main"
DEFAULT_EXPORT_PATTERN = "/locales/%locale%/openpal4/%original_file_name%"


def api_request(
    session: requests.Session,
    method: str,
    url: str,
    **kwargs: Any,
) -> requests.Response:
    last_exc: Exception | None = None
    resp: requests.Response | None = None
    for attempt in range(6):
        try:
            resp = session.request(method, url, timeout=60, **kwargs)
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
        if resp.status_code >= 500 and attempt < 4:
            wait = min(15, 2 ** attempt)
            print(f"  [{resp.status_code} retry {attempt + 1}] sleeping {wait}s...", file=sys.stderr, flush=True)
            time.sleep(wait)
            continue
        return resp
    if last_exc is not None:
        raise last_exc
    assert resp is not None
    return resp


def upload_storage(session: requests.Session, filename: str, payload: bytes) -> int:
    resp = api_request(
        session,
        "POST",
        f"{API_BASE}/storages",
        headers={
            "Crowdin-API-FileName": filename,
            "Content-Type": "application/octet-stream",
        },
        data=payload,
    )
    if not resp.ok:
        raise RuntimeError(f"POST /storages failed ({resp.status_code}) for {filename}: {resp.text[:400]}")
    return int(resp.json()["data"]["id"])


def list_all(session: requests.Session, url_base: str, limit: int = 100) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    offset = 0
    while True:
        sep = "&" if "?" in url_base else "?"
        resp = api_request(session, "GET", f"{url_base}{sep}limit={limit}&offset={offset}")
        resp.raise_for_status()
        batch = resp.json().get("data", [])
        if not batch:
            break
        items.extend(row["data"] for row in batch)
        if len(batch) < limit:
            break
        offset += limit
    return items


def upload_translation(
    session: requests.Session,
    project_id: str,
    language_id: str,
    file_id: int,
    filename: str,
    payload: bytes,
) -> dict[str, Any]:
    storage_id = upload_storage(session, filename, payload)
    body = {
        "storageId": storage_id,
        "fileId": file_id,
        "importEqSuggestions": True,
        "autoApproveImported": False,
        "addToTm": True,
    }
    resp = api_request(
        session,
        "POST",
        f"{API_BASE}/projects/{project_id}/translations/{language_id}",
        json=body,
    )
    if resp.ok:
        return resp.json().get("data", {})

    # Fallback to async /translations/imports if legacy endpoint is unavailable
    if resp.status_code in (404, 405, 410):
        print(f"  [fallback] POST /translations/{language_id} returned {resp.status_code}; trying /translations/imports", flush=True)
        imp_body = {
            "storageId": storage_id,
            "languageIds": [language_id],
            "fileId": file_id,
            "importEqSuggestions": True,
            "autoApproveImported": False,
        }
        r2 = api_request(session, "POST", f"{API_BASE}/projects/{project_id}/translations/imports", json=imp_body)
        if not r2.ok:
            raise RuntimeError(f"Fallback import failed ({r2.status_code}) for {filename} [{language_id}]: {r2.text[:400]}")
        imp_id = int(r2.json()["data"]["identifier"])
        for _ in range(30):
            time.sleep(1)
            rs = api_request(session, "GET", f"{API_BASE}/projects/{project_id}/translations/imports/{imp_id}")
            rs.raise_for_status()
            st = rs.json()["data"]
            status = st.get("status")
            if status == "finished":
                return st
            if status == "failed":
                raise RuntimeError(f"Translation import failed for {filename} [{language_id}]: {st}")
        raise RuntimeError(f"Translation import timed out for {filename} [{language_id}]")

    raise RuntimeError(f"POST /translations/{language_id} failed ({resp.status_code}) for {filename}: {resp.text[:400]}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Upload OpenPAL4 sources and initial translations to Crowdin API v2.")
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--project-id", default=os.environ.get("CROWDIN_PROJECT_ID", ""))
    parser.add_argument("--branch-name", default=DEFAULT_BRANCH)
    parser.add_argument("--export-pattern", default=DEFAULT_EXPORT_PATTERN)
    parser.add_argument("--languages", nargs="+", default=TARGET_LANGUAGES)
    parser.add_argument("--skip-translations", action="store_true", help="Only upload source files.")
    parser.add_argument("--verify-only", action="store_true", help="Only inspect Crowdin progress without uploading.")
    parser.add_argument("--dry-run", action="store_true", help="Verify local files without network calls.")
    args = parser.parse_args()

    repo = args.repo_root.resolve()
    src_dir = repo / "source" / "zh-CN" / "openpal4"
    src_files = sorted(src_dir.glob("*.json"))
    if not src_files:
        sys.exit(f"ERROR: No source JSON files in {src_dir}")

    print(f"Source files ({len(src_files)}): {[p.name for p in src_files]}")
    for p in src_files:
        data = json.loads(p.read_text(encoding="utf-8"))
        print(f"  source {p.name}: {len(data)} keys")
        for lang in args.languages:
            if args.skip_translations:
                continue
            loc = repo / "locales" / lang / "openpal4" / p.name
            if not loc.exists():
                sys.exit(f"ERROR: Missing target file {loc}")
            loc_data = json.loads(loc.read_text(encoding="utf-8"))
            if set(loc_data.keys()) != set(data.keys()):
                sys.exit(f"ERROR: Key mismatch between {p.name} and {loc}")

    if args.dry_run:
        print("Dry run PASS. No network requests were sent.")
        return

    token = os.environ.get("CROWDIN_PERSONAL_TOKEN", "").strip()
    if not token:
        sys.exit("ERROR: Set CROWDIN_PERSONAL_TOKEN environment variable.")
    if not args.project_id:
        sys.exit("ERROR: Set CROWDIN_PROJECT_ID environment variable or pass --project-id.")

    session = requests.Session()
    session.headers.update({"Authorization": f"Bearer {token}"})

    project_id = args.project_id.strip()
    proj_resp = api_request(session, "GET", f"{API_BASE}/projects/{project_id}")
    proj_resp.raise_for_status()
    proj = proj_resp.json()["data"]
    print(f"Project: {proj.get('identifier')} | source={proj.get('sourceLanguageId')} | targets={proj.get('targetLanguageIds')}")

    if not args.skip_translations:
        enabled = set(proj.get("targetLanguageIds", []))
        missing_langs = [l for l in args.languages if l not in enabled]
        if missing_langs:
            sys.exit(f"ERROR: Target language(s) not enabled in Crowdin project: {missing_langs}")

    branches = list_all(session, f"{API_BASE}/projects/{project_id}/branches")
    branch = next((b for b in branches if b.get("name") == args.branch_name), None)
    if not branch:
        sys.exit(f"ERROR: Branch '{args.branch_name}' not found in Crowdin. Available: {[b.get('name') for b in branches]}")
    branch_id = int(branch["id"])
    print(f"Branch: {branch['name']} (id={branch_id})")

    dirs = list_all(session, f"{API_BASE}/projects/{project_id}/directories")
    zh_cn_path = f"/{args.branch_name}/source/zh-CN"
    zh_cn_dir = next((d for d in dirs if d.get("path") == zh_cn_path), None)
    if not zh_cn_dir:
        sys.exit(f"ERROR: Directory '{zh_cn_path}' not found in Crowdin.")
    zh_cn_dir_id = int(zh_cn_dir["id"])

    openpal4_path = f"/{args.branch_name}/source/zh-CN/openpal4"
    openpal4_dir = next((d for d in dirs if d.get("path") == openpal4_path), None)
    if args.verify_only:
        if not openpal4_dir:
            sys.exit(f"ERROR: Directory '{openpal4_path}' not found in Crowdin.")
        openpal4_dir_id = int(openpal4_dir["id"])
    elif openpal4_dir:
        openpal4_dir_id = int(openpal4_dir["id"])
        print(f"Directory exists: {openpal4_path} (id={openpal4_dir_id})")
    else:
        dir_resp = api_request(
            session,
            "POST",
            f"{API_BASE}/projects/{project_id}/directories",
            json={
                "name": "openpal4",
                "directoryId": zh_cn_dir_id,
                "title": "OpenPAL4 Launcher, Game UI & Tools",
            },
        )
        if not dir_resp.ok:
            raise RuntimeError(f"Failed to create openpal4 directory ({dir_resp.status_code}): {dir_resp.text[:400]}")
        openpal4_dir_id = int(dir_resp.json()["data"]["id"])
        print(f"Created directory: {openpal4_path} (id={openpal4_dir_id})")

    existing_files = list_all(session, f"{API_BASE}/projects/{project_id}/files")
    files_by_name = {
        f["name"]: f
        for f in existing_files
        if f.get("directoryId") == openpal4_dir_id
    }

    file_ids: dict[str, int] = {}
    if not args.verify_only:
        for src_path in src_files:
            name = src_path.name
            payload = src_path.read_bytes()
            storage_id = upload_storage(session, name, payload)
            existing = files_by_name.get(name)
            if existing:
                file_id = int(existing["id"])
                upd = api_request(
                    session,
                    "PUT",
                    f"{API_BASE}/projects/{project_id}/files/{file_id}",
                    json={
                        "storageId": storage_id,
                        "name": name,
                        "updateOption": "keep_translations_and_approvals",
                    },
                )
                if not upd.ok:
                    raise RuntimeError(f"PUT file {name} failed ({upd.status_code}): {upd.text[:400]}")
                print(f"Updated source file: {name} (fileId={file_id})")
            else:
                crt = api_request(
                    session,
                    "POST",
                    f"{API_BASE}/projects/{project_id}/files",
                    json={
                        "storageId": storage_id,
                        "name": name,
                        "directoryId": openpal4_dir_id,
                        "title": f"OpenPAL4 {name}",
                        "type": "chrome",
                        "exportOptions": {"exportPattern": args.export_pattern},
                    },
                )
                if not crt.ok:
                    raise RuntimeError(f"POST file {name} failed ({crt.status_code}): {crt.text[:400]}")
                file_id = int(crt.json()["data"]["id"])
                print(f"Created source file: {name} (fileId={file_id})")
            file_ids[name] = file_id

            if not args.skip_translations:
                for lang in args.languages:
                    loc_path = repo / "locales" / lang / "openpal4" / name
                    res = upload_translation(session, project_id, lang, file_id, name, loc_path.read_bytes())
                    print(f"  Uploaded {lang} -> {name} (fileId={file_id}): {res}")
    else:
        for src_path in src_files:
            if src_path.name in files_by_name:
                file_ids[src_path.name] = int(files_by_name[src_path.name]["id"])

    print("\n=== Crowdin Read-Back Verification ===")
    refreshed_files = list_all(session, f"{API_BASE}/projects/{project_id}/files")
    refreshed_by_name = {
        f["name"]: f
        for f in refreshed_files
        if f.get("directoryId") == openpal4_dir_id
    }

    all_ok = True
    for src_path in src_files:
        name = src_path.name
        info = refreshed_by_name.get(name)
        if not info:
            print(f"FAIL: missing source file {name} in /{args.branch_name}/source/zh-CN/openpal4")
            all_ok = False
            continue
        file_id = int(info["id"])
        export_pat = info.get("exportOptions", {}).get("exportPattern")
        print(f"File {name}: id={file_id}, type={info.get('type')}, exportPattern={export_pat}")
        prog_resp = api_request(
            session,
            "GET",
            f"{API_BASE}/projects/{project_id}/files/{file_id}/languages/progress?limit=50",
        )
        prog_resp.raise_for_status()
        prog_by_lang = {
            row["data"]["languageId"]: row["data"]
            for row in prog_resp.json().get("data", [])
        }
        for lang in TARGET_LANGUAGES:
            p = prog_by_lang.get(lang)
            if not p:
                print(f"  {lang}: NO PROGRESS RECORD")
                all_ok = False
                continue
            tp = int(p.get("translationProgress", 0))
            ap = int(p.get("approvalProgress", 0))
            phrases_obj = p.get("phrases") or {}
            phrases = int(phrases_obj.get("total", 0)) if isinstance(phrases_obj, dict) else int(phrases_obj)
            translated = int(phrases_obj.get("translated", 0)) if isinstance(phrases_obj, dict) else 0
            approved = int(phrases_obj.get("approved", 0)) if isinstance(phrases_obj, dict) else 0
            print(f"  {lang}: translated={translated}/{phrases} ({tp}%), approved={approved}/{phrases} ({ap}%)")
            if translated != phrases or phrases == 0:
                all_ok = False

    if not all_ok:
        sys.exit("Verification FAILED: not all target languages are 100% translated.")
    print("Verification PASS: all 3 OpenPAL4 files uploaded with 100% initial translations across zh-TW, en, ja, it.")


if __name__ == "__main__":
    main()
