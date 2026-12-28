#!/usr/bin/env python3
"""
Генерирует на основе dist/catalog.json:
  1. README.md для репозитория https://github.com/mkoldaev/BibleJ2me
  2. dist/index.html — современный веб-каталог скачивания J2ME (110 языков) для theholybible.site/j2me/
  3. dist/simple.html — сверхлёгкий HTML 1.0 каталог без JS/CSS для браузеров старых кнопочных телефонов (Nokia 3110 / Opera Mini)
"""
from __future__ import annotations

import html
import json
from pathlib import Path

SITE_J2ME_BASE = "https://theholybible.site/j2me"


def fmt_kb(size: int) -> str:
    kb = size / 1024
    if kb >= 1024:
        return f"{kb / 1024:.2f} MB"
    return f"{round(kb)} KB"


def kind_label_ru(kind: str) -> str:
    return {
        "full": "Полная (66)",
        "ot": "ВЗ (39)",
        "ot1": "ВЗ ч.1 (19)",
        "ot2": "ВЗ ч.2 (20)",
        "nt": "НЗ (27)",
    }.get(kind, kind)


def build_readme(catalog: dict, out_path: Path) -> None:
    st = catalog["stats"]
    total_mb = catalog["totalBytes"] / (1024 * 1024)
    lines = [
        "# BibleJ2me — Библия для кнопочных Java-телефонов (J2ME / MIDP 2.0 / CLDC 1.1) на 110 языках",
        "",
        "Открытый генератор и готовая коллекция офлайн-приложений Библии (`.jar` + `.jad`) для классических кнопочных телефонов с поддержкой Java ME — **Nokia 3110 classic (Series 40)**, Nokia 6300 / C2 / 206, Sony Ericsson, Samsung, Siemens, Motorola, а также современных эмуляторов (**J2ME Loader** на Android, MicroEmulator, FreeJ2ME).",
        "",
        f"- **Веб-каталог для скачивания**: [{SITE_J2ME_BASE}/]({SITE_J2ME_BASE}/)",
        f"- **Лёгкая страница для браузера кнопочного телефона (без JS/CSS)**: [{SITE_J2ME_BASE}/simple.html]({SITE_J2ME_BASE}/simple.html)",
        "- **Исходные тексты**: [mkoldaev/BibleXML](https://github.com/mkoldaev/BibleXML) (110 языков, 66 канонических книг)",
        "- **Вдохновение**: [mkoldaev/PhpJ2MeGenerate](https://github.com/mkoldaev/PhpJ2MeGenerate)",
        "",
        "## Ключевые особенности и совместимость с Nokia 3110 classic",
        "",
        "- **Профиль и байткод**: `MIDP-2.0` / `CLDC-1.1`, Java class version **45.3**, преверифицировано `ProGuard -microedition -target 1.1`, без `StringBuilder` и API старше CLDC 1.1.",
        "- **Миниатюрный движок**: единственный класс `BibleMidlet.class` весит всего **12.7 КБ** (внутри JAR ~6 КБ).",
        "- **Сверхмалый расход RAM (~150 КБ при лимите 2 МБ heap у Nokia 3110)**: тексты хранятся в компактных бинарных блоках с индивидуальной 1-байтной палитрой алфавита для каждого языка; при чтении в память загружается только одна открытая глава, разбитая на безопасные `StringItem`-чанки по ~900 символов (даже Псалом 118 на 176 стихов открывается мгновенно и без обрезки).",
        f"- **Гарантированное соблюдение лимита ≤ 1 МБ Nokia 3110 classic (Series 40 3rd Ed)**: из **110 языков** ({catalog['totalJars']} сборок `.jar`/`.jad`, суммарно {total_mb:.1f} МБ):",
        f"  - **{st['singleJarNokia3110']} языка** умещаются в один `.jar` ≤ 1 МБ целиком (все 66 книг);",
        f"  - **{st['twoVolumeNokia3110']} языков** дополнительно собраны в 2 тома ≤ 1 МБ: **Ветхий Завет** (`-ot.jar`) + **Новый Завет** (`-nt.jar`, ≤ 380 КБ);",
        f"  - **{st['threeVolumeNokia3110']} самых объёмных языков** дополнительно собраны в 3 тома ≤ 730 КБ: **ВЗ ч.1** (`-ot1.jar`, Бытие–Псалтирь) + **ВЗ ч.2** (`-ot2.jar`, Притчи–Малахия) + **НЗ** (`-nt.jar`).",
        "  - Разные тома имеют разные `MIDlet-Name` (`Bible RU OT`, `Bible RU NT`), поэтому устанавливаются на один телефон рядом и не перезаписывают друг друга.",
        "- **Возможности интерфейса (нативный `LCDUI`)**:",
        "  - Выбор Завета → Книги → Главы (автоматическая локализация всех 110 языков, включая «Псалом» для Псалтири).",
        "  - Быстрый переход «След. глава» / «Пред. глава» (в том числе между книгами).",
        "  - Автосохранение последнего места чтения («Продолжить») и до 32 закладок в `RecordStore` (RMS).",
        "  - Переключение размера шрифта (`Малый` / `Средний` / `Крупный`).",
        "",
        "## Как установить на Nokia 3110 classic и другие кнопочные телефоны",
        "",
        "1. Для **Nokia 3110 classic** (лимит JAR = 1 МБ) скачайте версию с пометкой `≤ 1 MB` (например, для русского: `ru-ot.jar` + `ru-ot.jad` и `ru-nt.jar` + `ru-nt.jad`). Для телефонов с лимитом ≥ 1.5–2 МБ и **J2ME Loader** подходит один файл `<lang>-bible.jar`.",
        "2. Скопируйте `.jar` (и при необходимости `.jad` в ту же папку) на карту памяти microSD / в память телефона через USB или Bluetooth и откройте файл в меню «Галерея» / «Приложения».",
        f"3. Либо откройте с самого телефона облегчённую страницу [{SITE_J2ME_BASE}/simple.html]({SITE_J2ME_BASE}/simple.html) и нажмите на `.jad` (сервер отдаёт корректные MIME-типы `text/vnd.sun.j2me.app-descriptor` и `application/java-archive`).",
        "",
        "## Сборка из исходников",
        "",
        "Требования: **Python 3.10+** и **OpenJDK 17** (инструменты `cldcapi11.jar`, `midpapi20.jar`, `proguard.jar`, `microemulator.jar` скачиваются автоматически).",
        "",
        "```bash",
        "# 1. Собрать все 110 языков (использует ../BibleXML если клонирован рядом, иначе скачает XML с GitHub)",
        "python3 scripts/build_all.py",
        "",
        "# Или собрать выборочные языки",
        "python3 scripts/build_all.py --langs ru,en,uk,zh,ara",
        "",
        "# 2. Проверить целостность всех JAR/JAD, манифестов, байткода и лимитов Nokia 3110",
        "python3 scripts/verify_jars.py",
        "",
        "# 3. Запустить автоматический тест в эмуляторе MicroEmulator",
        "python3 scripts/test_emulator.py",
        "```",
        "",
        "## Все 110 языков — прямые ссылки на `.jar` и `.jad`",
        "",
        "| # | Код | Язык | Перевод | Полная Библия (66 книг) | Для Nokia 3110 (≤ 1 МБ) |",
        "|---:|---|---|---|---|---|",
    ]

    for idx, lang in enumerate(catalog["languages"], start=1):
        code = lang["code"]
        name = f"**{lang['nativeName']}** ({lang['englishName']})"
        trans = lang["translationName"].replace("|", "/")
        vols = {v["kind"]: v for v in lang["volumes"]}
        full = vols["full"]
        base = f"{SITE_J2ME_BASE}/{code}"
        full_cell = f"[JAR]({base}/{full['jar']}) · [JAD]({base}/{full['jad']}) ({fmt_kb(full['size'])})"
        if lang["singleJarNokia3110"]:
            nokia_cell = f"✓ Полная ({fmt_kb(full['size'])})"
        else:
            parts = []
            for k in ("ot", "ot1", "ot2", "nt"):
                if k in vols:
                    v = vols[k]
                    parts.append(f"{kind_label_ru(k)}: [JAR]({base}/{v['jar']})/[JAD]({base}/{v['jad']}) ({fmt_kb(v['size'])})")
            nokia_cell = "<br>".join(parts)
        lines.append(f"| {idx} | `{code}` | {name} | {trans} | {full_cell} | {nokia_cell} |")

    lines.append("")
    out_path.write_text("\n".join(lines), encoding="utf-8")


