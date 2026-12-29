#!/usr/bin/env python3
"""Export locales/<lang>/ Chrome JSON files back to flat CSVs compatible with PAL4 mod build scripts."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


def load_group(directory: Path) -> dict[str, tuple[str, str]]:
    """Return {key: (stem, message)} across all JSON files in directory."""
    out: dict[str, tuple[str, str]] = {}
    if not directory.is_dir():
        return out
    for p in sorted(directory.glob("*.json")):
        data = json.loads(p.read_text(encoding="utf-8"))
        for k, v in data.items():
            out[k] = (p.stem, v.get("message", ""))
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Export Crowdin locale JSONs to flat PAL4 mod CSVs.")
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--locale", required=True, help="Target locale folder under locales/ (e.g. en, zh-TW, ja).")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory for exported CSVs.")
    args = parser.parse_args()

    repo = args.repo_root.resolve()
    src_root = repo / "source" / "zh-CN"
    loc_root = repo / "locales" / args.locale
    if not loc_root.is_dir():
        raise SystemExit(f"Locale directory not found: {loc_root}")

    args.out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Dialogue CSV (9,532 rows)
    src_dlg = load_group(src_root / "dialogue")
    loc_dlg = load_group(loc_root / "dialogue")
    dlg_out = args.out_dir / f"03_对白_{args.locale}.csv"
    dlg_keys = sorted(src_dlg.keys())
    with dlg_out.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "文件", "中文", "译文"])
        for k in dlg_keys:
            stem, zh = src_dlg[k]
            tr = loc_dlg.get(k, (stem, ""))[1]
            w.writerow([k, f"{stem}.csb", zh, tr])

    # 2. Database CSV (4,875 rows, escaping real newlines to literal \n)
    loc_db = load_group(loc_root / "database")
    db_out = args.out_dir / f"04_数据库文本_{args.locale}.csv"
    src_db_meta: dict[str, tuple[str, str, str]] = {}
    for p in sorted((src_root / "database").glob("*.json")):
        data = json.loads(p.read_text(encoding="utf-8"))
        for k, v in data.items():
            desc = v.get("description", "")
            tbl, fld = p.stem, k
            for part in desc.split(" | "):
                if part.startswith("Table: "):
                    tbl = part[len("Table: ") :]
                elif part.startswith("Field: "):
                    fld = part[len("Field: ") :]
            src_db_meta[k] = (tbl, fld, v.get("message", ""))

    with db_out.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "表", "字段", "中文", "译文"])
        for k in sorted(src_db_meta.keys()):
            tbl, fld, zh = src_db_meta[k]
            tr = loc_db.get(k, ("", ""))[1]
            w.writerow([k, tbl, fld, zh.replace("\n", "\\n"), tr.replace("\n", "\\n")])

    # 3. UI CSV (expanded back to 266 tiles matching 多语言制作包_2.0.7/翻译对照表.csv)
    tile_map = json.loads((repo / "metadata" / "ui_tile_map.json").read_text(encoding="utf-8"))
    ui_loc_path = loc_root / "ui" / "ui_labels.json"
    ui_loc = json.loads(ui_loc_path.read_text(encoding="utf-8")) if ui_loc_path.exists() else {}
    ui_rows: list[tuple[str, str, str, str, str, str]] = []
    for g in tile_map:
        tr = ui_loc.get(g["key"], {}).get("message", "")
        for t in g["tiles"]:
            ui_rows.append((t["id"], g["text"], tr, g["group"], t["state"], t["resource_key"]))
    ui_rows.sort(key=lambda x: x[0])

    ui_out = args.out_dir / f"翻译对照表_{args.locale}.csv"
    with ui_out.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["编号", "原文", "译文", "类别", "状态", "资源键"])
        w.writerows(ui_rows)

    print(f"Exported {args.locale} to {args.out_dir}:")
    print(f"  {dlg_out.name}: {len(dlg_keys)} rows")
    print(f"  {db_out.name}: {len(src_db_meta)} rows")
    print(f"  {ui_out.name}: {len(ui_rows)} rows")


if __name__ == "__main__":
    main()
