#!/usr/bin/env python3
"""Crop English 0.7.0 UI slices using SD .imageset XML definitions and build contact sheets."""

from __future__ import annotations

import argparse
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

STATE_SUFFIX_RE = re.compile(r"(1|2|3|4|no)$")
DEFAULT_UI_DIR = "多语言制作包_2.0.7"


def load_imageset_boxes(workspace_root: Path) -> dict[str, tuple[str, int, int, int, int]]:
    """Parse SD .imageset XML files into {imageset|image: (rel_png, x, y, w, h)}."""
    boxes: dict[str, tuple[str, int, int, int, int]] = {}
    candidate_dirs = [
        workspace_root / "公用" / "gamedata" / "ui" / "imagesets",
        workspace_root / "简中" / "gamedata" / "ui" / "imagesets",
    ]
    for imageset_dir in candidate_dirs:
        if not imageset_dir.is_dir():
            continue
        for xml_path in sorted(imageset_dir.glob("*.imageset")):
            root = ET.parse(xml_path).getroot()
            iname = root.attrib.get("Name", "")
            imgfile = root.attrib.get("Imagefile", "").replace("\\", "/")
            if imgfile.lower().startswith("gamedata/"):
                imgfile = imgfile[len("gamedata/") :]
            for im in root.findall("Image"):
                key = f"{iname}|{im.attrib['Name']}"
                boxes[key] = (
                    imgfile,
                    int(im.attrib["XPos"]),
                    int(im.attrib["YPos"]),
                    int(im.attrib["Width"]),
                    int(im.attrib["Height"]),
                )
    return boxes


