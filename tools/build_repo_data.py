#!/usr/bin/env python3
"""Build canonical Chrome JSON localization files, glossary, UI review docs, and AI review bundle."""

from __future__ import annotations

import argparse
import csv
import difflib
import json
import re
import struct
from collections import Counter
from pathlib import Path
from typing import Any

import openpyxl

HAN_RE = re.compile(r"[\u4e00-\u9fff]")
TAG_RE = re.compile(r"</?[a-zA-Z0-9_]+(?:\s+[^>]*)?>")
ALT_MARKER = "【另一版建议】"

DB_GROUPS: dict[str, list[str]] = {
    "01_items_recipes": [
        "Property", "PropertyClass", "PropertyLevel", "Prescription",
        "PrescriptionType", "ShopProperty", "ShopType", "GoodsType", "Good", "DropProperty",
    ],
    "02_equipment_forging": [
        "Equip", "EquipType", "EquipClass", "EquipRelation", "UpgradeData", "UpgradeParam",
    ],
    "03_skills_magic": [
        "Stunt", "Magic", "Skill", "SkillType", "SkillTarget", "SkillTrigerType", "WuLing",
    ],
    "04_quests_world": [
        "Mission", "Scene", "Story", "StoryDesc", "MapInfo",
    ],
    "05_monsters_combat": [
        "Monster", "Role", "Race", "CombatTranslation", "CombatFormulaConfig",
        "CombatPrize", "CombatScene", "ActType", "AiType", "AiCommandType",
        "AiProperty", "TeamState", "EnemyState", "PhysicalAttackTarget", "PhysicalAttackType",
        "WeaknessID_1", "WeaknessID_2", "WeaknessID_3", "WeaknessID_4", "WeaknessID_5",
        "WeaknessID_6", "WeaknessID_7", "WeaknessID_8", "WeaknessID_9",
    ],
    "06_system_help_quiz": [
        "GameString", "HelpTips", "Tutorial", "GameQuestion", "Introduction", "PreviewInfo", "UI",
    ],
}

TABLE_TO_GROUP = {t: g for g, tables in DB_GROUPS.items() for t in tables}

# Verified Traditional Chinese equivalents for all 79 unique UI strings (no simplified leftovers)
UI_ZH_TW_MAP: dict[str, str] = {
    "上一页": "上一頁",
    "下一页": "下一頁",
    "丹青绘卷": "丹青繪卷",
    "旧的回忆": "舊的回憶",
    "离开游戏": "離開遊戲",
    "前尘忆梦": "前塵憶夢",
    "仙剑探密": "仙劍探密",
    "仙剑问答": "仙劍問答",
    "新的开始": "新的開始",
    "游戏讯息": "遊戲訊息",
    "古剑秘藏": "古劍秘藏",
    "相关网站": "相關網站",
    "仙剑故事": "仙劍故事",
    "仙剑历史": "仙劍歷史",
    "仙剑世界": "仙劍世界",
    "制作人员": "製作人員",
    "制作群": "製作群",
    "确定": "確定",
    "取消": "取消",
    "储存游戏": "儲存遊戲",
    "读取游戏": "讀取遊戲",
    "关": "關",
    "近": "近",
    "开": "開",
    "系统设定": "系統設定",
    "询问": "詢問",
    "远": "遠",
    "北": "北",
    "行动序列 / 可视距离 / 自动战斗 / 新手教学": "行動序列 / 可視距離 / 自動戰鬥 / 新手教學",
    "买": "買",
    "卖": "賣",
    "音乐 / 音效": "音樂 / 音效",
    "防": "防",
    "换人": "換人",
    "击": "擊",
    "术": "術",
    "逃": "逃",
    "技": "技",
    "物": "物",
    "使用": "使用",
    "学习(6)": "學習(6)",
    "武 / 防 / 速 / 运 / 灵 / 级": "武 / 防 / 速 / 運 / 靈 / 級",
    "风": "風",
    "辅助": "輔助",
    "攻击": "攻擊",
    "恢复": "恢復",
    "火": "火",
    "雷": "雷",
    "水": "水",
    "土": "土",
    "显示敌方": "顯示敵方",
    "显示全部": "顯示全部",
    "显示我方": "顯示我方",
    "锻冶": "鍛冶",
    "队伍": "隊伍",
    "剧情概述": "劇情概述",
    "佩戴": "佩戴",
    "任务": "任務",
    "任务提示": "任務提示",
    "熔铸": "熔鑄",
    "身体": "身體",
    "特技": "特技",
    "头部": "頭部",
    "物品": "物品",
    "武器": "武器",
    "仙术": "仙術",
    "仙术特技": "仙術特技",
    "新增": "新增",
    "系统": "系統",
    "装备": "裝備",
    "足部": "足部",
    "注灵": "注靈",
    "铸造": "鑄造",
    "材料": "材料",
    "剧情": "劇情",
    "云天河": "雲天河",
    "韩菱纱": "韓菱紗",
    "柳梦璃": "柳夢璃",
    "慕容紫英": "慕容紫英",
}


