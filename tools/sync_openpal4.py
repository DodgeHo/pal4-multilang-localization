#!/usr/bin/env python3
"""Bidirectional sync between OpenPAL4 flat i18n JSONs and this repo's Chrome JSONs.

Maps:
  OpenPAL4 (BCP-47 flat JSON)                   pal4-multilang-localization (Chrome JSON)
  --------------------------------------------  -----------------------------------------
  launcher/i18n/zh-CN.json                      source/zh-CN/openpal4/launcher.json
  launcher/i18n/{zh-TW,en-US,ja-JP,it-IT}.json  locales/{zh-TW,en,ja,it}/openpal4/launcher.json
  assets/i18n/zh-CN/ui.json                     source/zh-CN/openpal4/game_ui.json
  assets/i18n/{zh-TW,en-US,ja-JP,it-IT}/ui.json locales/{zh-TW,en,ja,it}/openpal4/game_ui.json
  tools/i18n/zh-CN.json                         source/zh-CN/openpal4/tools.json
  tools/i18n/{zh-TW,en-US,ja-JP,it-IT}.json     locales/{zh-TW,en,ja,it}/openpal4/tools.json
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

PLACEHOLDER_RE = re.compile(r"\{[0-9]+\}|%[sdif]")

# (openpal4_code, crowdin_repo_folder)
LOCALE_MAP: tuple[tuple[str, str], ...] = (
    ("zh-CN", "zh-CN"),
    ("zh-TW", "zh-TW"),
    ("en-US", "en"),
    ("ja-JP", "ja"),
    ("it-IT", "it"),
)

# (group_name, openpal4_relative_pattern, crowdin_filename)
GROUPS: tuple[tuple[str, str, str], ...] = (
    ("launcher", "launcher/i18n/{loc}.json", "launcher.json"),
    ("game_ui", "assets/i18n/{loc}/ui.json", "game_ui.json"),
    ("tools", "tools/i18n/{loc}.json", "tools.json"),
)

CONTEXT_PREFIXES: tuple[tuple[str, str], ...] = (
    ("home.", "OpenPAL4 跨平台启动器首页/关于"),
    ("import.", "OpenPAL4 数据包导入与校验提示"),
    ("win.", "OpenPAL4 Windows 启动器"),
    ("switch.", "OpenPAL4 Switch 启动器"),
    ("apple.", "OpenPAL4 Apple (iOS/macOS) 启动器"),
    ("linux.", "OpenPAL4 Linux 启动器"),
    ("android.mod.", "OpenPAL4 Android 内置 MOD 管理"),
    ("android.steam.", "OpenPAL4 Android Steam 导入"),
    ("android.", "OpenPAL4 Android 启动器"),
    ("rml.main.", "OpenPAL4 主菜单 (MainWindow.rml)"),
    ("rml.cast.", "OpenPAL4 游戏讯息 (CastWindow.rml)"),
    ("rml.intro.", "OpenPAL4 仙剑探密 (IntroductionWindow.rml)"),
    ("rml.poetry0.", "OpenPAL4 章节诗词 0 (PoetryWindow0.rml)"),
    ("rml.poetry1.", "OpenPAL4 章节诗词 1 (PoetryWindow1.rml)"),
    ("rml.combat.ending.", "OpenPAL4 战斗结算 (CombatEndingWindow.rml)"),
    ("rml.combat.", "OpenPAL4 战斗界面 (RmlUi)"),
    ("rml.system.", "OpenPAL4 系统菜单与设置 (SystemSetting.rml)"),
    ("rml.toolbar.", "OpenPAL4 顶部功能栏 (sysToolBar.rml)"),
    ("rml.item.", "OpenPAL4 物品分类标签"),
    ("rml.equip.", "OpenPAL4 装备部位与类型"),
    ("rml.smith.", "OpenPAL4 铸造/锻冶/注灵标签 (SmithWindow.rml)"),
    ("rml.trade.", "OpenPAL4 交易按钮 (TradeWindow.rml)"),
    ("rml.mission.", "OpenPAL4 任务窗口 (MissionWindow.rml)"),
    ("rml.magic.", "OpenPAL4 仙术窗口 (magicWindow.rml)"),
    ("rml.role.", "OpenPAL4 角色等级显示模板"),
    ("rml.stat.", "OpenPAL4 基础属性缩写"),
    ("rml.elem.", "OpenPAL4 五灵属性"),
    ("rml.common.", "OpenPAL4 通用 UI 按钮/表头"),
    ("rml.num.", "OpenPAL4 序数/数字标签"),
    ("forge.", "OpenPAL4 熔铸/铸造界面 (rmlui_forge.cpp)"),
    ("strengthen.", "OpenPAL4 锻冶界面 (rmlui_forge.cpp)"),
    ("enchant.", "OpenPAL4 注灵界面 (rmlui_forge.cpp)"),
    ("equip.", "OpenPAL4 装备穿戴提示 (rmlui_equipment_page.cpp)"),
    ("store.", "OpenPAL4 商店提示 (rmlui_store_presentation.cpp)"),
    ("combat.term.", "OpenPAL4 战斗结算词条 (script_global_text_catalog.cpp)"),
    ("combat.", "OpenPAL4 战斗行动序列"),
    ("save.", "OpenPAL4 存档读取提示"),
    ("main.err.", "OpenPAL4 启动与数据库错误提示 (main.cpp)"),
    ("session.err.", "OpenPAL4 脚本包加载错误"),
    ("settings.", "OpenPAL4 画质与系统设置"),
    ("feedback.", "OpenPAL4 问题反馈界面"),
    ("win32.", "OpenPAL4 剧情快进角标"),
    ("puzzle.", "OpenPAL4 小游戏提示"),
    ("nav.", "OpenPAL4 路标/御剑/过图导航"),
    ("panel.", "OpenPAL4 移动端/Apple 悬浮菜单"),
    ("vkmod.", "OpenPAL4 VK MOD 运行时面板"),
    ("datamaker.", "OpenPAL4 数据打包器 (tools/portable)"),
    ("modmgr.", "OpenPAL4 PC 离线 MOD 管理器 (tools/mods/manager)"),
)


def context_for_key(key: str, zh_text: str, ui_matches: dict[str, list[str]]) -> str:
    parts: list[str] = []
    for prefix, label in CONTEXT_PREFIXES:
        if key.startswith(prefix):
            parts.append(label)
            break
    else:
        parts.append("OpenPAL4")

    placeholders = sorted(set(PLACEHOLDER_RE.findall(zh_text)))
    if placeholders:
        parts.append("Placeholders: " + ", ".join(placeholders) + " (must keep verbatim)")

    refs = ui_matches.get(zh_text)
    if refs:
        shown = ", ".join(refs[:4])
        if len(refs) > 4:
            shown += f" (+{len(refs) - 4})"
        parts.append(f"Same source text as ui_labels.json: {shown}")

    return " | ".join(parts)


def load_ui_label_index(repo_root: Path) -> dict[str, list[str]]:
    path = repo_root / "source" / "zh-CN" / "ui" / "ui_labels.json"
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    index: dict[str, list[str]] = {}
    for ui_key, entry in data.items():
        msg = entry.get("message", "")
        if msg:
            index.setdefault(msg, []).append(ui_key)
    return index


def load_flat_json(path: Path) -> dict[str, str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in data.items()):
        raise SystemExit(f"[FAIL] Invalid flat JSON: {path}")
    return data


def load_chrome_json(path: Path) -> dict[str, dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise SystemExit(f"[FAIL] Invalid Chrome JSON: {path}")
    return data


def crowdin_path(repo_root: Path, crowdin_loc: str, filename: str) -> Path:
    if crowdin_loc == "zh-CN":
        return repo_root / "source" / "zh-CN" / "openpal4" / filename
    return repo_root / "locales" / crowdin_loc / "openpal4" / filename


def to_crowdin(repo_root: Path, openpal4_root: Path) -> None:
    ui_matches = load_ui_label_index(repo_root)
    total = 0
    for group_name, rel_pat, out_name in GROUPS:
        zh_src = load_flat_json(openpal4_root / rel_pat.format(loc="zh-CN"))
        keys = sorted(zh_src.keys())
        descriptions = {k: context_for_key(k, zh_src[k], ui_matches) for k in keys}
        for op_loc, cr_loc in LOCALE_MAP:
            src_path = openpal4_root / rel_pat.format(loc=op_loc)
            if not src_path.is_file():
                continue
            flat = load_flat_json(src_path)
            chrome = {
                k: {"message": flat[k], "description": descriptions[k]}
                for k in keys
                if k in flat
            }
            dst = crowdin_path(repo_root, cr_loc, out_name)
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(json.dumps(chrome, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
            total += len(chrome)
        print(f"[SYNC -> CROWDIN] {group_name}: {len(keys)} keys x {len(LOCALE_MAP)} locales -> openpal4/{out_name}")
    print(f"Done. Wrote {total} localized Chrome JSON entries.")


def to_openpal4(repo_root: Path, openpal4_root: Path, codegen: bool) -> None:
    total = 0
    for group_name, rel_pat, out_name in GROUPS:
        src_chrome = load_chrome_json(crowdin_path(repo_root, "zh-CN", out_name))
        keys = sorted(src_chrome.keys())
        for op_loc, cr_loc in LOCALE_MAP:
            cr_file = crowdin_path(repo_root, cr_loc, out_name)
            if not cr_file.is_file():
                continue
            chrome = load_chrome_json(cr_file)
            flat: dict[str, str] = {}
            for k in keys:
                msg = chrome.get(k, {}).get("message", "")
                if not msg:
                    msg = src_chrome[k]["message"]
                flat[k] = msg
            dst = openpal4_root / rel_pat.format(loc=op_loc)
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(json.dumps(flat, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
            total += len(flat)
        print(f"[SYNC -> OPENPAL4] {group_name}: {len(keys)} keys x {len(LOCALE_MAP)} locales")
    if codegen:
        for script in ("launcher/ui/generate.py", "tools/i18n/generate_game_i18n.py"):
            proc = subprocess.run([sys.executable, "-B", str(openpal4_root / script)], cwd=openpal4_root)
            if proc.returncode != 0:
                raise SystemExit(f"[FAIL] codegen failed: {script}")
            print(f"[CODEGEN] {script} OK")
    print(f"Done. Synced {total} flat JSON entries to {openpal4_root}.")


def check_sync(repo_root: Path, openpal4_root: Path) -> None:
    mismatches = 0
    checked = 0
    for group_name, rel_pat, out_name in GROUPS:
        for op_loc, cr_loc in LOCALE_MAP:
            op_file = openpal4_root / rel_pat.format(loc=op_loc)
            cr_file = crowdin_path(repo_root, cr_loc, out_name)
            if not op_file.is_file() or not cr_file.is_file():
                print(f"[FAIL] Missing file pair: {op_file} <-> {cr_file}", file=sys.stderr)
                mismatches += 1
                continue
            flat = load_flat_json(op_file)
            chrome = load_chrome_json(cr_file)
            if set(flat.keys()) != set(chrome.keys()):
                print(f"[FAIL] Key mismatch in {group_name}/{op_loc}", file=sys.stderr)
                mismatches += 1
                continue
            for k, val in flat.items():
                cr_val = chrome[k].get("message", "")
                if val != cr_val:
                    print(f"[FAIL] Value mismatch {group_name}/{op_loc}:{k}", file=sys.stderr)
                    mismatches += 1
                checked += 1
    if mismatches:
        raise SystemExit(f"[FAIL] {mismatches} mismatch(es) found between OpenPAL4 and pal4-multilang-localization.")
    print(f"[PASS] OpenPAL4 <-> pal4-multilang-localization in sync ({checked} entries verified).")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--to-crowdin", action="store_true", help="Export OpenPAL4 flat JSONs to Chrome JSONs here.")
    mode.add_argument("--to-openpal4", action="store_true", help="Import Chrome JSONs here back to OpenPAL4 flat JSONs.")
    mode.add_argument("--check", action="store_true", help="Verify OpenPAL4 and this repo are in exact sync.")
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--openpal4-root", type=Path, default=Path(r"F:\OpenPAL4"))
    parser.add_argument("--codegen", action="store_true", help="Run OpenPAL4 generators after --to-openpal4.")
    args = parser.parse_args()

    repo_root = args.repo_root.resolve()
    openpal4_root = args.openpal4_root.resolve()
    if not openpal4_root.is_dir():
        raise SystemExit(f"[FAIL] OpenPAL4 root not found: {openpal4_root}")

    if args.to_crowdin:
        to_crowdin(repo_root, openpal4_root)
    elif args.to_openpal4:
        to_openpal4(repo_root, openpal4_root, args.codegen)
    else:
        check_sync(repo_root, openpal4_root)


if __name__ == "__main__":
    main()
