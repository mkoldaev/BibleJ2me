#!/usr/bin/env python3
"""
Генератор J2ME-приложений Библии (MIDP 2.0 / CLDC 1.1) на всех 110 языках из BibleXML.

Для каждого языка создаёт в dist/<lang>/:
  - <lang>-bible.jar / .jad   — Полная Библия (66 книг)
  - Если полная Библия > 1 000 000 байт (лимит Nokia 3110 classic = 1 МБ):
      - Если Ветхий Завет <= 1 000 000 байт:
          <lang>-ot.jar / .jad  — Ветхий Завет (39 книг, <= 1 МБ)
          <lang>-nt.jar / .jad  — Новый Завет (27 книг, <= 400 КБ)
      - Иначе (самые объёмные переводы):
          <lang>-ot1.jar / .jad — Ветхий Завет, ч. 1 (Бытие – Псалтирь, <= 650 КБ)
          <lang>-ot2.jar / .jad — Ветхий Завет, ч. 2 (Притчи – Малахия, <= 650 КБ)
          <lang>-nt.jar / .jad  — Новый Завет (27 книг, <= 400 КБ)

Также формирует dist/catalog.json со списком всех 110 языков, файлов и размеров.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import shutil
import struct
import subprocess
import time
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from pathlib import Path

from build_engine import build_engine

BIBLEXML_RAW_BASE = "https://raw.githubusercontent.com/mkoldaev/BibleXML/main"
NOKIA_LIMIT_BYTES = 1_000_000  # Запас ~48 КБ до жёсткого лимита 1 048 576 Б Nokia 3110 classic (S40 3rd Ed)

ENGLISH_NAMES_FALLBACK = {
    "as": "Assamese", "az": "Azerbaijani", "ba": "Bashkir", "bs": "Bosnian",
    "ca": "Catalan", "ce": "Chechen", "ceb": "Cebuano", "cu": "Church Slavonic",
    "cv": "Chuvash", "cy": "Welsh", "eo": "Esperanto", "eu": "Basque",
    "ga": "Irish", "gd": "Scottish Gaelic", "gl": "Galician", "gn": "Guarani",
    "gu": "Gujarati", "ha": "Hausa", "ht": "Haitian Creole", "id": "Indonesian",
    "ig": "Igbo", "jv": "Javanese", "km": "Khmer", "kn": "Kannada",
    "ku": "Kurdish", "ky": "Kyrgyz", "ln": "Lingala", "lo": "Lao",
    "mg": "Malagasy", "mi": "Maori", "ml": "Malayalam", "mn": "Mongolian",
    "mr": "Marathi", "ms": "Malay", "mt": "Maltese", "my": "Burmese",
    "ne": "Nepali", "om": "Oromo", "or": "Odia", "pa": "Punjabi",
    "ps": "Pashto", "qu": "Quechua", "rw": "Kinyarwanda", "sd": "Sindhi",
    "si": "Sinhala", "sl": "Slovenian", "sn": "Shona", "so": "Somali",
    "su": "Sundanese", "syr": "Syriac", "te": "Telugu", "tg": "Tajik",
    "ti": "Tigrinya", "tk": "Turkmen", "tt": "Tatar", "ug": "Uyghur",
    "uz": "Uzbek", "xh": "Xhosa", "yo": "Yoruba", "zu": "Zulu",
}

UI_KEY_ORDER = [
    "app_name", "desc", "ot", "nt", "chapter", "psalm",
    "select", "back", "exit", "next", "prev", "continue",
    "bookmarks", "add_bm", "font", "delete", "about",
    "font_s", "font_m", "font_l", "saved", "empty", "menu", "books",
]


def to_modified_utf8(s: str) -> bytes:
    """Кодирует строку в Java Modified UTF-8 для DataInputStream.readUTF()."""
    out = bytearray()
    for ch in s:
        cp = ord(ch)
        if cp > 0xFFFF:
            # Суррогатная пара UTF-16 -> два 3-байтных Modified UTF-8
            cp2 = cp - 0x10000
            hi = 0xD800 + (cp2 >> 10)
            lo = 0xDC00 + (cp2 & 0x3FF)
            for u in (hi, lo):
                out.append(0xE0 | ((u >> 12) & 0x0F))
                out.append(0x80 | ((u >> 6) & 0x3F))
                out.append(0x80 | (u & 0x3F))
        elif cp == 0:
            out.extend((0xC0, 0x80))
        elif cp <= 0x7F:
            out.append(cp)
        elif cp <= 0x7FF:
            out.append(0xC0 | ((cp >> 6) & 0x1F))
            out.append(0x80 | (cp & 0x3F))
        else:
            out.append(0xE0 | ((cp >> 12) & 0x0F))
            out.append(0x80 | ((cp >> 6) & 0x3F))
            out.append(0x80 | (cp & 0x3F))
    return bytes(out)


def write_java_utf(buf: bytearray, s: str) -> None:
    enc = to_modified_utf8(s)
    if len(enc) > 65535:
        enc = enc[:65535]
    buf.extend(struct.pack(">H", len(enc)))
    buf.extend(enc)


def sanitize_ascii(s: str, max_len: int = 44) -> str:
    clean = re.sub(r"[^\x20-\x7E]", "", s).strip()
    clean = re.sub(r"\s+", " ", clean)
    return clean[:max_len]


def find_or_download_xml(entry: dict, xml_dir: Path | None, cache_dir: Path) -> Path:
    rel = entry["xmlFile"]
    if xml_dir:
        cand = xml_dir / rel
        if cand.is_file():
            return cand
    cached = cache_dir / rel
    if cached.is_file() and cached.stat().st_size > 1000:
        return cached
    cached.parent.mkdir(parents=True, exist_ok=True)
    url = f"{BIBLEXML_RAW_BASE}/{rel}"
    if shutil.which("curl"):
        subprocess.run(["curl", "-fsSL", "--retry", "3", url, "-o", str(cached)], check=True)
    else:
        urllib.request.urlretrieve(url, cached)
    return cached


def parse_xml(xml_path: Path) -> dict:
    tree = ET.parse(xml_path)
    root = tree.getroot()

    version_el = root.find(".//version")
    version_title = (version_el.text or "").strip() if version_el is not None else ""

    ch_el = root.find(".//chapterviews/chapter")
    ps_el = root.find(".//chapterviews/psalom")
    chapter_label = (ch_el.attrib.get("name") or "Chapter").strip() if ch_el is not None else "Chapter"
    psalm_label = (ps_el.attrib.get("name") or chapter_label).strip() if ps_el is not None else chapter_label

    book_names_map: dict[int, str] = {}
    for idx, b_el in enumerate(root.findall("./booknames/book"), start=1):
        idbook = b_el.attrib.get("idbook", f"book{idx}")
        m = re.search(r"(\d+)$", idbook)
        bid = int(m.group(1)) if m else idx
        book_names_map[bid] = (b_el.attrib.get("name") or f"Book {bid}").strip()

    books: list[dict] = []
    for bt in root.findall("./booktext"):
        bid_str = bt.attrib.get("id", "")
        m = re.search(r"(\d+)$", bid_str)
        if not m:
            continue
        bid = int(m.group(1))
        ch_map: dict[int, list[tuple[int, str]]] = {}
        ch_fallback = 0
        for c_el in bt.findall("./chapter"):
            cid_str = c_el.attrib.get("id", "")
            cm = re.search(r"\.(\d+)$", cid_str)
            ch_num = int(cm.group(1)) if cm else (ch_fallback + 1)
            ch_fallback = max(ch_fallback, ch_num)
            v_list: list[tuple[int, str]] = []
            v_fallback = 0
            for v_el in c_el.findall("./verse"):
                v_fallback += 1
                vid_str = v_el.attrib.get("id", "")
                vm = re.search(r"\.(\d+)$", vid_str)
                v_num = int(vm.group(1)) if vm else v_fallback
                text = (v_el.text or "").replace("\r", " ").replace("\n", " ").strip()
                if not text:
                    continue
                v_list.append((v_num, text))
            if v_list:
                ch_map[ch_num] = v_list
        chapters_ordered = [ch_map[k] for k in sorted(ch_map.keys())]
        books.append({
            "id": bid,
            "name": book_names_map.get(bid, f"Book {bid}"),
            "chapters": chapters_ordered,
        })

    books.sort(key=lambda x: x["id"])
    return {
        "versionTitle": version_title,
        "chapterLabel": chapter_label,
        "psalmLabel": psalm_label,
        "books": books,
    }


def encode_chapter(verses: list[tuple[int, str]], cmap: dict[str, int]) -> bytes:
    out = bytearray()
    expected = 1
    nl_code = cmap["\n"]
    n_verses = len(verses)
    for vi, (v_num, text) in enumerate(verses):
        if v_num != expected and 0 <= v_num <= 255:
            out.append(254)
            out.append(v_num)
            expected = v_num
        for ch in text:
            idx = cmap.get(ch)
            if idx is not None:
                out.append(idx)
            else:
                cp = ord(ch)
                if cp <= 0xFFFF:
                    out.append(255)
                    out.append((cp >> 8) & 0xFF)
                    out.append(cp & 0xFF)
                else:
                    # Суррогатная пара UTF-16
                    cp2 = cp - 0x10000
                    hi = 0xD800 + (cp2 >> 10)
                    lo = 0xDC00 + (cp2 & 0x3FF)
                    out.extend((255, (hi >> 8) & 0xFF, hi & 0xFF))
                    out.extend((255, (lo >> 8) & 0xFF, lo & 0xFF))
        if vi + 1 < n_verses:
            out.append(nl_code)
        expected += 1
    return bytes(out)


def build_volume_jar_jad(
    out_dir: Path,
    base_name: str,
    midlet_name: str,
    midlet_desc: str,
    info_url: str,
    volume_mode: int,
    books: list[dict],
    ui_list: list[str],
    num_blocks: int,
    engine_files: list[tuple[str, bytes]],
    icon_bytes: bytes,
) -> dict:
    # 1. Палитра до 253 самых частых BMP-символов (включая '\n')
    cnt: Counter[str] = Counter()
    for b in books:
        for verses in b["chapters"]:
            for _, txt in verses:
                cnt.update(txt)
    cnt["\n"] = 10**9  # Гарантированно в палитре

    palette_chars = [ch for ch, _ in cnt.most_common() if ord(ch) <= 0xFFFF][:253]
    cmap = {ch: i for i, ch in enumerate(palette_chars)}

    # 2. Распределение книг по блокам /d0..d{num_blocks-1}
    total_books = len(books)
    actual_blocks = max(1, min(num_blocks, total_books))
    blocks_data: list[bytearray] = [bytearray() for _ in range(actual_blocks)]

    nt_start_index = total_books
    for idx, b in enumerate(books):
        if b["id"] >= 40:
            nt_start_index = idx
            break

    book_block_ids: list[int] = []
    book_ch_meta: list[list[tuple[int, int]]] = []

    for bi, b in enumerate(books):
        if volume_mode == 0 and nt_start_index > 0 and nt_start_index < total_books and actual_blocks >= 6:
            # 4 блока под ВЗ, 2 блока под НЗ
            if bi < nt_start_index:
                blk = (bi * 4) // nt_start_index
            else:
                nt_len = total_books - nt_start_index
                blk = 4 + (((bi - nt_start_index) * (actual_blocks - 4)) // nt_len)
        else:
            blk = (bi * actual_blocks) // total_books
        book_block_ids.append(blk)

        ch_list: list[tuple[int, int]] = []
        buf = blocks_data[blk]
        for verses in b["chapters"]:
            enc = encode_chapter(verses, cmap)
            off = len(buf)
            buf.extend(enc)
            ch_list.append((off, len(enc)))
        book_ch_meta.append(ch_list)

    # 3. Сериализация /m
    m_buf = bytearray()
    m_buf.append(volume_mode & 0xFF)
    m_buf.extend(struct.pack(">H", len(ui_list)))
    for s in ui_list:
        write_java_utf(m_buf, s)
    m_buf.extend(struct.pack(">H", len(palette_chars)))
    for ch in palette_chars:
        m_buf.extend(struct.pack(">H", ord(ch)))
    m_buf.extend(struct.pack(">HH", total_books, nt_start_index))

    total_chapters = 0
    for bi, b in enumerate(books):
        m_buf.extend(struct.pack(">h", b["id"]))
        write_java_utf(m_buf, b["name"])
        m_buf.append(book_block_ids[bi] & 0xFF)
        ch_list = book_ch_meta[bi]
        total_chapters += len(ch_list)
        m_buf.extend(struct.pack(">H", len(ch_list)))
        for off, length in ch_list:
            m_buf.extend(struct.pack(">II", off, length))

    # 4. Формирование MANIFEST.MF (строго ASCII, <= 70 байт на строку, CRLF)
    m_name = sanitize_ascii(midlet_name, 32)
    m_desc = sanitize_ascii(midlet_desc, 48)
    manifest_lines = [
        "Manifest-Version: 1.0",
        f"MIDlet-Name: {m_name}",
        "MIDlet-Version: 1.0.0",
        "MIDlet-Vendor: theholybible.site",
        f"MIDlet-Description: {m_desc}",
        f"MIDlet-Info-URL: {info_url}",
        f"MIDlet-1: {m_name}, /i.png, BibleMidlet",
        "MIDlet-Icon: /i.png",
        "MicroEdition-Profile: MIDP-2.0",
        "MicroEdition-Configuration: CLDC-1.1",
    ]
    manifest_bytes = ("\r\n".join(manifest_lines) + "\r\n").encode("ascii")

    # 5. Сборка JAR (META-INF/MANIFEST.MF обязательно первой записью!)
    jar_filename = f"{base_name}.jar"
    jad_filename = f"{base_name}.jad"
    jar_path = out_dir / jar_filename
    jad_path = out_dir / jad_filename

    fixed_dt = (2026, 1, 1, 0, 0, 0)

    def add_entry(zf: zipfile.ZipFile, name: str, data: bytes) -> None:
        zi = zipfile.ZipInfo(filename=name, date_time=fixed_dt)
        zi.compress_type = zipfile.ZIP_DEFLATED
        zf.writestr(zi, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)

    with zipfile.ZipFile(jar_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        add_entry(zf, "META-INF/MANIFEST.MF", manifest_bytes)
        for cls_name, cls_bytes in engine_files:
            add_entry(zf, cls_name, cls_bytes)
        add_entry(zf, "i.png", icon_bytes)
        add_entry(zf, "m", bytes(m_buf))
        for blk_idx, blk_bytes in enumerate(blocks_data):
            add_entry(zf, f"d{blk_idx}", bytes(blk_bytes))

    jar_size = jar_path.stat().st_size

    # 6. Формирование парного .jad с точным MIDlet-Jar-Size и относительным MIDlet-Jar-URL
    jad_lines = [
        f"MIDlet-Name: {m_name}",
        "MIDlet-Version: 1.0.0",
        "MIDlet-Vendor: theholybible.site",
        f"MIDlet-Description: {m_desc}",
        f"MIDlet-Info-URL: {info_url}",
        f"MIDlet-1: {m_name}, /i.png, BibleMidlet",
        "MIDlet-Icon: /i.png",
        f"MIDlet-Jar-URL: {jar_filename}",
        f"MIDlet-Jar-Size: {jar_size}",
        "MicroEdition-Profile: MIDP-2.0",
        "MicroEdition-Configuration: CLDC-1.1",
    ]
    jad_path.write_bytes(("\r\n".join(jad_lines) + "\r\n").encode("ascii"))

    return {
        "jar": jar_filename,
        "jad": jad_filename,
        "size": jar_size,
        "midletName": m_name,
        "books": total_books,
        "chapters": total_chapters,
        "nokia3110": jar_size <= NOKIA_LIMIT_BYTES,
    }


def make_ui_list(
    entry: dict,
    parsed: dict,
    ui_default: dict[str, str],
    ui_lang: dict[str, str],
    ot_suffix: str = "",
) -> list[str]:
    merged = dict(ui_default)
    merged.update(ui_lang)
    merged["app_name"] = entry.get("iconLabel") or "Bible"
    merged["desc"] = parsed["versionTitle"] or entry.get("translationName", "")
    merged["chapter"] = parsed["chapterLabel"]
    merged["psalm"] = parsed["psalmLabel"]
    if ot_suffix:
        merged["ot"] = f"{merged['ot']} {ot_suffix}"
    return [merged[k] for k in UI_KEY_ORDER]


def build_language_worker(task: tuple) -> dict:
    entry, xml_dir_str, cache_dir_str, dist_dir_str, ui_default, ui_lang, engine_files, icon_bytes = task
    code = entry["code"]
    xml_dir = Path(xml_dir_str) if xml_dir_str else None
    cache_dir = Path(cache_dir_str)
    lang_out = Path(dist_dir_str) / code
    if lang_out.exists():
        shutil.rmtree(lang_out)
    lang_out.mkdir(parents=True, exist_ok=True)

    xml_path = find_or_download_xml(entry, xml_dir, cache_dir)
    parsed = parse_xml(xml_path)
    books = parsed["books"]

    english_name = entry.get("englishName") or ENGLISH_NAMES_FALLBACK.get(code) or code.upper()
    code_up = code.upper()
    info_url = f"https://theholybible.site/{code}"

    ui_full = make_ui_list(entry, parsed, ui_default, ui_lang)

    # 1. Полная Библия (66 книг)
    full_info = build_volume_jar_jad(
        out_dir=lang_out,
        base_name=f"{code}-bible",
        midlet_name=f"Bible {code_up}",
        midlet_desc=f"{english_name} Holy Bible",
        info_url=info_url,
        volume_mode=0,
        books=books,
        ui_list=ui_full,
        num_blocks=6,
        engine_files=engine_files,
        icon_bytes=icon_bytes,
    )
    full_info["kind"] = "full"

    volumes = [full_info]

    # 2. Если полная Библия превышает 1 МБ (лимит Nokia 3110 classic), собираем компактные тома <= 1 МБ
    if full_info["size"] > NOKIA_LIMIT_BYTES:
        ot_books = [b for b in books if b["id"] < 40]
        nt_books = [b for b in books if b["id"] >= 40]

        ot_info = build_volume_jar_jad(
            out_dir=lang_out,
            base_name=f"{code}-ot",
            midlet_name=f"Bible {code_up} OT",
            midlet_desc=f"{english_name} Old Testament",
            info_url=info_url,
            volume_mode=1,
            books=ot_books,
            ui_list=ui_full,
            num_blocks=4,
            engine_files=engine_files,
            icon_bytes=icon_bytes,
        )
        ot_info["kind"] = "ot"

        if ot_info["size"] <= NOKIA_LIMIT_BYTES:
            volumes.append(ot_info)
        else:
            # Удаляем >1МБ OT и делим на 2 части (Бытие–Псалтирь и Притчи–Малахия)
            (lang_out / ot_info["jar"]).unlink(missing_ok=True)
            (lang_out / ot_info["jad"]).unlink(missing_ok=True)

            ot1_books = [b for b in ot_books if b["id"] <= 19]
            ot2_books = [b for b in ot_books if b["id"] >= 20]

            ot1_info = build_volume_jar_jad(
                out_dir=lang_out,
                base_name=f"{code}-ot1",
                midlet_name=f"Bible {code_up} OT1",
                midlet_desc=f"{english_name} OT Part 1",
                info_url=info_url,
                volume_mode=3,
                books=ot1_books,
                ui_list=make_ui_list(entry, parsed, ui_default, ui_lang, "(1/2)"),
                num_blocks=2,
                engine_files=engine_files,
                icon_bytes=icon_bytes,
            )
            ot1_info["kind"] = "ot1"

            ot2_info = build_volume_jar_jad(
                out_dir=lang_out,
                base_name=f"{code}-ot2",
                midlet_name=f"Bible {code_up} OT2",
                midlet_desc=f"{english_name} OT Part 2",
                info_url=info_url,
                volume_mode=4,
                books=ot2_books,
                ui_list=make_ui_list(entry, parsed, ui_default, ui_lang, "(2/2)"),
                num_blocks=2,
                engine_files=engine_files,
                icon_bytes=icon_bytes,
            )
            ot2_info["kind"] = "ot2"

            volumes.extend([ot1_info, ot2_info])

        nt_info = build_volume_jar_jad(
            out_dir=lang_out,
            base_name=f"{code}-nt",
            midlet_name=f"Bible {code_up} NT",
            midlet_desc=f"{english_name} New Testament",
            info_url=info_url,
            volume_mode=2,
            books=nt_books,
            ui_list=ui_full,
            num_blocks=2,
            engine_files=engine_files,
            icon_bytes=icon_bytes,
        )
        nt_info["kind"] = "nt"
        volumes.append(nt_info)

    return {
        "code": code,
        "nativeName": entry["nativeName"],
        "englishName": english_name,
        "russianName": entry.get("russianName", ""),
        "translationName": entry.get("translationName", parsed["versionTitle"]),
        "iconLabel": entry.get("iconLabel", "Bible"),
        "isRtl": bool(entry.get("isRtl", False)),
        "singleJarNokia3110": full_info["size"] <= NOKIA_LIMIT_BYTES,
        "volumes": volumes,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Build J2ME Bible JAR/JAD apps for 110 languages")
    parser.add_argument("--xml-dir", default="", help="Path to local BibleXML clone (defaults to ../BibleXML)")
    parser.add_argument("--langs", default="", help="Comma-separated language codes subset (default: all 110)")
    parser.add_argument("--workers", type=int, default=min(8, os.cpu_count() or 4), help="Parallel worker processes")
    parser.add_argument("--skip-engine", action="store_true", help="Reuse already compiled engine classes")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    if args.skip_engine and (repo_root / ".cache" / "engine" / "classes" / "BibleMidlet.class").is_file():
        engine_dir = repo_root / ".cache" / "engine" / "classes"
    else:
        engine_dir = build_engine(repo_root)

    engine_files: list[tuple[str, bytes]] = []
    for p in sorted(engine_dir.rglob("*.class")):
        rel = p.relative_to(engine_dir).as_posix()
        engine_files.append((rel, p.read_bytes()))

    icon_bytes = (repo_root / "assets" / "icon.png").read_bytes()
    langs_all = json.loads((repo_root / "config" / "languages.json").read_text(encoding="utf-8"))
    ui_all = json.loads((repo_root / "config" / "ui_strings.json").read_text(encoding="utf-8"))
    ui_default = ui_all["_default"]

    if args.langs:
        wanted = {x.strip() for x in args.langs.split(",") if x.strip()}
        entries = [e for e in langs_all if e["code"] in wanted]
    else:
        entries = langs_all

    if args.xml_dir:
        xml_dir_str = str(Path(args.xml_dir).resolve())
    else:
        sibling = repo_root.parent / "BibleXML"
        xml_dir_str = str(sibling) if sibling.is_dir() else ""

    cache_dir = repo_root / ".cache" / "biblexml"
    dist_dir = repo_root / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.time()
    print(f"Building J2ME MIDP 2.0 / CLDC 1.1 apps for {len(entries)} languages (workers={args.workers})...")

    tasks = [
        (
            entry,
            xml_dir_str,
            str(cache_dir),
            str(dist_dir),
            ui_default,
            ui_all.get(entry["code"], {}),
            engine_files,
            icon_bytes,
        )
        for entry in entries
    ]

    results: list[dict] = []
    with concurrent.futures.ProcessPoolExecutor(max_workers=args.workers) as pool:
        for i, res in enumerate(pool.map(build_language_worker, tasks), start=1):
            results.append(res)
            if i % 10 == 0 or i == len(tasks):
                vols = ", ".join(f"{v['kind']}={v['size'] // 1024}KB" for v in res["volumes"])
                print(f"  [{i:3d}/{len(tasks)}] {res['code']:4s} ({res['englishName']}): {vols}")

    results.sort(key=lambda x: x["code"])

    total_jars = sum(len(r["volumes"]) for r in results)
    total_bytes = sum(v["size"] for r in results for v in r["volumes"])
    single_nokia = sum(1 for r in results if r["singleJarNokia3110"])
    split_2 = sum(1 for r in results if not r["singleJarNokia3110"] and len(r["volumes"]) == 3)
    split_3 = sum(1 for r in results if not r["singleJarNokia3110"] and len(r["volumes"]) == 4)

    catalog = {
        "version": "1.0.0",
        "profile": "MIDP-2.0",
        "configuration": "CLDC-1.1",
        "nokiaLimitBytes": NOKIA_LIMIT_BYTES,
        "languagesCount": len(results),
        "totalJars": total_jars,
        "totalBytes": total_bytes,
        "stats": {
            "singleJarNokia3110": single_nokia,
            "twoVolumeNokia3110": split_2,
            "threeVolumeNokia3110": split_3,
        },
        "languages": results,
    }
    catalog_path = dist_dir / "catalog.json"
    catalog_path.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    dt = time.time() - t0
    print(f"\nDone in {dt:.1f}s! Languages: {len(results)}, JARs: {total_jars}, Total: {total_bytes / (1024 * 1024):.1f} MB")
    print(f"Nokia 3110 (<= 1 MB): {single_nokia} single-JAR, {split_2} OT+NT (2 JARs), {split_3} OT1+OT2+NT (3 JARs)")
    print(f"Catalog saved to {catalog_path}")


if __name__ == "__main__":
    main()