def norm_ws(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def scan_csb(data: bytes, enc: str) -> list[str]:
    out: list[str] = []
    i, n = 0, len(data)
    while i < n - 8:
        length = struct.unpack_from("<I", data, i)[0]
        if 1 < length < 4000 and i + 4 + length <= n:
            try:
                s = data[i + 4 : i + 4 + length].decode(enc)
            except UnicodeDecodeError:
                i += 1
                continue
            if s and not any(ord(c) < 32 and c != "\n" for c in s):
                out.append(s)
                i += 4 + length
                continue
        i += 1
    return out


def load_db_enc(path: Path, enc: str) -> list[list[dict[str, Any]]]:
    d = path.read_bytes()

    def isdate(v: int) -> bool:
        return 19000000 <= v <= 30000000

    def u(p: int) -> int:
        return struct.unpack_from("<I", d, p)[0]

    n = u(0)
    assert d[4 : 4 + n] == b"GAME_DB_FLAG", f"Bad DB header in {path}"
    p = 4 + n
    sections: list[list[dict[str, Any]]] = []
    while p < len(d):
        if len(d) - p <= 8:
            break
        assert isdate(u(p)), (path, p, u(p))
        p += 4
        if u(p) == 0:
            cnt = u(p + 4)
            p += 8
        else:
            cnt = u(p)
            p += 4
        tables: list[dict[str, Any]] = []
        for ti in range(cnt):
            if ti > 0:
                assert isdate(u(p)), (path, p, u(p), ti)
                p += 4
            nl = u(p)
            p += 4
            name = d[p : p + nl].decode("ascii")
            p += nl
            if isdate(u(p)):
                p += 4
            ok = False
            try:
                p0 = p
                nl2 = u(p0)
                if nl2 == len(name) and d[p0 + 4 : p0 + 4 + nl2].decode("ascii") == name:
                    p0 += 4 + nl2
                    a = u(p0)
                    if a == 0:
                        alt = ""
                        p0 += 4
                        cols = u(p0)
                        rows = u(p0 + 4)
                        p0 += 8
                    elif 1 <= a < 200:
                        alt = d[p0 + 4 : p0 + 4 + a].decode(enc, "replace")
                        p0 += 4 + a
                        assert u(p0) == 0
                        p0 += 4
                        cols = u(p0)
                        rows = u(p0 + 4)
                        p0 += 8
                    else:
                        raise ValueError("bad alt len")
                    if 0 < cols < 300 and 0 <= rows < 200000:
                        defs = []
                        for _ in range(cols):
                            kl = u(p0)
                            p0 += 4
                            k = d[p0 : p0 + kl].decode("ascii")
                            p0 += kl
                            fa = u(p0)
                            p0 += 4
                            assert fa in (1, 2, 3, 4)
                            nlen = u(p0)
                            p0 += 4
                            nm = d[p0 : p0 + nlen].decode("ascii") if nlen else ""
                            p0 += nlen
                            ll = u(p0)
                            p0 += 4
                            lab = d[p0 : p0 + ll].decode(enc, "replace")
                            p0 += ll
                            defs.append((k, fa, nm, lab))
                        recs = []
                        for _ in range(rows):
                            assert isdate(u(p0))
                            p0 += 4
                            vals = []
                            for k, fa, _nm, _lab in defs:
                                if fa in (1, 4):
                                    v = u(p0)
                                    p0 += 4
                                elif fa == 2:
                                    ln = u(p0)
                                    p0 += 4
                                    v = d[p0 : p0 + ln].decode(enc, "replace")
                                    p0 += ln
                                elif fa == 3:
                                    v = round(struct.unpack_from("<f", d, p0)[0], 4)
                                    p0 += 4
                                vals.append(v)
                            assert isdate(u(p0))
                            p0 += 4
                            recs.append(vals)
                        tables.append(dict(kind="S2", name=name, alt=alt or name, cols=defs, rows=recs))
                        p = p0
                        ok = True
            except Exception:
                ok = False
            if ok:
                continue
            al = u(p)
            p += 4
            alt = d[p : p + al].decode(enc, "replace")
            p += al
            ic = u(p)
            p += 4
            items = []
            for _ in range(ic):
                idx = u(p)
                p += 4
                lt = u(p)
                p += 4
                txt = d[p : p + lt].decode(enc, "replace")
                p += lt
                items.append((idx, txt))
            tables.append(dict(kind="S1", name=name, alt=alt, items=items))
        sections.append(tables)
    return sections


def db_to_maps(sc_sections: list[list[dict[str, Any]]], tc_sections: list[list[dict[str, Any]]]) -> tuple[dict[tuple[str, str], str], dict[str, str]]:
    """Build (table, field) -> tc_text map AND sc_text -> tc_text term dictionary."""
    key_map: dict[tuple[str, str], str] = {}
    sc_to_tc_text: dict[str, str] = {}

    def flat(sec_list: list[list[dict[str, Any]]]) -> dict[str, dict[str, Any]]:
        return {t["name"]: t for sec in sec_list for t in sec}

    sc_tables = flat(sc_sections)
    tc_tables = flat(tc_sections)

    for nm, tt in tc_tables.items():
        key_map[(nm, "[表说明]")] = tt["alt"]
        st = sc_tables.get(nm)
        if st and HAN_RE.search(st["alt"]):
            sc_to_tc_text.setdefault(norm_ws(st["alt"]), norm_ws(tt["alt"]))
        if tt["kind"] == "S1":
            sc_items = dict(st["items"]) if st else {}
            for idx, txt in tt["items"]:
                key_map[(nm, f"[条目#{idx}]")] = txt
                if idx in sc_items and HAN_RE.search(sc_items[idx]):
                    sc_to_tc_text.setdefault(norm_ws(sc_items[idx]), norm_ws(txt))
        else:
            sc_cols = {c[0]: c[3] for c in st["cols"]} if st else {}
            for col in tt["cols"]:
                key_map[(nm, f"[列名]{col[0]}")] = col[3]
                if col[0] in sc_cols and HAN_RE.search(sc_cols[col[0]]):
                    sc_to_tc_text.setdefault(norm_ws(sc_cols[col[0]]), norm_ws(col[3]))
            sc_rows = {r[0]: r for r in st["rows"]} if st else {}
            for r in tt["rows"]:
                sr = sc_rows.get(r[0])
                for ci, ((k, fa, _nm, _lab), val) in enumerate(zip(tt["cols"], r)):
                    if fa == 2 and isinstance(val, str):
                        key_map[(nm, f"{k}@{r[0]}")] = val
                        if sr and ci < len(sr) and isinstance(sr[ci], str) and HAN_RE.search(sr[ci]):
                            sc_to_tc_text.setdefault(norm_ws(sr[ci]), norm_ws(val))
    return key_map, sc_to_tc_text


def build_dialogue(ws: Path, repo: Path) -> tuple[int, int]:
    csv_path = ws / "英语翻译AI校对包" / "03_对白_全量.csv"
    with csv_path.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    by_file: dict[str, list[dict[str, str]]] = {}
    for r in rows:
        by_file.setdefault(r["文件"], []).append(r)

    sc_dir = ws / "简中" / "gamedata" / "EditData" / "script"
    tc_dir = ws / "繁中" / "gamedata" / "EditData" / "script"

    total_rows = 0
    fallback_hits = 0
    for fn, frows in sorted(by_file.items()):
        stem = Path(fn).stem
        sc_s = scan_csb((sc_dir / fn).read_bytes(), "gbk")
        tc_s = scan_csb((tc_dir / fn).read_bytes(), "cp950")
        if len(sc_s) == len(tc_s):
            sc_to_tc = {idx: tc_s[idx] for idx in range(len(sc_s))}
        else:
            def sig(s: str) -> str:
                return s if not HAN_RE.search(s) else f"H:{len(TAG_RE.findall(s))}:{len(s)//4}"

            sm = difflib.SequenceMatcher(None, [sig(x) for x in sc_s], [sig(x) for x in tc_s], autojunk=False)
            sc_to_tc = {}
            for _tag, i1, i2, j1, j2 in sm.get_opcodes():
                if i2 - i1 == j2 - j1:
                    for a, b in zip(range(i1, i2), range(j1, j2)):
                        sc_to_tc[a] = tc_s[b]

        sc_norm = [norm_ws(x) for x in sc_s]
        pos = 0
        src_obj: dict[str, dict[str, str]] = {}
        en_obj: dict[str, dict[str, str]] = {}
        tc_obj: dict[str, dict[str, str]] = {}
        total_in_file = len(frows)

        for idx, r in enumerate(frows, 1):
            rid = r["id"]
            zh = r["中文"]
            en = r["英文"]
            parts = [f"Script: {fn} (#{idx}/{total_in_file})"]
            if idx > 1:
                parts.append(f"Prev: {frows[idx - 2]['中文'][:55]}")
            if idx < total_in_file:
                parts.append(f"Next: {frows[idx]['中文'][:55]}")
            if TAG_RE.search(zh):
                parts.append("Tags: preserve all <...> markup tags exactly")
            desc = " | ".join(parts)

            target = norm_ws(zh)
            found = -1
            for k in range(pos, len(sc_norm)):
                if sc_norm[k] == target:
                    found = k
                    break
            if found == -1:
                for k in range(len(sc_norm)):
                    if sc_norm[k] == target:
                        found = k
                        break
            if found != -1 and found in sc_to_tc:
                tc_val = norm_ws(sc_to_tc[found])
                pos = found + 1
            elif rid == "D00016":
                tc_val = "？？：啊！！誰這麼卑鄙，居然放冷箭！"
                fallback_hits += 1
            else:
                raise RuntimeError(f"Unmatched TC dialogue line: {rid} {fn} {target[:40]}")

            src_obj[rid] = {"message": zh, "description": desc}
            en_obj[rid] = {"message": en, "description": desc}
            tc_obj[rid] = {"message": tc_val, "description": desc}
            total_rows += 1

        write_json(repo / "source" / "zh-CN" / "dialogue" / f"{stem}.json", src_obj)
        write_json(repo / "locales" / "en" / "dialogue" / f"{stem}.json", en_obj)
        write_json(repo / "locales" / "zh-TW" / "dialogue" / f"{stem}.json", tc_obj)

    assert total_rows == 9532, f"Expected 9532 dialogue rows, got {total_rows}"
    return total_rows, fallback_hits


def build_database(ws: Path, repo: Path) -> tuple[int, dict[str, str], dict[str, str]]:
    tc_key_map: dict[tuple[str, str], str] = {}
    sc_to_tc_terms: dict[str, str] = {}
    for dbn in ["Pal4db.db", "shopdb.db", "combatDb.db"]:
        sc_p = ws / "简中" / "gamedata" / "database" / dbn
        if not sc_p.exists():
            sc_p = ws / "公用" / "gamedata" / "database" / dbn
        tc_p = ws / "繁中" / "gamedata" / "database" / dbn
        if not tc_p.exists():
            tc_p = ws / "公用" / "gamedata" / "database" / dbn
        km, terms = db_to_maps(load_db_enc(sc_p, "gbk"), load_db_enc(tc_p, "cp950"))
        tc_key_map.update(km)
        sc_to_tc_terms.update(terms)

    csv_path = ws / "英语翻译AI校对包" / "04_数据库文本_全量.csv"
    with csv_path.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    src_groups: dict[str, dict[str, dict[str, str]]] = {g: {} for g in DB_GROUPS}
    en_groups: dict[str, dict[str, dict[str, str]]] = {g: {} for g in DB_GROUPS}
    tc_groups: dict[str, dict[str, dict[str, str]]] = {g: {} for g in DB_GROUPS}
    tc_to_sc_terms: dict[str, str] = {v: k for k, v in sc_to_tc_terms.items()}

    for r in rows:
        rid = r["id"]
        tbl = r["表"]
        fld = r["字段"]
        if tbl not in TABLE_TO_GROUP:
            raise KeyError(f"Unmapped database table: {tbl}")
        g = TABLE_TO_GROUP[tbl]
        zh = r["中文"].replace("\\n", "\n")
        en = r["英文"].replace("\\n", "\n")
        if (tbl, fld) in tc_key_map:
            tc_val = tc_key_map[(tbl, fld)]
        elif rid == "B00663":
            tc_val = "長老居所"
        else:
            raise RuntimeError(f"Unmatched TC DB entry: {rid} {tbl} {fld}")

        parts = [f"Table: {tbl} | Field: {fld}"]
        if "\n" in zh:
            parts.append(f"Newlines: preserve {zh.count(chr(10))} line break(s)")
        if TAG_RE.search(zh):
            parts.append("Tags: preserve all <...> markup tags exactly")
        desc = " | ".join(parts)

        src_groups[g][rid] = {"message": zh, "description": desc}
        en_groups[g][rid] = {"message": en, "description": desc}
        tc_groups[g][rid] = {"message": tc_val, "description": desc}

    total_rows = 0
    for g in DB_GROUPS:
        write_json(repo / "source" / "zh-CN" / "database" / f"{g}.json", src_groups[g])
        write_json(repo / "locales" / "en" / "database" / f"{g}.json", en_groups[g])
        write_json(repo / "locales" / "zh-TW" / "database" / f"{g}.json", tc_groups[g])
        total_rows += len(src_groups[g])

    assert total_rows == 4875, f"Expected 4875 database rows, got {total_rows}"
    return total_rows, sc_to_tc_terms, tc_to_sc_terms


def build_ui(repo: Path) -> tuple[int, int, int]:
    tile_map = json.loads((repo / "metadata" / "ui_tile_map.json").read_text(encoding="utf-8"))
    ocr_map = json.loads((repo / "metadata" / "en_ui_transcriptions.json").read_text(encoding="utf-8"))

    src_ui: dict[str, dict[str, str]] = {}
    en_ui: dict[str, dict[str, str]] = {}
    tc_ui: dict[str, dict[str, str]] = {}
    review_rows: list[str] = []
    status_counter: Counter[str] = Counter()

    for g in tile_map:
        key = g["key"]
        zh = g["text"]
        if zh not in UI_ZH_TW_MAP:
            raise KeyError(f"Missing Traditional Chinese mapping for UI string: {zh!r} ({key})")
        tc = UI_ZH_TW_MAP[zh]
        tiles_desc = ", ".join(f"{t['id']}:{t['state']}" for t in g["tiles"])
        rect = g.get("rect", [])
        box_size = f"{rect[2]}x{rect[3]}px" if len(rect) == 4 else "n/a"
        windows = ", ".join(g.get("windows", [])) or "dynamic"
        parts = [
            f"UI {g['group']} | Tiles: {tiles_desc}",
            f"Atlas: {g['atlas']} | Box: {box_size} | Window: {windows}",
        ]
        if "/" in zh:
            if g["first_id"] == "0763":
                parts.append("Zones (4, separated by ' / '): top-left / top-right / bottom-left / bottom-right")
            elif g["first_id"] == "0769":
                parts.append("Zones (2, separated by ' / '): top (music) / bottom (SFX)")
            elif g["first_id"] == "0840":
                parts.append("Zones (6, separated by ' / '): top-to-bottom stats")
            else:
                parts.append(f"Keep {zh.count('/')} ' / ' zone separator(s)")

        ocr = ocr_map[key]
        status = ocr["status"]
        status_counter[status] += 1
        en_text = ocr.get("en", "")
        if ocr.get("note"):
            parts.append(f"Note: {ocr['note']}")
        desc = " | ".join(parts)

        src_ui[key] = {"message": zh, "description": desc}
        tc_ui[key] = {"message": tc, "description": desc}
        if en_text:
            en_ui[key] = {"message": en_text, "description": desc}

        tile_ids = ", ".join(t["id"] for t in g["tiles"])
        en_disp = en_text if en_text else "*(待翻译 / untranslated)*"
        if status == "ocr_from_0.7.0":
            src_disp = f"0.7.0 切片 `{ocr.get('source_tile','')}` 目视识别"
        elif status == "reused_same_term_from_0.7.0":
            src_disp = f"沿用同词 `UI_{ocr.get('source_tile','')}`"
        elif status == "icon_only_no_text_in_0.7.0":
            src_disp = "0.7.0 为纯图标（无文字）"
        else:
            src_disp = "0.7.0 缺失，待新翻"
        if ocr.get("note"):
            src_disp += f" — {ocr['note']}"
        review_rows.append(
            f"| `{key}` | {tile_ids} | {g['group']} | {zh} | {tc} | {en_disp} | {src_disp} |"
        )

    write_json(repo / "source" / "zh-CN" / "ui" / "ui_labels.json", src_ui)
    write_json(repo / "locales" / "en" / "ui" / "ui_labels.json", en_ui)
    write_json(repo / "locales" / "zh-TW" / "ui" / "ui_labels.json", tc_ui)

    doc_lines = [
        "# English 0.7.0 UI Label Transcription Audit",
        "",
        "本表汇总 `多语言制作包_2.0.7` 的全部 **266 张 UI 切片**（合并重复状态后为 **131 条逻辑词条**）及其从 0.7.0 英文贴图目视识别的结果。",
        "上传 Crowdin 后，所有条目均可由英语母语及多语种网友提建议、投票与审校。",
        "",
        "## 统计摘要",
        "",
        f"- 逻辑词条总数：**{len(tile_map)}**（覆盖全部 266 张贴图切片）",
        f"- 从 0.7.0 英文贴图直接目视识别：**{status_counter['ocr_from_0.7.0']}**",
        f"- HD 2.0.7 新增切片但沿用 0.7.0 同词：**{status_counter['reused_same_term_from_0.7.0']}**",
        f"- 0.7.0 为纯图标（五行元素，无文字）：**{status_counter['icon_only_no_text_in_0.7.0']}**",
        f"- 0.7.0 缺失（待 Crowdin 新翻）：**{status_counter['hd_2.0.7_new_untranslated'] + status_counter['missing_en_png_0.7.0']}**",
        f"- 写入 `locales/en/ui/ui_labels.json` 条数：**{len(en_ui)}**（其余 {len(tile_map) - len(en_ui)} 条留空供社区翻译）",
        "",
        "## 重点待审校项（建议英语网友优先讨论）",
        "",
        "- `UI_0832`（学习(6)）：0.7.0 英文像素图内数字为 **`5`**，而 HD 2.0.7 中文参考图为 **`6`**，需实机确认键位。",
        "- `UI_1186`（系统设定）：0.7.0 为全小写 **`settings`**，而 `UI_0184`/`UI_0185` 为 `Settings`。",
        "- `UI_0035` / `UI_0794`（前尘忆梦）：0.7.0 为 **`Flash back`**（含空格且小写 `b`）。",
        "- `UI_1170`（队伍）：0.7.0 为 **`Queue`**，常规 RPG 用语建议评估 `Party` / `Formation`。",
        "- `UI_1190`（铸造）：0.7.0 为 **`Cast`**，建议评估 `Craft` / `Forge`。",
        "- `UI_0044` / `UI_0792`（新的开始）：0.7.0 为 **`New Begin`**，常规用语建议评估 `New Game`。",
        "- `UI_0067`（仙剑世界）：0.7.0 为 **`Pal World`**，建议评估 `PAL World` / `World` 以避免与同名游戏混淆。",
        "",
        "## 完整对照表（131 条）",
        "",
        "| Key | 覆盖切片编号 | 类别 | 简中原文 | 繁中 | 0.7.0 英文识别结果 | 来源说明 |",
        "|---|---|---|---|---|---|---|",
        *review_rows,
        "",
    ]
    doc_path = repo / "docs" / "ui_en_ocr_review.md"
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text("\n".join(doc_lines), encoding="utf-8")
    return len(src_ui), len(en_ui), len(tc_ui)


def load_ja_draft_glossary(xlsx_path: Path, tc_to_sc: dict[str, str]) -> tuple[dict[str, str], dict[str, str]]:
    """Extract (tc_or_sc_term -> ja_term) and (sc_term -> tc_term) from the draft Japanese workbook."""
    ja_by_term: dict[str, str] = {}
    tc_by_sc: dict[str, str] = {}
    wb = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)

    def add_pair(src_tc: Any, ja: Any) -> None:
        if src_tc is None or ja is None:
            return
        s = norm_ws(str(src_tc))
        j = norm_ws(str(ja))
        if not s or not j or s in {"source", "————", "人名／呼稱"}:
            return
        ja_by_term.setdefault(s, j)
        sc = tc_to_sc.get(s)
        if sc:
            ja_by_term.setdefault(sc, j)
            tc_by_sc.setdefault(sc, s)

    if "Terms in Script" in wb.sheetnames:
        for r in list(wb["Terms in Script"].iter_rows(values_only=True))[1:]:
            if r and len(r) >= 2:
                add_pair(r[0], r[1])
    if "Spell" in wb.sheetnames:
        for r in list(wb["Spell"].iter_rows(values_only=True))[1:]:
            if r and len(r) >= 3:
                add_pair(r[1], r[2])
    if "Sence" in wb.sheetnames:
        for r in list(wb["Sence"].iter_rows(values_only=True))[1:]:
            if r and len(r) >= 5:
                add_pair(r[3], r[4])
    if "Skill" in wb.sheetnames:
        for r in list(wb["Skill"].iter_rows(values_only=True))[1:]:
            if r and len(r) >= 3:
                add_pair(r[0], r[2] if r[2] else r[1])
    if "Items" in wb.sheetnames:
        for r in list(wb["Items"].iter_rows(values_only=True))[1:]:
            if r and len(r) >= 6 and r[5]:
                add_pair(r[2], r[5])
    if "Equips" in wb.sheetnames:
        for r in list(wb["Equips"].iter_rows(values_only=True))[1:]:
            if r and len(r) >= 5 and r[4]:
                add_pair(r[2], r[4])
    wb.close()
    return ja_by_term, tc_by_sc