def build_simple_html(catalog: dict, out_path: Path) -> None:
    """Чистый HTML 1.0 без JS и CSS для старых кнопочных телефонов (Nokia 3110 / Opera Mini)."""
    rows = []
    for lang in catalog["languages"]:
        code = html.escape(lang["code"])
        title = html.escape(f"{lang['englishName']} / {lang['nativeName']}")
        links = []
        for v in lang["volumes"]:
            tag = v["kind"].upper()
            kb = fmt_kb(v["size"])
            nokia = " [<=1MB]" if v["nokia3110"] else ""
            jar_u = f"{code}/{html.escape(v['jar'])}?v={html.escape(catalog['version'])}"
            jad_u = f"{code}/{html.escape(v['jad'])}?v={html.escape(catalog['version'])}"
            links.append(f'{tag} ({kb}{nokia}): <a href="{jad_u}">JAD</a> | <a href="{jar_u}">JAR</a>')
        rows.append(f'<p id="{code}"><b>{code.upper()}</b> — {title}<br>' + "<br>".join(links) + "</p>")

    doc = f"""<!DOCTYPE HTML PUBLIC "-//W3C//DTD HTML 4.01 Transitional//EN">
<html>
<head>
<meta http-equiv="Content-Type" content="text/html; charset=utf-8">
<title>Bible J2ME (110 Languages) — Simple</title>
</head>
<body>
<h1>The Holy Bible — Java / J2ME (110 Languages)</h1>
<p>MIDP 2.0 / CLDC 1.1 (Nokia 3110 classic / S40, Sony Ericsson, Samsung).<br>
For Nokia 3110 (max 1 MB JAR), download files marked <b>[&lt;=1MB]</b> (OT + NT or single FULL).<br>
<a href="index.html">Modern version</a> | <a href="/">Online Bible</a></p>
<hr>
{"".join(rows)}
</body>
</html>
"""
    out_path.write_text(doc, encoding="utf-8")


