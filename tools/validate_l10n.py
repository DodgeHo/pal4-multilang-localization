#!/usr/bin/env python3
"""Validate Chrome JSON localization schemas, key coverage, CEGUI tags, newlines, and UI zones."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

TAG_RE = re.compile(r"</?[a-zA-Z0-9_]+(?:\s+[^>]*)?>")
PLACEHOLDER_RE = re.compile(r"\{[0-9]+\}|%[sdif]")


def load_chrome_json(path: Path) -> dict[str, dict]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"Expected JSON object at root in {path}")
    for key, val in data.items():
        if not isinstance(key, str) or not isinstance(val, dict) or not isinstance(val.get("message"), str):
            raise ValueError(f"Invalid Chrome JSON entry {key!r} in {path}: expected {{'message': str, ...}}")
    return data


def collect_source_files(source_root: Path) -> dict[str, dict[str, dict]]:
    out: dict[str, dict[str, dict]] = {}
    for p in sorted(source_root.rglob("*.json")):
        rel = p.relative_to(source_root).as_posix()
        out[rel] = load_chrome_json(p)
    return out


def validate_locale(
    locale: str,
    source_files: dict[str, dict[str, dict]],
    locale_root: Path,
    strict_tags: bool,
) -> tuple[bool, list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    counts = Counter()
    totals = Counter()
    tag_mismatches = 0
    nl_mismatches = 0
    zone_mismatches = 0
    placeholder_mismatches = 0

    for rel, src_entries in source_files.items():
        cat = rel.split("/", 1)[0]
        totals[cat] += len(src_entries)
        loc_path = locale_root / rel
        if not loc_path.exists():
            continue
        try:
            loc_entries = load_chrome_json(loc_path)
        except ValueError as exc:
            errors.append(str(exc))
            continue

        extra_keys = set(loc_entries) - set(src_entries)
        if extra_keys:
            errors.append(f"[{locale}] {rel}: extra keys not in source: {sorted(extra_keys)[:10]}")

        for key, src_item in src_entries.items():
            if key not in loc_entries:
                continue
            msg = loc_entries[key]["message"]
            if not msg.strip():
                continue
            counts[cat] += 1
            src_msg = src_item["message"]

            src_tags = TAG_RE.findall(src_msg)
            loc_tags = TAG_RE.findall(msg)
            if src_tags != loc_tags:
                tag_mismatches += 1
                warnings.append(
                    f"[{locale}] TAG {rel}:{key} src={src_tags} loc={loc_tags}"
                )

            if cat == "database":
                src_nl = src_msg.count("\n")
                loc_nl = msg.count("\n")
                if src_nl != loc_nl:
                    nl_mismatches += 1
                    warnings.append(
                        f"[{locale}] NEWLINE {rel}:{key} src={src_nl} loc={loc_nl}"
                    )

            if cat == "ui" and "/" in src_msg:
                src_sep = src_msg.count("/")
                loc_sep = msg.count("/")
                if src_sep != loc_sep:
                    zone_mismatches += 1
                    warnings.append(
                        f"[{locale}] UI_ZONES {rel}:{key} src={src_sep} loc={loc_sep}"
                    )

            if cat == "openpal4":
                src_ph = sorted(PLACEHOLDER_RE.findall(src_msg))
                loc_ph = sorted(PLACEHOLDER_RE.findall(msg))
                if src_ph != loc_ph:
                    placeholder_mismatches += 1
                    warnings.append(
                        f"[{locale}] PLACEHOLDER {rel}:{key} src={src_ph} loc={loc_ph}"
                    )

    # Check for stray JSON files in locale directory
    for p in sorted(locale_root.rglob("*.json")):
        rel = p.relative_to(locale_root).as_posix()
        if rel not in source_files:
            errors.append(f"[{locale}] extra file not in source: {rel}")

    total_src = sum(totals.values())
    total_loc = sum(counts.values())
    pct = (total_loc / total_src * 100.0) if total_src else 0.0
    print(f"=== Locale: {locale} ===")
    for cat in ("dialogue", "database", "ui", "openpal4"):
        t = totals[cat]
        c = counts[cat]
        cp = (c / t * 100.0) if t else 0.0
        print(f"  {cat:<10}: {c:>5} / {t:<5} ({cp:5.1f}%)")
    print(f"  {'TOTAL':<10}: {total_loc:>5} / {total_src:<5} ({pct:5.1f}%)")
    print(
        f"  tag_mismatches={tag_mismatches}, newline_mismatches={nl_mismatches}, "
        f"ui_zone_mismatches={zone_mismatches}, placeholder_mismatches={placeholder_mismatches}"
    )

    if warnings:
        for w in warnings[:20]:
            print(f"  WARN: {w}")
        if len(warnings) > 20:
            print(f"  ... ({len(warnings) - 20} more warnings)")

    if strict_tags and (tag_mismatches or nl_mismatches or zone_mismatches or placeholder_mismatches):
        errors.append(
            f"[{locale}] strict-tags failed: tag={tag_mismatches}, newline={nl_mismatches}, "
            f"ui_zones={zone_mismatches}, placeholder={placeholder_mismatches}"
        )
    return len(errors) == 0, errors


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate PAL4 localization Chrome JSON files.")
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--locale", action="append", default=None, help="Specific locale(s) to check (default: all).")
    parser.add_argument("--strict-tags", action="store_true", help="Exit non-zero on tag, newline, or UI zone mismatches.")
    args = parser.parse_args()

    repo = args.repo_root.resolve()
    source_root = repo / "source" / "zh-CN"
    locales_root = repo / "locales"

    source_files = collect_source_files(source_root)
    cat_totals = Counter()
    for rel, entries in source_files.items():
        cat_totals[rel.split("/", 1)[0]] += len(entries)
    print("=== Source: zh-CN ===")
    for cat in ("dialogue", "database", "ui", "openpal4"):
        print(f"  {cat:<10}: {cat_totals[cat]:>5}")
    print(f"  {'TOTAL':<10}: {sum(cat_totals.values()):>5} across {len(source_files)} files")

    target_locales = args.locale or sorted(p.name for p in locales_root.iterdir() if p.is_dir())
    all_ok = True
    all_errors: list[str] = []
    for loc in target_locales:
        ok, errs = validate_locale(loc, source_files, locales_root / loc, args.strict_tags)
        if not ok:
            all_ok = False
            all_errors.extend(errs)

    if not all_ok:
        print("\nERRORS:", file=sys.stderr)
        for e in all_errors:
            print(f"  ERROR: {e}", file=sys.stderr)
        sys.exit(1)
    print("\nValidation PASS.")


if __name__ == "__main__":
    main()