def build_glossary(
    ws: Path,
    repo: Path,
    sc_to_tc_terms: dict[str, str],
    tc_to_sc_terms: dict[str, str],
) -> tuple[int, int, int]:
    src_csv = ws / "英语翻译AI校对包" / "02_术语表.csv"
    ja_xlsx = ws / "日语术语表 （仙剑四翻译）_0.2_deepseek&chatGLM.xlsx"
    ja_map, ja_tc_by_sc = load_ja_draft_glossary(ja_xlsx, tc_to_sc_terms)

    out_path = repo / "glossary" / "pal4_glossary.csv"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    total = 0
    tc_hits = 0
    ja_hits = 0

    with src_csv.open(encoding="utf-8-sig") as f_in, out_path.open("w", encoding="utf-8", newline="") as f_out:
        reader = csv.DictReader(f_in)
        writer = csv.writer(f_out)
        writer.writerow(["Term [zh-CN]", "Term [en]", "Term [zh-TW]", "Term [ja]", "Concept Subject", "Concept Note"])
        for r in reader:
            cat = r["分类"].strip()
            zh = r["中文"].strip()
            en = r["英文"].strip()
            tc = sc_to_tc_terms.get(zh) or ja_tc_by_sc.get(zh) or ""
            ja = ja_map.get(zh) or (ja_map.get(tc) if tc else "") or ""
            note = "JA: draft v0.2" if ja else ""
            if tc:
                tc_hits += 1
            if ja:
                ja_hits += 1
            writer.writerow([zh, en, tc, ja, cat, note])
            total += 1
    assert total == 455, f"Expected 455 glossary terms, got {total}"
    return total, tc_hits, ja_hits