def build_modern_index_html(catalog: dict, out_path: Path) -> None:
    st = catalog["stats"]
    doc = f"""<!DOCTYPE html>
<html lang="en" data-theme="paper">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Bible for Java / J2ME Feature Phones (110 Languages) — theholybible.site</title>
  <meta name="description" content="Download free offline Holy Bible Java ME (J2ME MIDP 2.0 / CLDC 1.1) JAR and JAD apps in 110 languages for Nokia 3110 classic, S40, Sony Ericsson, and J2ME Loader.">
  <link rel="icon" type="image/svg+xml" href="/favicon.svg">
  <style>
    :root {{
      --bg: #FAF8F4;
      --surface: #FFFFFF;
      --surface-2: #F3EFE7;
      --text: #1F1D1A;
      --muted: #6B655B;
      --border: #E5DFD3;
      --accent: #8C4A2F;
      --accent-soft: #F5EAE4;
      --ok: #2B6B46;
      --ok-bg: #EAF5EE;
      --radius: 12px;
    }}
    @media (prefers-color-scheme: dark) {{
      :root {{
        --bg: #161513;
        --surface: #1F1E1B;
        --surface-2: #282622;
        --text: #ECE7DF;
        --muted: #A49C8F;
        --border: #33302A;
        --accent: #D78B67;
        --accent-soft: #31231C;
        --ok: #79C99B;
        --ok-bg: #1B3024;
      }}
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.55;
    }}
    a {{ color: var(--accent); text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    .wrap {{ max-width: 1080px; margin: 0 auto; padding: 20px 16px 64px; }}
    .topbar {{
      display: flex; align-items: center; justify-content: space-between;
      gap: 12px; flex-wrap: wrap; padding-bottom: 16px; border-bottom: 1px solid var(--border);
    }}
    .brand {{ font-weight: 700; font-size: 1.05rem; color: var(--text); }}
    .nav-links {{ display: flex; gap: 14px; font-size: 0.92rem; flex-wrap: wrap; }}
    .hero {{
      margin: 24px 0 20px;
      padding: 24px;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
    }}
    .hero h1 {{ margin: 0 0 8px; font-size: 1.65rem; line-height: 1.25; }}
    .hero p {{ margin: 0 0 12px; color: var(--muted); }}
    .badges {{ display: flex; gap: 8px; flex-wrap: wrap; margin-top: 12px; }}
    .badge {{
      display: inline-flex; align-items: center; gap: 6px;
      padding: 4px 10px; border-radius: 999px; font-size: 0.82rem; font-weight: 600;
      background: var(--surface-2); color: var(--text); border: 1px solid var(--border);
    }}
    .badge.ok {{ background: var(--ok-bg); color: var(--ok); border-color: transparent; }}
    .controls {{
      display: flex; gap: 10px; flex-wrap: wrap; margin: 18px 0; align-items: center;
    }}
    .search {{
      flex: 1; min-width: 240px; padding: 11px 14px;
      border-radius: 10px; border: 1px solid var(--border);
      background: var(--surface); color: var(--text); font-size: 0.98rem;
    }}
    .count {{ font-size: 0.9rem; color: var(--muted); }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(310px, 1fr));
      gap: 14px;
    }}
    .card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 16px;
      display: flex; flex-direction: column; gap: 10px;
      scroll-margin-top: 20px;
    }}
    .card.highlight {{
      border-color: var(--accent);
      box-shadow: 0 0 0 2px var(--accent-soft);
    }}
    .card-head {{ display: flex; justify-content: space-between; align-items: baseline; gap: 8px; }}
    .lang-title {{ font-size: 1.08rem; font-weight: 700; margin: 0; }}
    .lang-code {{
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 0.78rem; padding: 2px 7px; border-radius: 6px;
      background: var(--surface-2); color: var(--muted); text-transform: uppercase;
    }}
    .lang-sub {{ font-size: 0.86rem; color: var(--muted); margin: -4px 0 2px; }}
    .vol-list {{ display: flex; flex-direction: column; gap: 7px; }}
    .vol-row {{
      display: flex; justify-content: space-between; align-items: center; gap: 8px;
      padding: 8px 10px; border-radius: 8px; background: var(--surface-2);
      font-size: 0.85rem;
    }}
    .vol-meta {{ display: flex; flex-direction: column; gap: 2px; }}
    .vol-name {{ font-weight: 600; }}
    .vol-size {{ font-size: 0.78rem; color: var(--muted); }}
    .vol-size .nokia {{ color: var(--ok); font-weight: 600; }}
    .dl-btns {{ display: flex; gap: 6px; flex-shrink: 0; }}
    .btn {{
      display: inline-block; padding: 5px 10px; border-radius: 7px;
      font-size: 0.8rem; font-weight: 600;
      border: 1px solid var(--border); background: var(--surface); color: var(--text);
    }}
    .btn:hover {{ background: var(--accent); color: #fff; border-color: var(--accent); text-decoration: none; }}
    .btn.primary {{ background: var(--accent); color: #fff; border-color: var(--accent); }}
    .btn.primary:hover {{ opacity: 0.9; }}
    .card-foot {{
      display: flex; justify-content: space-between; align-items: center;
      font-size: 0.8rem; color: var(--muted); padding-top: 4px; border-top: 1px solid var(--border);
    }}
    .guide {{
      margin-top: 28px; padding: 18px 20px;
      background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius);
      font-size: 0.92rem;
    }}
    .guide h2 {{ margin: 0 0 8px; font-size: 1.1rem; }}
    .guide ul {{ margin: 6px 0 0 18px; padding: 0; }}
    .guide li {{ margin-bottom: 6px; }}
  </style>
</head>
<body>
  <div class="wrap">
    <header class="topbar">
      <a class="brand" href="/">theholybible.site &middot; Java / J2ME</a>
      <nav class="nav-links">
        <a href="/">Online Reader</a>
        <a href="simple.html">Simple HTML (Old Phone Browser)</a>
        <a href="https://github.com/mkoldaev/BibleJ2me" target="_blank" rel="noopener">GitHub: BibleJ2me</a>
        <a href="https://github.com/mkoldaev/BibleXML" target="_blank" rel="noopener">BibleXML</a>
      </nav>
    </header>

    <section class="hero">
      <h1>The Holy Bible for Java / J2ME Feature Phones (110 Languages)</h1>
      <p>
        Lightweight offline <b>MIDP 2.0 / CLDC 1.1</b> applications (<code>.jar</code> + <code>.jad</code>) built for classic push-button phones such as
        <b>Nokia 3110 classic (Series 40)</b>, Nokia 6300 / C2 / 206, Sony Ericsson, Samsung, Motorola, and <b>J2ME Loader</b>.
        Each language includes a single full-Bible JAR plus Nokia 3110-safe volumes strictly under <b>1 MB</b>.
      </p>
      <div class="badges">
        <span class="badge ok">110 Languages &middot; {catalog['totalJars']} JAR/JAD</span>
        <span class="badge">MIDP 2.0 / CLDC 1.1 (Java 45.3)</span>
        <span class="badge">Engine: 12.7 KB &middot; ~150 KB RAM</span>
        <span class="badge">Nokia 3110 &le;1 MB: {st['singleJarNokia3110']} full / {st['twoVolumeNokia3110']} OT+NT / {st['threeVolumeNokia3110']} OT1+OT2+NT</span>
      </div>
    </section>

    <div class="controls">
      <input id="searchInput" class="search" type="search" placeholder="Search 110 languages (Russian, Русский, English, العربية, 中文, ru, en...)" autocomplete="off">
      <span id="countLabel" class="count">Loading 110 languages...</span>
    </div>

    <div id="grid" class="grid"></div>

    <section class="guide">
      <h2>How to install on Nokia 3110 classic &amp; other J2ME phones</h2>
      <ul>
        <li><b>Nokia 3110 classic (1 MB JAR limit):</b> download volumes marked <b>Nokia 3110 &le; 1 MB</b> (for most languages: <i>Old Testament</i> + <i>New Testament</i>; they use distinct <code>MIDlet-Name</code> values and install side-by-side).</li>
        <li><b>Modern feature phones (&ge; 1.5 MB limit) &amp; Android J2ME Loader:</b> download the single <b>Full Bible (66 books)</b> <code>.jar</code> file.</li>
        <li><b>Via USB / Bluetooth / microSD:</b> copy <code>.jar</code> (and matching <code>.jad</code> into the same folder) to the phone and open it.</li>
        <li><b>Directly from an old phone browser / Opera Mini:</b> open <a href="simple.html">theholybible.site/j2me/simple.html</a> and tap <code>JAD</code>.</li>
      </ul>
    </section>
  </div>

  <script>
    const KIND_LABELS = {{
      full: "Full Bible (66 books)",
      ot: "Old Testament (39 books)",
      ot1: "Old Testament Pt. 1 (Gen–Ps)",
      ot2: "Old Testament Pt. 2 (Prov–Mal)",
      nt: "New Testament (27 books)"
    }};

    function fmtSize(bytes) {{
      const kb = bytes / 1024;
      return kb >= 1024 ? (kb / 1024).toFixed(2) + " MB" : Math.round(kb) + " KB";
    }}

    function esc(s) {{
      return String(s).replace(/[&<>"']/g, c => ({{ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }}[c]));
    }}

    let allLangs = [];
    let catVersion = "{catalog['version']}";
    const grid = document.getElementById("grid");
    const searchInput = document.getElementById("searchInput");
    const countLabel = document.getElementById("countLabel");

    function render(list, highlightCode) {{
      countLabel.textContent = list.length + " / " + allLangs.length + " languages";
      grid.innerHTML = list.map(l => {{
        const volsHtml = l.volumes.map(v => {{
          const nokiaTag = v.nokia3110 ? ' &middot; <span class="nokia">Nokia 3110 &le; 1 MB</span>' : ' &middot; &gt; 1 MB';
          const isPrimary = (l.singleJarNokia3110 && v.kind === "full") || (!l.singleJarNokia3110 && v.kind !== "full");
          return `
            <div class="vol-row">
              <div class="vol-meta">
                <span class="vol-name">${{esc(KIND_LABELS[v.kind] || v.kind)}}</span>
                <span class="vol-size">${{fmtSize(v.size)}}${{nokiaTag}}</span>
              </div>
              <div class="dl-btns">
                <a class="btn ${{isPrimary ? 'primary' : ''}}" href="${{esc(l.code)}}/${{esc(v.jar)}}?v=${{esc(catVersion)}}" download="${{esc(v.jar)}}">JAR</a>
                <a class="btn" href="${{esc(l.code)}}/${{esc(v.jad)}}?v=${{esc(catVersion)}}" download="${{esc(v.jad)}}">JAD</a>
              </div>
            </div>`;
        }}).join("");

        const hl = (highlightCode && l.code === highlightCode) ? " highlight" : "";
        return `
          <article class="card${{hl}}" id="lang-${{esc(l.code)}}">
            <div class="card-head">
              <h2 class="lang-title">${{esc(l.nativeName)}}</h2>
              <span class="lang-code">${{esc(l.code)}}</span>
            </div>
            <div class="lang-sub">${{esc(l.englishName)}}${{l.russianName ? " · " + esc(l.russianName) : ""}} — ${{esc(l.translationName)}}</div>
            <div class="vol-list">${{volsHtml}}</div>
            <div class="card-foot">
              <span>${{l.singleJarNokia3110 ? "Single JAR fits Nokia 3110" : "Split volumes fit Nokia 3110"}}</span>
              <a href="/${{esc(l.code)}}/1/1">Read online &rarr;</a>
            </div>
          </article>`;
      }}).join("");

      if (highlightCode) {{
        const target = document.getElementById("lang-" + highlightCode);
        if (target) target.scrollIntoView({{ behavior: "smooth", block: "center" }});
      }}
    }}

    function filterList() {{
      const q = searchInput.value.trim().toLowerCase();
      if (!q) {{
        render(allLangs, "");
        return;
      }}
      const filtered = allLangs.filter(l =>
        l.code.toLowerCase().includes(q) ||
        l.nativeName.toLowerCase().includes(q) ||
        l.englishName.toLowerCase().includes(q) ||
        (l.russianName || "").toLowerCase().includes(q) ||
        (l.translationName || "").toLowerCase().includes(q)
      );
      render(filtered, "");
    }}

    searchInput.addEventListener("input", filterList);

    fetch("catalog.json?v={catalog['version']}")
      .then(r => r.json())
      .then(cat => {{
        catVersion = cat.version || catVersion;
        allLangs = cat.languages || [];
        const params = new URLSearchParams(location.search);
        const hashCode = (location.hash || "").replace(/^#(lang-)?/, "").trim().toLowerCase();
        const initLang = (params.get("lang") || hashCode || "").toLowerCase();
        render(allLangs, initLang);
      }})
      .catch(() => {{
        countLabel.textContent = "Failed to load catalog.json. Use simple.html.";
      }});
  </script>
</body>
</html>
"""
    out_path.write_text(doc, encoding="utf-8")


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    dist_dir = repo_root / "dist"
    catalog = json.loads((dist_dir / "catalog.json").read_text(encoding="utf-8"))

    build_readme(catalog, repo_root / "README.md")
    build_simple_html(catalog, dist_dir / "simple.html")
    build_modern_index_html(catalog, dist_dir / "index.html")
    print(f"Generated README.md, dist/index.html, and dist/simple.html for {catalog['languagesCount']} languages!")


if __name__ == "__main__":
    main()