def group_ui_items(ui_items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Group 266 UI tiles into 131 logical controls preserving first-appearance order."""
    groups_map: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    order: list[tuple[str, str, str]] = []
    for item in ui_items:
        base_key = STATE_SUFFIX_RE.sub("", item["key"])
        gkey = (item.get("atlas", ""), item.get("text", ""), base_key)
        if gkey not in groups_map:
            groups_map[gkey] = []
            order.append(gkey)
        groups_map[gkey].append(item)

    logical: list[dict[str, Any]] = []
    for gkey in order:
        tiles = groups_map[gkey]
        first = tiles[0]
        logical.append(
            {
                "key": f"UI_{first['id']}",
                "first_id": first["id"],
                "text": first.get("text", ""),
                "group": first.get("group", ""),
                "atlas": first.get("atlas", ""),
                "rect": first.get("rect", []),
                "areas": first.get("areas", []),
                "windows": first.get("windows", []),
                "layouts": first.get("layouts", []),
                "tiles": [
                    {
                        "id": t["id"],
                        "state": t.get("state", ""),
                        "resource_key": t.get("key", ""),
                        "ref": t.get("ref", ""),
                        "box": t.get("box", []),
                    }
                    for t in tiles
                ],
            }
        )
    return logical


def list_standalone_en_ui(workspace_root: Path) -> list[str]:
    """List standalone English UI PNG files outside imagesets."""
    en_ui = workspace_root / "英语" / "gamedata" / "ui"
    found: list[str] = []
    combat_over = en_ui / "CombatOver.PNG"
    if combat_over.exists():
        found.append("ui/CombatOver.PNG")
    minimap_dir = en_ui / "minimapIcon"
    if minimap_dir.is_dir():
        for p in sorted(minimap_dir.iterdir()):
            if p.suffix.lower() == ".png":
                found.append(f"ui/minimapIcon/{p.name}")
    return found


def load_label_font(workspace_root: Path, size: int = 16) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        workspace_root / "fonts" / "noto-serif-sc" / "NotoSerifSC_400Regular.ttf",
        Path(r"C:\Windows\Fonts\msyh.ttc"),
        Path(r"C:\Windows\Fonts\simhei.ttf"),
        Path(r"C:\Windows\Fonts\arial.ttf"),
    ]
    for path in candidates:
        if path.exists():
            try:
                return ImageFont.truetype(str(path), size)
            except OSError:
                continue
    return ImageFont.load_default()


def render_contact_sheets(
    matched_records: list[dict[str, Any]],
    workspace_root: Path,
    out_dir: Path,
    cols: int = 3,
    rows_per_sheet: int = 11,
) -> list[Path]:
    """Render cropped English 0.7.0 UI slices onto dark-background numbered contact sheets."""
    out_dir.mkdir(parents=True, exist_ok=True)
    cell_w, cell_h = 520, 148
    pad = 12
    header_h = 28
    per_sheet = cols * rows_per_sheet
    font = load_label_font(workspace_root, 15)
    small_font = load_label_font(workspace_root, 13)
    en_gd = workspace_root / "英语" / "gamedata"
    atlas_cache: dict[str, Image.Image] = {}
    written: list[Path] = []

    def get_atlas(rel_path: str) -> Image.Image:
        if rel_path not in atlas_cache:
            atlas_cache[rel_path] = Image.open(en_gd / rel_path).convert("RGBA")
        return atlas_cache[rel_path]

    total_sheets = (len(matched_records) + per_sheet - 1) // per_sheet
    for sheet_idx in range(total_sheets):
        batch = matched_records[sheet_idx * per_sheet : (sheet_idx + 1) * per_sheet]
        sheet_rows = (len(batch) + cols - 1) // cols
        canvas_w = pad + cols * (cell_w + pad)
        canvas_h = pad + sheet_rows * (cell_h + pad)
        canvas = Image.new("RGB", (canvas_w, canvas_h), (20, 23, 30))
        draw = ImageDraw.Draw(canvas)

        for i, rec in enumerate(batch):
            r = i // cols
            c = i % cols
            x0 = pad + c * (cell_w + pad)
            y0 = pad + r * (cell_h + pad)
            draw.rectangle([x0, y0, x0 + cell_w - 1, y0 + cell_h - 1], fill=(30, 34, 42), outline=(72, 82, 98), width=1)

            global_idx = sheet_idx * per_sheet + i + 1
            title = f"{rec['key']} (#{global_idx}) [{rec['src_tile_id']}] {rec['zh_text']} ({rec['crop_w']}x{rec['crop_h']})"
            if len(title) > 52:
                title = title[:51] + "…"
            draw.text((x0 + 8, y0 + 5), title, fill=(180, 210, 255), font=font)

            atlas_img = get_atlas(rec["en_rel_png"])
            bx, by, bw, bh = rec["crop_box"]
            crop = atlas_img.crop((bx, by, bx + bw, by + bh))

            # Upscale small slices so English lettering is crisp and legible
            max_w = cell_w - 20
            max_h = cell_h - header_h - 14
            scale = 1.0
            if bh < 48 or bw < 100:
                scale = min(3.0, max_w / max(bw, 1), max_h / max(bh, 1))
            if bw * scale > max_w or bh * scale > max_h:
                scale = min(max_w / max(bw, 1), max_h / max(bh, 1))
            new_w = max(1, int(round(bw * scale)))
            new_h = max(1, int(round(bh * scale)))
            resample = Image.Resampling.NEAREST if scale >= 2.0 and bh < 36 else Image.Resampling.BICUBIC
            crop_resized = crop.resize((new_w, new_h), resample)

            # Composite over dark slate background inside a subtle bounding frame
            dest_x = x0 + (cell_w - new_w) // 2
            dest_y = y0 + header_h + (cell_h - header_h - new_h) // 2
            draw.rectangle([dest_x - 2, dest_y - 2, dest_x + new_w + 1, dest_y + new_h + 1], fill=(22, 26, 33), outline=(92, 102, 120))
            canvas.paste(crop_resized, (dest_x, dest_y), crop_resized)

            # Check if slice is fully transparent
            alpha_extrema = crop.getchannel("A").getextrema()
            if alpha_extrema[1] == 0:
                draw.text((x0 + 12, y0 + header_h + 8), "[EMPTY/TRANSPARENT]", fill=(255, 120, 120), font=small_font)

        sheet_path = out_dir / f"sheet_{sheet_idx + 1}.png"
        canvas.save(sheet_path)
        written.append(sheet_path)
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract English 0.7.0 UI slices and generate contact sheets.")
    parser.add_argument("--workspace-root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--contact-sheets-dir", type=Path, default=None)
    parser.add_argument("--write-tile-map", action="store_true", help="Write metadata/ui_tile_map.json")
    args = parser.parse_args()

    ws = args.workspace_root.resolve()
    repo = args.repo_root.resolve()
    pos_json = ws / DEFAULT_UI_DIR / "位置与译文.json"
    ui_items = json.loads(pos_json.read_text(encoding="utf-8"))
    logical_groups = group_ui_items(ui_items)
    imgset_boxes = load_imageset_boxes(ws)
    en_gd = ws / "英语" / "gamedata"
    standalone = list_standalone_en_ui(ws)

    matched_records: list[dict[str, Any]] = []
    unmatched_records: list[dict[str, Any]] = []

    for g in logical_groups:
        hit = None
        for tile in g["tiles"]:
            rk = tile["resource_key"]
            if rk in imgset_boxes:
                rel_png, x, y, w, h = imgset_boxes[rk]
                if (en_gd / rel_png).exists():
                    hit = {
                        "key": g["key"],
                        "src_tile_id": tile["id"],
                        "resource_key": rk,
                        "zh_text": g["text"],
                        "group": g["group"],
                        "en_rel_png": rel_png,
                        "crop_box": [x, y, w, h],
                        "crop_w": w,
                        "crop_h": h,
                    }
                    break
        if hit:
            g["en_match"] = {
                "matched": True,
                "source_tile": hit["src_tile_id"],
                "resource_key": hit["resource_key"],
                "en_rel_png": hit["en_rel_png"],
                "crop_box": hit["crop_box"],
            }
            matched_records.append(hit)
        else:
            reason = "not_in_sd_imageset"
            for tile in g["tiles"]:
                if tile["resource_key"] in imgset_boxes:
                    rel_png = imgset_boxes[tile["resource_key"]][0]
                    reason = f"missing_en_png:{rel_png}"
                    break
            g["en_match"] = {"matched": False, "reason": reason}
            unmatched_records.append({"key": g["key"], "zh_text": g["text"], "group": g["group"], "reason": reason, "tiles": [t["id"] for t in g["tiles"]]})

    print(f"Total UI tiles: {len(ui_items)}")
    print(f"Logical UI groups: {len(logical_groups)}")
    print(f"Matched in English 0.7.0 SD imagesets: {len(matched_records)}")
    print(f"Unmatched groups: {len(unmatched_records)}")
    print(f"Standalone EN UI PNGs: {standalone}")
    for u in unmatched_records:
        print(f"  UNMATCHED {u['key']} ({u['tiles']}): {u['zh_text']} [{u['group']}] -> {u['reason']}")

    if args.write_tile_map:
        out_path = repo / "metadata" / "ui_tile_map.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(logical_groups, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote {out_path}")

    if args.contact_sheets_dir:
        sheets = render_contact_sheets(matched_records, ws, args.contact_sheets_dir)
        manifest = {
            "matched_count": len(matched_records),
            "unmatched_count": len(unmatched_records),
            "standalone_en_ui": standalone,
            "matched": matched_records,
            "unmatched": unmatched_records,
            "sheets": [str(p) for p in sheets],
        }
        (args.contact_sheets_dir / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(f"Rendered {len(sheets)} contact sheets to {args.contact_sheets_dir}")


if __name__ == "__main__":
    main()
