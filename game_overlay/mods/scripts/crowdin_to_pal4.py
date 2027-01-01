#!/usr/bin/env python3
"""Convert Crowdin CSV / Chrome JSON exports into PAL4 .csb and .db files.

Pure Python 3.9+ standard library (zero pip dependencies).
Reads Steam's original gamedata/script.cpk and gamedata/database.cpk read-only,
applies translations mapped via pal4_key_map.json, verifies binary structure,
and writes updated files to my_italian_files/gamedata/ ready for Sync_Test_Files.bat.

Note: Does NOT insert manual line breaks in dialogue scripts.
Runtime word wrapping is handled automatically by the daoanlan.wordwrap MOD.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import pathlib
import re
import struct
import sys
import unicodedata
import zipfile
from collections import Counter

CPK_KEY_STR = b"Vampire.C.J at Softstar Technology (ShangHai) Co., Ltd"
CPK_KEY = struct.unpack("<4I", CPK_KEY_STR[:16])

ID_RE = re.compile(r"^[DB]\d{5}$")
TAG_RE = re.compile(r"<[^>]+>")

# Non-GBK European / Italian / punctuation fallbacks (GBK natively supports lowercase a/e/i/o/u accents: àèéìòù)
NON_GBK_FALLBACK: dict[str, str] = {
    "\u00c0": "A'",   # À
    "\u00c8": "E'",   # È
    "\u00c9": "E'",   # É
    "\u00cc": "I'",   # Ì
    "\u00d2": "O'",   # Ò
    "\u00d9": "U'",   # Ù
    "\u00ab": '"',    # «
    "\u00bb": '"',    # »
    "\u2039": "'",    # ‹
    "\u203a": "'",    # ›
    "\u20ac": "EUR",  # €
    "\u00ee": "i",    # î
    "\u00ce": "I",    # Î
    "\u00ef": "i",    # ï
    "\u00cf": "I",    # Ï
    "\u00e7": "c",    # ç
    "\u00c7": "C",    # Ç
    "\u00e1": "a",    # á
    "\u00c1": "A",    # Á
    "\u00e2": "a",    # â
    "\u00c2": "A",    # Â
    "\u00e3": "a",    # ã
    "\u00c3": "A",    # Ã
    "\u00e4": "a",    # ä
    "\u00c4": "A",    # Ä
    "\u00ea": "e",    # ê
    "\u00ca": "E",    # Ê
    "\u00eb": "e",    # ë
    "\u00cb": "E",    # Ë
    "\u00ed": "i",    # í
    "\u00cd": "I",    # Í
    "\u00f3": "o",    # ó
    "\u00d3": "O",    # Ó
    "\u00f4": "o",    # ô
    "\u00d4": "O",    # Ô
    "\u00f5": "o",    # õ
    "\u00d5": "O",    # Õ
    "\u00f6": "o",    # ö
    "\u00d6": "O",    # Ö
    "\u00fa": "u",    # ú
    "\u00da": "U",    # Ú
    "\u00fb": "u",    # û
    "\u00db": "U",    # Û
    "\u00fc": "u",    # ü
    "\u00dc": "U",    # Ü
    "\u00f1": "n",    # ñ
    "\u00d1": "N",    # Ñ
    "\u00df": "ss",   # ß
    "\u0153": "oe",   # œ
    "\u0152": "OE",   # Œ
    "\u00e6": "ae",   # æ
    "\u00c6": "AE",   # Æ
    "\u00a1": "!",    # ¡
    "\u00bf": "?",    # ¿
    "\u00a0": " ",    # NBSP
    "\u200b": "",     # ZWSP
    "\ufeff": "",     # BOM
    "\u00b4": "'",    # ´
    "\u201a": ",",    # ‚
    "\u201e": '"',    # „
    "\u2212": "-",    # −
    "\u2010": "-",    # ‐
    "\u2011": "-",    # ‑
    "\u00b0": " deg", # °
}


def sha8(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()[:8]


# ---------------------------------------------------------------------------
# CPK + MiniLZO (LZO1X) read-only extractor
# ---------------------------------------------------------------------------

def _dec_index(data_bytes: bytes) -> bytes:
    n = len(data_bytes) // 4
    p = list(struct.unpack(f"<{n}I", data_bytes))
    rounds = int(math.floor(52.0 / float(n) + 6.0))
    esp10 = (rounds * 0x9E3779B9) & 0xFFFFFFFF
    while esp10 != 0:
        fix1 = (esp10 >> 2) & 3
        for idx in range(n - 1, -1, -1):
            dat1 = p[(idx - 1) % n]
            dat2 = p[(idx + 1) % n]
            term1 = ((((dat2 << 2) & 0xFFFFFFFF) ^ (dat1 >> 5)) + ((dat2 >> 3) ^ ((dat1 << 4) & 0xFFFFFFFF))) & 0xFFFFFFFF
            term2 = ((esp10 ^ dat2) + (CPK_KEY[(idx & 3) ^ fix1] ^ dat1)) & 0xFFFFFFFF
            p[idx] = (p[idx] - (term1 ^ term2)) & 0xFFFFFFFF
        esp10 = (esp10 + 0x61C88647) & 0xFFFFFFFF
    return struct.pack(f"<{n}I", *p)


def _lzo1x_decompress(src: bytes, expected_len: int) -> bytes:
    out = bytearray()
    ip = 0
    if not src:
        return b""
    t = src[ip]
    if t > 17:
        ip += 1
        t -= 17
        out.extend(src[ip : ip + t])
        ip += t
        if t < 4:
            t = src[ip]
            ip += 1
            state = "match"
        else:
            state = "first_literal_run"
    else:
        state = "loop"

    while True:
        if state == "loop":
            t = src[ip]
            ip += 1
            if t >= 16:
                state = "match"
                continue
            if t == 0:
                while src[ip] == 0:
                    t += 255
                    ip += 1
                t += 15 + src[ip]
                ip += 1
            cnt = t + 3
            out.extend(src[ip : ip + cnt])
            ip += cnt
            state = "first_literal_run"

        if state == "first_literal_run":
            t = src[ip]
            ip += 1
            if t >= 16:
                state = "match"
                continue
            m_pos = len(out) - (1 + 0x0800) - (t >> 2) - (src[ip] << 2)
            ip += 1
            for _ in range(3):
                out.append(out[m_pos])
                m_pos += 1
            state = "match_done"

        if state == "match":
            if t >= 64:
                m_pos = len(out) - 1 - ((t >> 2) & 7) - (src[ip] << 3)
                ip += 1
                m_len = (t >> 5) - 1 + 2
            elif t >= 32:
                m_len = t & 31
                if m_len == 0:
                    while src[ip] == 0:
                        m_len += 255
                        ip += 1
                    m_len += 31 + src[ip]
                    ip += 1
                m_len += 2
                m_pos = len(out) - 1 - ((src[ip] >> 2) + (src[ip + 1] << 6))
                t = src[ip]
                ip += 2
            elif t >= 16:
                m_pos = len(out) - ((t & 8) << 11)
                m_len = t & 7
                if m_len == 0:
                    while src[ip] == 0:
                        m_len += 255
                        ip += 1
                    m_len += 7 + src[ip]
                    ip += 1
                m_pos -= (src[ip] >> 2) + (src[ip + 1] << 6)
                if m_pos == len(out):
                    break
                m_pos -= 0x4000
                m_len += 2
                t = src[ip]
                ip += 2
            else:
                m_pos = len(out) - 1 - (t >> 2) - (src[ip] << 2)
                ip += 1
                out.append(out[m_pos])
                m_pos += 1
                out.append(out[m_pos])
                m_pos += 1
                state = "match_done"
                continue

            for _ in range(m_len):
                out.append(out[m_pos])
                m_pos += 1
            state = "match_done"

        if state == "match_done":
            t = src[ip - 2] & 3
            if t == 0:
                state = "loop"
                continue
            out.extend(src[ip : ip + t])
            ip += t
            t = src[ip]
            ip += 1
            state = "match"

    if len(out) != expected_len:
        raise ValueError(f"LZO1X size mismatch: got {len(out)}, expected {expected_len}")
    return bytes(out)


def extract_cpk(cpk_path: pathlib.Path) -> dict[str, bytes]:
    with cpk_path.open("rb") as f:
        hdr = f.read(0x80)
        magic, _unk, idx_seek, _data_seek, _len_sub, file_num = struct.unpack_from("<6I", hdr, 0)
        if magic != 0x1A545352:
            raise ValueError(f"Invalid CPK magic in {cpk_path}: 0x{magic:08X}")
        f.seek(idx_seek)
        raw_idx = bytearray(f.read(max(0x1000, file_num * 32)))
        raw_idx[:0x1000] = _dec_index(bytes(raw_idx[:0x1000]))
        nodes: dict[int, tuple[int, str, int, int, int, int]] = {}
        for i in range(file_num):
            vid, rev2, pvid, off, lzo_sz, file_sz, fn_len, _end = struct.unpack_from("<8I", raw_idx, i * 32)
            f.seek(off + lzo_sz)
            name = f.read(fn_len).split(b"\x00", 1)[0].decode("gb18030", errors="replace")
            nodes[vid] = (pvid, name, rev2, file_sz, lzo_sz, off)
        result: dict[str, bytes] = {}
        for vid, (pvid, name, rev2, fsz, lsz, off) in nodes.items():
            if rev2 == 0x00003:
                continue
            parts = [name]
            cur = pvid
            guard = 0
            while cur != 0 and cur in nodes and guard < 20:
                parts.append(nodes[cur][1])
                cur = nodes[cur][0]
                guard += 1
            parts.reverse()
            rel = "/".join(parts)
            f.seek(off)
            raw = f.read(lsz)
            if rev2 == 0x20001 and lsz != fsz:
                data = _lzo1x_decompress(raw, fsz)
            elif rev2 == 0x20001:
                try:
                    data = _lzo1x_decompress(raw, fsz)
                except Exception:
                    data = raw
            else:
                data = raw
            result[rel] = data
        return result


# ---------------------------------------------------------------------------
# Structured PAL4 DB parser & lossless splice serializer (S1 + S2)
# ---------------------------------------------------------------------------

def _is_date(v: int) -> bool:
    return 19000000 <= v <= 30000000


def parse_db_fields(data: bytes) -> list[tuple[tuple[str, str, str], int, bytes]]:
    """Return list of ((table, field_kind, field_key), len_offset, raw_value_bytes).

    field_kind in ('alt', 'item', 'col', 'cell').
    """
    n = struct.unpack_from("<I", data, 0)[0]
    if data[4 : 4 + n] != b"GAME_DB_FLAG":
        raise ValueError("Not a GAME_DB_FLAG PAL4 database file")
    p = 4 + n
    out: list[tuple[tuple[str, str, str], int, bytes]] = []

    def u32() -> int:
        nonlocal p
        v = struct.unpack_from("<I", data, p)[0]
        p += 4
        return v

    def read_str() -> tuple[int, bytes]:
        nonlocal p
        off = p
        ln = u32()
        raw = data[p : p + ln]
        p += ln
        if p > len(data):
            raise ValueError(f"DB string exceeds file length at offset {off}")
        return off, raw

    def try_s2(start_p: int, tname: str):
        nonlocal p
        saved = p
        try:
            p = start_p
            _off2, raw2 = read_str()
            if raw2.decode("ascii") != tname:
                p = saved
                return None
            alt_off, alt_raw = read_str()
            if len(alt_raw) > 0:
                if len(alt_raw) >= 200:
                    p = saved
                    return None
                if u32() != 0:
                    p = saved
                    return None
            cols = u32()
            rows = u32()
            if not (0 < cols < 300) or not (0 <= rows < 200000):
                p = saved
                return None
            local_entries: list[tuple[tuple[str, str, str], int, bytes]] = []
            local_entries.append(((tname, "alt", "0"), alt_off, alt_raw))
            col_defs: list[tuple[str, int]] = []
            for _ in range(cols):
                _koff, kraw = read_str()
                kname = kraw.decode("ascii")
                if not (1 <= len(kname) < 80):
                    p = saved
                    return None
                fa = u32()
                if fa not in (1, 2, 3, 4):
                    p = saved
                    return None
                _noff, nraw = read_str()
                if len(nraw) > 60:
                    p = saved
                    return None
                loff, lraw = read_str()
                local_entries.append(((tname, "col", kname), loff, lraw))
                col_defs.append((kname, fa))
            for _ in range(rows):
                if not _is_date(u32()):
                    p = saved
                    return None
                row_id = None
                for ci, (kname, fa) in enumerate(col_defs):
                    if fa in (1, 4):
                        v = u32()
                        if ci == 0:
                            row_id = str(v)
                    elif fa == 2:
                        coff, craw = read_str()
                        if ci == 0:
                            row_id = craw.decode("gbk", errors="replace")
                        if row_id is not None:
                            local_entries.append(((tname, "cell", f"{kname}@{row_id}"), coff, craw))
                    elif fa == 3:
                        u32()
                if not _is_date(u32()):
                    p = saved
                    return None
            return local_entries
        except Exception:
            p = saved
            return None

    while p < len(data):
        if len(data) - p <= 8:
            break
        if not _is_date(u32()):
            raise ValueError(f"Expected DB section date marker at {p - 4}")
        cnt = u32()
        if cnt == 0:
            cnt = u32()
        for ti in range(cnt):
            if ti > 0:
                if not _is_date(u32()):
                    raise ValueError(f"Expected DB table date marker at {p - 4}")
            _noff, nraw = read_str()
            tname = nraw.decode("ascii")
            peek = struct.unpack_from("<I", data, p)[0]
            if _is_date(peek):
                p += 4
            s2_entries = try_s2(p, tname)
            if s2_entries is not None:
                out.extend(s2_entries)
                continue
            alt_off, alt_raw = read_str()
            out.append(((tname, "alt", "0"), alt_off, alt_raw))
            ic = u32()
            for _ in range(ic):
                idx = u32()
                ioff, iraw = read_str()
                out.append(((tname, "item", str(idx)), ioff, iraw))
    if p > len(data):
        raise ValueError("DB parser ran past EOF")
    return out


def apply_db_replacements(raw_db: bytes, replacements: dict[tuple[str, str, str], bytes]) -> bytes:
    """Splice replacement byte payloads by (table, field_kind, field_key) and self-verify."""
    fields = parse_db_fields(raw_db)
    expected: list[tuple[tuple[str, str, str], bytes]] = []
    out = bytearray()
    prev = 0
    for key, len_off, old_raw in fields:
        new_raw = replacements.get(key, old_raw)
        if new_raw is not old_raw and new_raw != old_raw:
            out.extend(raw_db[prev:len_off])
            out.extend(struct.pack("<I", len(new_raw)))
            out.extend(new_raw)
            prev = len_off + 4 + len(old_raw)
        expected.append((key, new_raw))
    out.extend(raw_db[prev:])
    result = bytes(out)
    # Full structured round-trip self-verification
    verify_fields = parse_db_fields(result)
    if [(k, v) for k, _, v in verify_fields] != expected:
        raise RuntimeError("DB round-trip verification FAILED!")
    return result


# ---------------------------------------------------------------------------
# Safe GBK encoding for Italian / European languages
# ---------------------------------------------------------------------------

def encode_gbk_safe(
    text: str,
    mode: str,
    fallback_counts: Counter[str],
) -> bytes:
    if mode == "strict":
        return text.encode("gbk")
    out = bytearray()
    for ch in text:
        if mode == "ascii" and ord(ch) >= 128:
            rep = NON_GBK_FALLBACK.get(ch)
            if rep is None:
                norm = unicodedata.normalize("NFKD", ch)
                rep = "".join(c for c in norm if ord(c) < 128) or "?"
            fallback_counts[ch] += 1
            out.extend(rep.encode("ascii"))
            continue
        try:
            out.extend(ch.encode("gbk"))
        except UnicodeEncodeError:
            rep = NON_GBK_FALLBACK.get(ch)
            if rep is None:
                norm = unicodedata.normalize("NFKD", ch)
                rep = "".join(c for c in norm if ord(c) < 128) or "?"
            fallback_counts[ch] += 1
            out.extend(rep.encode("gbk", errors="replace"))
    return bytes(out)


def align_eol(text: str, orig_raw: bytes) -> str:
    norm = text.replace("\r\n", "\n").replace("\r", "\n")
    if b"\r\n" in orig_raw:
        return norm.replace("\n", "\r\n")
    if b"\r" in orig_raw:
        return norm.replace("\n", "\r")
    return norm


# ---------------------------------------------------------------------------
# Flexible Crowdin CSV / Chrome JSON / ZIP loader
# ---------------------------------------------------------------------------

def _pick_csv_columns(fieldnames: list[str], forced_tr: str | None) -> tuple[str | None, str | None, str | None]:
    norm_map = {fn.strip().lower().lstrip("\ufeff"): fn for fn in fieldnames}

    id_candidates = ["id", "identifier", "key", "string identifier", "string key", "context"]
    id_col = next((norm_map[c] for c in id_candidates if c in norm_map), None)

    src_candidates = ["中文", "source", "source string", "original", "original_text", "zh-cn", "zh"]
    src_col = next((norm_map[c] for c in src_candidates if c in norm_map), None)

    if forced_tr:
        tr_col = norm_map.get(forced_tr.strip().lower())
        if not tr_col:
            raise SystemExit(f"[ERROR] Column '{forced_tr}' not found in CSV headers: {fieldnames}")
        return id_col, src_col, tr_col

    tr_candidates = [
        "译文", "translation", "italian", "it", "it-it", "target",
        "target string", "text", "english", "en", "translated",
    ]
    tr_col = next((norm_map[c] for c in tr_candidates if c in norm_map), None)
    if not tr_col:
        # Fallback: last column that isn't id/source/metadata
        skip = {c for c in [id_col, src_col] if c}
        candidates = [fn for fn in fieldnames if fn not in skip]
        if candidates:
            tr_col = candidates[-1]
    return id_col, src_col, tr_col


def _load_json_bytes(raw: bytes, label: str, translations: dict[str, tuple[str, str]], is_csv_escaped: list[str]) -> int:
    data = json.loads(raw.decode("utf-8-sig"))
    if not isinstance(data, dict):
        return 0
    loaded = 0
    for k, v in data.items():
        if not isinstance(k, str) or not ID_RE.match(k):
            continue
        if isinstance(v, dict) and isinstance(v.get("message"), str):
            msg = v["message"]
        elif isinstance(v, str):
            msg = v
        else:
            continue
        if msg.strip():
            translations[k] = (msg, "json")
            loaded += 1
    if loaded:
        print(f"[INFO] Loaded {loaded} string(s) from JSON: {label}")
    return loaded


def _load_csv_bytes(raw: bytes, label: str, translations: dict[str, tuple[str, str]], forced_tr: str | None) -> int:
    text = raw.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        return 0
    id_col, src_col, tr_col = _pick_csv_columns(reader.fieldnames, forced_tr)
    if not tr_col:
        return 0
    loaded = 0
    for row in reader:
        raw_id = (row.get(id_col) or "").strip() if id_col else ""
        if not ID_RE.match(raw_id):
            # Fallback: look for any cell matching ^D\d{5}$ or ^B\d{5}$ (e.g. Crowdin Context column)
            raw_id = ""
            for val in row.values():
                cand = (val or "").strip()
                if ID_RE.match(cand):
                    raw_id = cand
                    break
        if not raw_id:
            continue
        tr = row.get(tr_col) or ""
        if not tr.strip():
            continue
        if src_col:
            src = row.get(src_col) or ""
            if tr.strip() == src.strip():
                continue
        translations[raw_id] = (tr, "csv")
        loaded += 1
    if loaded:
        print(f"[INFO] Loaded {loaded} string(s) from CSV ({tr_col}): {label}")
    return loaded


def load_inputs(paths: list[pathlib.Path], forced_tr: str | None) -> dict[str, tuple[str, str]]:
    translations: dict[str, tuple[str, str]] = {}
    expanded: list[pathlib.Path] = []
    for p in paths:
        if p.is_dir():
            for child in sorted(p.rglob("*")):
                if child.is_file() and child.suffix.lower() in (".csv", ".json", ".zip"):
                    expanded.append(child)
        elif p.is_file():
            expanded.append(p)
        else:
            raise SystemExit(f"[ERROR] Input path not found: {p}")

    for p in expanded:
        suf = p.suffix.lower()
        if suf == ".json":
            _load_json_bytes(p.read_bytes(), p.name, translations, [])
        elif suf == ".csv":
            _load_csv_bytes(p.read_bytes(), p.name, translations, forced_tr)
        elif suf == ".zip":
            with zipfile.ZipFile(p, "r") as z:
                for info in sorted(z.infolist(), key=lambda x: x.filename):
                    if info.is_dir():
                        continue
                    lsuf = pathlib.Path(info.filename).suffix.lower()
                    if lsuf == ".json":
                        _load_json_bytes(z.read(info.filename), f"{p.name}:{info.filename}", translations, [])
                    elif lsuf == ".csv":
                        _load_csv_bytes(z.read(info.filename), f"{p.name}:{info.filename}", translations, forced_tr)
    return translations


# ---------------------------------------------------------------------------
# Main conversion pipeline
# ---------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(
        description="Convert Crowdin CSV/JSON exports directly into PAL4 .csb and .db files (no manual line wrapping)."
    )
    parser.add_argument("--input", "-i", nargs="+", required=True, help="Crowdin CSV/JSON/ZIP file(s) or folder(s).")
    parser.add_argument("--game-root", type=pathlib.Path, default=None, help="Steam game root containing gamedata\\script.cpk & database.cpk.")
    parser.add_argument("--base-script-dir", type=pathlib.Path, default=None, help="Optional unpacked original .csb folder.")
    parser.add_argument("--base-db-dir", type=pathlib.Path, default=None, help="Optional unpacked original .db folder.")
    parser.add_argument("--key-map", type=pathlib.Path, default=pathlib.Path(__file__).with_name("pal4_key_map.json"))
    parser.add_argument("--out-gamedata", type=pathlib.Path, required=True, help="Output gamedata folder (e.g. my_italian_files\\gamedata).")
    parser.add_argument("--translation-col", default=None, help="Explicit CSV translation column header.")
    parser.add_argument("--non-gbk", choices=["fallback", "strict", "ascii"], default="fallback", help="How to encode characters outside GBK.")
    parser.add_argument("--strict-tags", action="store_true", help="Fail if <colour>/<dc0> tags appear unbalanced.")
    args = parser.parse_args()

    if not args.key_map.is_file():
        raise SystemExit(f"[ERROR] Key map not found: {args.key_map}")
    kmap = json.loads(args.key_map.read_text(encoding="utf-8"))
    dlg_map: dict[str, list] = kmap["dialogue"]
    db_map: dict[str, list] = kmap["database"]

    inputs = [pathlib.Path(x) for x in args.input]
    translations = load_inputs(inputs, args.translation_col)
    if not translations:
        print("[WARN] No non-empty D##### or B##### translations found in input(s).")
        return 0

    dlg_edits: dict[str, list[tuple[str, int, int, str, str, str]]] = {}
    db_edits: dict[str, dict[tuple[str, str, str], tuple[str, str, str, str]]] = {}
    unknown_ids = 0

    for tid, (text, src_kind) in translations.items():
        if tid.startswith("D"):
            meta = dlg_map.get(tid)
            if not meta:
                unknown_ids += 1
                continue
            csb_name, len_off, old_len, old_h8 = meta
            dlg_edits.setdefault(csb_name, []).append((tid, len_off, old_len, old_h8, text, src_kind))
        elif tid.startswith("B"):
            meta = db_map.get(tid)
            if not meta:
                unknown_ids += 1
                continue
            dbname, tbl, fkind, fkey, old_h8 = meta
            db_edits.setdefault(dbname, {})[(tbl, fkind, fkey)] = (tid, old_h8, text, src_kind)

    print(
        f"[INFO] Mapped {sum(len(v) for v in dlg_edits.values())} dialogue row(s) across {len(dlg_edits)} .csb file(s), "
        f"and {sum(len(v) for v in db_edits.values())} database row(s) across {len(db_edits)} .db file(s)."
    )
    if unknown_ids:
        print(f"[WARN] Ignored {unknown_ids} unrecognized ID(s).")

    # Load base original .csb and .db files (read-only)
    base_scripts: dict[str, bytes] = {}
    base_dbs: dict[str, bytes] = {}

    if dlg_edits:
        if args.base_script_dir:
            for p in args.base_script_dir.iterdir():
                if p.is_file() and p.suffix.lower() == ".csb":
                    base_scripts[p.name.lower()] = p.read_bytes()
        elif args.game_root:
            sc_cpk = args.game_root / "gamedata" / "script.cpk"
            if not sc_cpk.is_file():
                raise SystemExit(f"[ERROR] Steam script.cpk not found: {sc_cpk}")
            print(f"[INFO] Reading original scripts from {sc_cpk} ...")
            for rel, data in extract_cpk(sc_cpk).items():
                name = rel.rsplit("/", 1)[-1]
                if name.lower().endswith(".csb"):
                    base_scripts[name.lower()] = data
        else:
            raise SystemExit("[ERROR] Provide --game-root or --base-script-dir for dialogue .csb conversion.")

    if db_edits:
        if args.base_db_dir:
            for p in args.base_db_dir.iterdir():
                if p.is_file() and p.suffix.lower() == ".db":
                    base_dbs[p.name.lower()] = p.read_bytes()
        elif args.game_root:
            db_cpk = args.game_root / "gamedata" / "database.cpk"
            if not db_cpk.is_file():
                raise SystemExit(f"[ERROR] Steam database.cpk not found: {db_cpk}")
            print(f"[INFO] Reading original databases from {db_cpk} ...")
            for rel, data in extract_cpk(db_cpk).items():
                name = rel.rsplit("/", 1)[-1]
                if name.lower().endswith(".db"):
                    base_dbs[name.lower()] = data
        else:
            raise SystemExit("[ERROR] Provide --game-root or --base-db-dir for database .db conversion.")

    fallback_counts: Counter[str] = Counter()
    tag_warnings = 0

    # 1. Apply dialogue edits to .csb files (NO manual line wrapping!)
    if dlg_edits:
        out_sc_dir = args.out_gamedata / "EditData" / "script"
        out_sc_dir.mkdir(parents=True, exist_ok=True)
        for csb_name, items in sorted(dlg_edits.items()):
            orig_bytes = base_scripts.get(csb_name.lower())
            if orig_bytes is None:
                raise SystemExit(f"[ERROR] Base CSB not found: {csb_name}")
            data = bytearray(orig_bytes)
            delta = 0
            applied = 0
            for tid, base_off, old_len, old_h8, text, _src_kind in sorted(items, key=lambda x: x[1]):
                cur_off = base_off + delta
                cur_len = struct.unpack_from("<I", data, cur_off)[0]
                old_raw = bytes(data[cur_off + 4 : cur_off + 4 + cur_len])
                if cur_len != old_len or sha8(old_raw) != old_h8:
                    raise SystemExit(
                        f"[ERROR] Baseline mismatch in {csb_name} for {tid} at offset 0x{base_off:X} "
                        f"(expected len={old_len} hash={old_h8}, got len={cur_len} hash={sha8(old_raw)}). "
                        "Make sure you are using original Steam script.cpk."
                    )
                orig_text = old_raw.decode("gbk", errors="replace")
                orig_tags = TAG_RE.findall(orig_text)
                clean_text = text.replace("\r\n", "\n").replace("\r", "\n")
                new_tags = TAG_RE.findall(clean_text)
                if orig_tags != new_tags:
                    tag_warnings += 1
                    if args.strict_tags:
                        raise SystemExit(f"[ERROR] Tag mismatch in {tid}: orig={orig_tags} new={new_tags}")
                aligned = align_eol(clean_text, old_raw)
                new_raw = encode_gbk_safe(aligned, args.non_gbk, fallback_counts)
                data[cur_off + 4 : cur_off + 4 + old_len] = new_raw
                struct.pack_into("<I", data, cur_off, len(new_raw))
                delta += len(new_raw) - old_len
                applied += 1
            struct.pack_into("<I", data, 0, len(data) - 4)
            out_path = out_sc_dir / csb_name
            out_path.write_bytes(data)
            print(f"[OK]   CSB {csb_name}: {applied} row(s), {len(data)} bytes")

    # 2. Apply database edits via lossless structured parser/serializer
    if db_edits:
        out_db_dir = args.out_gamedata / "database"
        out_db_dir.mkdir(parents=True, exist_ok=True)
        for dbname, edits in sorted(db_edits.items()):
            orig_bytes = base_dbs.get(dbname.lower())
            if orig_bytes is None:
                raise SystemExit(f"[ERROR] Base DB not found: {dbname}")
            orig_index = {k: raw for k, _off, raw in parse_db_fields(orig_bytes)}
            replacements: dict[tuple[str, str, str], bytes] = {}
            for key, (tid, old_h8, text, src_kind) in edits.items():
                old_raw = orig_index.get(key)
                if old_raw is None:
                    raise SystemExit(f"[ERROR] DB field missing in {dbname} for {tid}: {key}")
                if sha8(old_raw) != old_h8:
                    raise SystemExit(
                        f"[ERROR] DB baseline mismatch in {dbname} for {tid} ({key}): "
                        f"expected hash={old_h8}, got {sha8(old_raw)}. "
                        "Make sure you are using original Steam database.cpk."
                    )
                if src_kind == "csv":
                    # CSV exports escape embedded newlines as literal \n
                    clean_text = text.replace("\\r\\n", "\n").replace("\\n", "\n")
                else:
                    clean_text = text.replace("\r\n", "\n").replace("\r", "\n")
                orig_text = old_raw.decode("gbk", errors="replace")
                if TAG_RE.findall(orig_text) != TAG_RE.findall(clean_text):
                    tag_warnings += 1
                    if args.strict_tags:
                        raise SystemExit(f"[ERROR] Tag mismatch in {tid}")
                aligned = align_eol(clean_text, old_raw)
                replacements[key] = encode_gbk_safe(aligned, args.non_gbk, fallback_counts)
            new_db = apply_db_replacements(orig_bytes, replacements)
            out_path = out_db_dir / dbname
            out_path.write_bytes(new_db)
            print(f"[OK]   DB  {dbname}: {len(replacements)} field(s), {len(new_db)} bytes (round-trip verified)")

    if tag_warnings:
        print(f"[WARN] {tag_warnings} string(s) had different <...> markup tags than original source.")
    if fallback_counts:
        summary = ", ".join(
            f"U+{ord(ch):04X}({NON_GBK_FALLBACK.get(ch, '?')})x{cnt}"
            for ch, cnt in fallback_counts.most_common(20)
        )
        total_fb = sum(fallback_counts.values())
        print(f"[INFO] Non-GBK fallback applied {total_fb} time(s): {summary}")
    print("[DONE] Conversion complete. No manual line breaks were added (runtime daoanlan.wordwrap handles wrapping).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