def build_ai_review_bundle(ws: Path, repo: Path) -> tuple[int, int]:
    rev_dir = ws / "校对结果_20261225"
    items: list[dict[str, Any]] = []
    alt_count = 0

    for p in sorted(rev_dir.glob("*.csv")):
        with p.open(encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                rid = r["id"].strip()
                is_db = rid.startswith("B")
                zh = r["中文"].replace("\\n", "\n") if is_db else r["中文"]
                orig_en = r["原英文"].replace("\\n", "\n") if is_db else r["原英文"]
                sug_en = r["建议英文"].replace("\\n", "\n") if is_db else r["建议英文"]
                raw_note = r["说明"].strip()
                alt_sug: str | None = None
                if ALT_MARKER in raw_note:
                    note_part, alt_part = raw_note.split(ALT_MARKER, 1)
                    note = note_part.strip()
                    alt_sug = alt_part.strip()
                    if is_db:
                        alt_sug = alt_sug.replace("\\n", "\n")
                    if alt_sug:
                        alt_count += 1
                    else:
                        alt_sug = None
                else:
                    note = raw_note

                items.append(
                    {
                        "id": rid,
                        "batch": p.stem,
                        "issue_type": r["问题类型"].strip(),
                        "severity": r["严重度"].strip(),
                        "zh": zh,
                        "orig_en": orig_en,
                        "suggestion": sug_en,
                        "alt_suggestion": alt_sug,
                        "note": note,
                    }
                )

    out_path = repo / "data" / "en_ai_review_1784.json"
    payload = {
        "schema_version": 1,
        "source_snapshot": "english-mod-0.7.0",
        "review_date": "2026-12-25",
        "total_items": len(items),
        "alt_suggestion_count": alt_count,
        "items": items,
    }
    write_json(out_path, payload)
    assert len(items) == 1784, f"Expected 1784 AI review items, got {len(items)}"
    assert alt_count == 95, f"Expected 95 alt suggestions, got {alt_count}"
    return len(items), alt_count


def main() -> None:
    parser = argparse.ArgumentParser(description="Build pal4-multilang-localization repository data.")
    parser.add_argument("--workspace-root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()

    ws = args.workspace_root.resolve()
    repo = args.repo_root.resolve()

    dlg_count, dlg_fb = build_dialogue(ws, repo)
    print(f"[dialogue] built {dlg_count} rows across 34 scripts (zh-TW fallback={dlg_fb})")

    db_count, sc_to_tc_terms, tc_to_sc_terms = build_database(ws, repo)
    print(f"[database] built {db_count} rows across 6 grouped JSON files")

    ui_src, ui_en, ui_tc = build_ui(repo)
    print(f"[ui] built source={ui_src}, en={ui_en}, zh-TW={ui_tc} (covering 266 tiles)")

    g_total, g_tc, g_ja = build_glossary(ws, repo, sc_to_tc_terms, tc_to_sc_terms)
    print(f"[glossary] built {g_total} terms (zh-TW enriched={g_tc}, ja draft enriched={g_ja})")

    rev_total, rev_alt = build_ai_review_bundle(ws, repo)
    print(f"[ai_review] built {rev_total} items ({rev_alt} with alt suggestions)")


if __name__ == "__main__":
    main()
