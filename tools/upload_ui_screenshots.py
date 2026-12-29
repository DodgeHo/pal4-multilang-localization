#!/usr/bin/env python3
"""Upload representative Chinese UI reference PNGs to Crowdin API v2 Screenshots and tag UI_* strings."""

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
DEFAULT_UI_DIR = "多语言制作包_2.0.7"


def api_request(session: requests.Session, method: str, url: str, **kwargs: Any) -> requests.Response:
    for attempt in range(5):
        resp = session.request(method, url, timeout=45, **kwargs)
        if resp.status_code == 429:
            time.sleep(min(30, 2 ** attempt))
            continue
        return resp
    return resp


def fetch_ui_string_ids(session: requests.Session, project_id: str) -> dict[str, int]:
    id_map: dict[str, int] = {}
    offset = 0
    limit = 500
    while True:
        resp = api_request(session, "GET", f"{API_BASE}/projects/{project_id}/strings?limit={limit}&offset={offset}")
        resp.raise_for_status()
        batch = resp.json().get("data", [])
        if not batch:
            break
        for row in batch:
            ident = row["data"].get("identifier", "")
            if ident.startswith("UI_"):
                id_map[ident] = int(row["data"]["id"])
        if len(batch) < limit:
            break
        offset += limit
    return id_map


def main() -> None:
    parser = argparse.ArgumentParser(description="Upload UI reference screenshots to Crowdin API v2.")
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--workspace-root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--project-id", default=os.environ.get("CROWDIN_PROJECT_ID", ""))
    parser.add_argument("--state-file", type=Path, default=Path(".crowdin_screenshots_state.json"))
    parser.add_argument("--dry-run", action="store_true", help="Verify all reference PNG paths without API calls.")
    args = parser.parse_args()

    repo = args.repo_root.resolve()
    ws = args.workspace_root.resolve()
    tile_map = json.loads((repo / "metadata" / "ui_tile_map.json").read_text(encoding="utf-8"))
    ref_dir = ws / DEFAULT_UI_DIR / "02 中文参考"

    missing_pngs: list[tuple[str, str]] = []
    ready: list[tuple[str, Path, str]] = []
    for g in tile_map:
        png = ref_dir / f"{g['first_id']}.png"
        if not png.exists():
            missing_pngs.append((g["key"], str(png)))
        else:
            ready.append((g["key"], png, g["text"]))

    if args.dry_run:
        print("=== SCREENSHOT UPLOAD DRY RUN ===")
        print(f"UI entries in ui_tile_map.json : {len(tile_map)}")
        print(f"Reference PNGs found           : {len(ready)}")
        print(f"Reference PNGs missing         : {len(missing_pngs)}")
        if missing_pngs:
            for k, p in missing_pngs[:10]:
                print(f"  MISS: {k} -> {p}", file=sys.stderr)
            sys.exit(1)
        print("Dry run PASS. No network requests were sent.")
        return

    token = os.environ.get("CROWDIN_PERSONAL_TOKEN", "").strip()
    if not token:
        sys.exit("ERROR: Set CROWDIN_PERSONAL_TOKEN environment variable.")
    if not args.project_id:
        sys.exit("ERROR: Set CROWDIN_PROJECT_ID environment variable or pass --project-id.")

    state: dict[str, int] = {}
    if args.state_file.exists():
        state = json.loads(args.state_file.read_text(encoding="utf-8"))

    session = requests.Session()
    session.headers.update({"Authorization": f"Bearer {token}"})

    ui_ids = fetch_ui_string_ids(session, args.project_id)
    print(f"Found {len(ui_ids)} UI_* strings on Crowdin.")

    uploaded = 0
    for key, png, text in ready:
        if key in state:
            continue
        sid = ui_ids.get(key)
        if not sid:
            print(f"  [MISS string] {key} not found on Crowdin", file=sys.stderr)
            continue

        # 1. Upload PNG to Crowdin storage
        r_store = api_request(
            session,
            "POST",
            f"{API_BASE}/storages",
            headers={"Crowdin-API-FileName": f"{key}.png", "Content-Type": "application/octet-stream"},
            data=png.read_bytes(),
        )
        r_store.raise_for_status()
        storage_id = r_store.json()["data"]["id"]

        # 2. Create screenshot
        r_sc = api_request(
            session,
            "POST",
            f"{API_BASE}/projects/{args.project_id}/screenshots",
            headers={"Content-Type": "application/json"},
            json={"storageId": storage_id, "name": f"{key}_{png.name}", "autoTag": False},
        )
        r_sc.raise_for_status()
        sc_id = r_sc.json()["data"]["id"]

        # 3. Tag screenshot to UI_* stringId
        r_tag = api_request(
            session,
            "POST",
            f"{API_BASE}/projects/{args.project_id}/screenshots/{sc_id}/tags",
            headers={"Content-Type": "application/json"},
            json=[{"stringId": sid}],
        )
        r_tag.raise_for_status()
        state[key] = sc_id
        uploaded += 1
        args.state_file.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"  [{uploaded}] uploaded & tagged {key} ({text})")

    print(f"Done: uploaded {uploaded} screenshots (total tracked: {len(state)}).")


if __name__ == "__main__":
    main()
