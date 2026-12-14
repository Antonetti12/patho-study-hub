#!/usr/bin/env python3
"""Build the Concept Maps tab for the Patho Study Hub.

Inputs : /workspace/gould_guides/chNN.md (disorder cards: S&S, Dx, Tx, Complications)
         ./src/chNN.txt   authored data, one '@N Name' entry per disorder card (definition, causes, chain, nursing)
         ./src/chNNx.txt  extra maps for guide-prose disorders with no card ('@x Name | Tag' with all fields)
         ./src/ch01.txt   (chapter 1 has no cards, all entries are '@x')
Outputs: <site>/concept-maps/*.html, <site>/css/concept-maps.css, <site>/js/concept-maps.js,
         nav link on every page, js/common.js nav key, per-chapter links on the home page.
Idempotent: re-run after editing src/*.txt.
"""
import re, json, html, sys, shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
GUIDES = Path("/workspace/gould_guides")
SITE = Path("/workspace/patho_site")
sys.path.insert(0, str(SITE / "tools" / "images"))
import figure as FIG
IMGDATA = FIG.load()
OUT = SITE / "concept-maps"
TOC = json.loads((GUIDES / "toc_8th.json").read_text())
WEEKS = [
    (1, [1, 26, 2], "Chapters 1, 26, and 2"),
    (2, [5, 7, 6, 8], "Chapters 5, 7, 6, and 8"),
    (3, [14], "Chapter 14 (Exam 1 on Monday)"),
    (4, [15, 9, 4], "Chapters 15, 9, and 4"),
    (5, [25, 13], "Chapters 25 and 13"),
    (6, [], "Midterm Examination (Thursday). No new chapters."),
    (7, [12], "Chapter 12"),
    (8, [10, 11, 16], "Chapters 10, 11, and 16"),
    (9, [17], "Chapter 17 (Exam 2 on Monday)"),
    (10, [19, 18], "Chapters 19 and 18"),
    (11, [21, 20], "Chapters 21 and 20"),
    (12, [], "Final Examination (Friday). No new chapters."),
]
BRANCHES = [  # key, label, side
    ("def", "Definition", "L"), ("cause", "Causes / Risk factors", "L"),
    ("patho", "Pathophysiology", "L"), ("signs", "Signs & symptoms", "L"),
    ("dx", "Diagnostics", "R"), ("tx", "Treatment", "R"),
    ("comp", "Complications", "R"), ("nurse", "Nursing considerations", "R"),
]
NOTE = ("Study aid built from the review guides and disorder tables. Signs, diagnostics, treatment and complications come from the course guide card; "
        "definitions, causes, cause-to-effect chains and nursing priorities were written to complete the map from standard textbook facts. "
        "Check your lecture slides for anything your professor emphasizes.")
THIN_NOTE = ("Thinner map: this topic has no disorder card in the guide, so it is built from the guide's chapter text plus standard textbook facts.")

# ---------- text helpers ----------
def plain(s): return s.replace("**", "").replace("*", "")
def md_html(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*]+?)\*(?!\*)", r"<em>\1</em>", s)
    return s
def slugify(s):
    s = re.sub(r"[^a-z0-9]+", "-", plain(s).lower()).strip("-")
    return s[:48].rstrip("-")

ABBR = ["e.g.", "i.e.", "vs.", "approx.", "Dr.", "No.", "etc.", "St.", "spp.", "Jr.", "ssp."]
def protect(s):
    for a in ABBR: s = s.replace(a, a.replace(".", "\x00"))
    s = re.sub(r"(\d)\.(\d)", "\\1\x00\\2", s)
    return s
def unprotect(s): return s.replace("\x00", ".")

def top_split(s, seps):
    """split at top level on any char in seps (outside () [] and ** bold **)."""
    out, cur, depth, bold, i = [], [], 0, False, 0
    while i < len(s):
        ch = s[i]
        if s.startswith("**", i):
            bold = not bold; cur.append("**"); i += 2; continue
        if ch in "([": depth += 1
        elif ch in ")]": depth = max(0, depth - 1)
        if depth == 0 and not bold and ch in seps:
            out.append("".join(cur)); cur = []
        else: cur.append(ch)
        i += 1
    out.append("".join(cur)); return out

def sentences(s):
    s = protect(s.strip())
    parts, cur, depth, bold, i = [], [], 0, False, 0
    while i < len(s):
        ch = s[i]
        if s.startswith("**", i):
            bold = not bold; cur.append("**"); i += 2; continue
        if ch in "([": depth += 1
        elif ch in ")]": depth = max(0, depth - 1)
        cur.append(ch)
        if ch in ".!?" and depth == 0 and not bold and i + 1 < len(s) and s[i+1] == " " and re.match(r"\s+[A-Z*(\"]", s[i+1:i+4]):
            parts.append("".join(cur)); cur = []
        i += 1
    if cur: parts.append("".join(cur))
    return [unprotect(p.strip()) for p in parts if p.strip()]

def clean(b):
    b = b.strip().rstrip(".").strip()
    b = re.sub(r"^(and|plus)\s+", "", b)
    return b[:1].upper() + b[1:] if b else b

def bullets(text, target=92, cap=7):
    if not text: return []
    atoms = []
    for sent in sentences(text):
        for a in top_split(sent, ";"):
            a = a.strip()
            if a: atoms.append(a)
    out = []
    for a in atoms:
        if len(plain(a)) > target + 12:
            segs = [x.strip() for x in top_split(a, ",") if x.strip()]
            cur = ""
            for sg in segs:
                if cur and len(plain(cur)) + len(plain(sg)) + 2 > target:
                    out.append(cur); cur = sg
                else: cur = (cur + ", " + sg) if cur else sg
            if cur: out.append(cur)
        else: out.append(a)
    # merge tiny fragments
    merged = []
    for b in out:
        if merged and (len(plain(merged[-1])) < 24 or len(plain(b)) < 18) and len(plain(merged[-1])) + len(plain(b)) < target + 20:
            merged[-1] = merged[-1].rstrip(".") + "; " + b
        else: merged.append(b)
    while len(merged) > cap:
        j = min(range(len(merged) - 1), key=lambda k: len(plain(merged[k])) + len(plain(merged[k+1])))
        merged[j:j+2] = [merged[j].rstrip(".") + "; " + merged[j+1]]
    return [clean(b) for b in merged if clean(b)]

# ---------- parsing ----------
def parse_cards(n):
    md = (GUIDES / f"ch{n:02d}.md").read_text()
    blocks = re.findall(r"\n\| ([^|\n]+) \| ([^|\n]+) \|\n\|[-: ]+\|[-: ]+\|\n((?:\| [^\n]*\n)+)", md)
    cards = []
    for name, tag, rows in blocks:
        if name.strip() == "Term": continue
        if not re.match(r"\|\s*(\*\*)?Pathophysiology", rows.lstrip()): continue
        d = {}
        for m in re.finditer(r"\| (?:\*\*)?([A-Za-z ]+?)(?:\*\*)? \| (.*?) \|\n", rows):
            d[m.group(1).strip().lower()] = m.group(2).strip()
        cards.append(dict(name=name.strip().replace("**", ""), tag=tag.strip().replace("**", ""),
                          signs=d.get("manifestations", ""), dx=d.get("diagnostics", ""), tx=d.get("treatment", ""),
                          comp=d.get("complications", ""), card_patho=d.get("pathophysiology", "")))
    return cards

def parse_src(path):
    entries, cur = [], None
    for line in path.read_text().splitlines():
        if not line.strip(): continue
        if line.startswith("@"):
            m = re.match(r"@(\w+)\s+(.*)", line)
            cur = dict(id=m.group(1), head=m.group(2).strip()); entries.append(cur)
        else:
            k, v = line.split(":", 1); cur[k.strip()] = v.strip()
    return entries

def load_chapter(n):
    cards = parse_cards(n)
    maps = []
    f = HERE / "src" / f"ch{n:02d}.txt"
    ents = parse_src(f) if f.exists() else []
    if cards:
        ids = [e["id"] for e in ents if e["id"] != "x"]
        assert sorted(map(int, ids)) == list(range(1, len(cards) + 1)), f"ch{n}: src entries {len(ids)} != cards {len(cards)}"
        by = {int(e["id"]): e for e in ents if e["id"] != "x"}
        for i, c in enumerate(cards, 1):
            e = by[i]
            if plain(e["head"]).strip().lower() != plain(c["name"]).strip().lower():
                print(f"  note ch{n} #{i}: src name {e['head']!r} vs card {c['name']!r}")
            for k in ("d", "c", "p", "n"): assert e.get(k), f"ch{n} #{i} missing {k}"
            maps.append(dict(ch=n, name=c["name"], tag=c["tag"], thin=False, src="card",
                             d=e["d"], c=e["c"], p=e["p"], n=e["n"],
                             s=c["signs"], dx=c["dx"], tx=c["tx"], co=c["comp"]))
    xs = [e for e in ents if e["id"] == "x"]
    fx = HERE / "src" / f"ch{n:02d}x.txt"
    if fx.exists(): xs += parse_src(fx)
    for e in xs:
        name, _, tag = e["head"].partition("|")
        for k in ("d", "c", "p", "s", "dx", "tx", "co", "n"): assert e.get(k), f"ch{n} extra {name} missing {k}"
        maps.append(dict(ch=n, name=name.strip(), tag=tag.strip(), thin=True, src="text",
                         **{k: e[k] for k in ("d", "c", "p", "s", "dx", "tx", "co", "n")}))
    slugs = set()
    for m in maps:
        base = f"ch{n:02d}-{slugify(m['name'])}"; s, i = base, 2
        while s in slugs: s = f"{base}-{i}"; i += 1
        slugs.add(s); m["slug"] = s
    return maps

# ---------- rendering ----------
def head(title, rel, extra_css="", body_attr=""):
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="noindex, nofollow, noarchive">
  <title>{html.escape(title)} · Pathophysiology Study Hub</title>
  <meta name="description" content="Self-hosted Pathophysiology study hub: lecture decks, practice quizzes, videos, and exam review.">
  <link rel="icon" href="{rel}favicon.svg" type="image/svg+xml">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Source+Sans+3:wght@400;500;600;700&family=Source+Serif+4:opsz,wght@8..60,500;8..60,600&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="{rel}css/styles.css">
  <link rel="stylesheet" href="{rel}css/concept-maps.css">
</head>

<body{body_attr}>
  <a class="skip-link" href="#main">Skip to content</a>
  <header class="site-header">
    <div class="header-inner">
      <a class="brand" href="{rel}index.html">
        <span class="brand-mark">PH</span>
        <span class="brand-text">
          <strong data-site-title>Pathophysiology Study Hub</strong>
          <span class="byline" data-owner hidden></span>
        </span>
      </a>
      <button class="nav-toggle" type="button" aria-expanded="false" aria-controls="site-nav">Menu</button>
      <nav class="nav" id="site-nav">
        <a href="{rel}index.html" data-nav="home">Home</a>
        <a href="{rel}powerpoints/index.html" data-nav="powerpoints">PowerPoints</a>
        <a href="{rel}practice/index.html" data-nav="practice">Practice Tests</a>
        <a href="{rel}docs/index.html" data-nav="docs">Study Docs</a>
        <a href="{rel}review-guides/index.html" data-nav="guides">Review Guides</a>
        <a href="{rel}downloads/index.html" data-nav="downloads">Downloads</a>
        <a href="{rel}concept-maps/index.html" data-nav="maps">Concept Maps</a>
        <a href="{rel}videos/index.html" data-nav="videos">Videos &amp; Links</a>
      </nav>
    </div>
  </header>
'''
FOOT = '''
  <footer class="site-footer">
    <div class="footer-inner">
      <div><strong data-site-title>Pathophysiology Study Hub</strong> · self-hosted study materials · <span data-year></span></div>
      <div><span data-owner hidden></span></div>
    </div>
  </footer>
  <script src="../js/config.js"></script>
  <script src="../js/common.js"></script>
%s</body></html>
'''
def li(items, cls=""):
    return "<ul>" + "".join(f"<li>{md_html(b)}</li>" for b in items) + "</ul>"

def render_map(m, prev, nxt):
    n = m["ch"]; ctitle = TOC[str(n)]["title"]
    sections = {
        "def": f'<p>{md_html(m["d"])}</p>',
        "cause": li([clean(x) for x in top_split(m["c"], ";") if x.strip()]),
        "patho": '<ol class="chain">' + "".join(f"<li>{md_html(clean(x))}</li>" for x in top_split(m["p"], ">") if x.strip()) + "</ol>",
        "signs": li(bullets(m["s"])),
        "dx": li(bullets(m["dx"])),
        "tx": li(bullets(m["tx"])),
        "comp": li(bullets(m["co"])),
        "nurse": li([clean(x) for x in top_split(m["n"], ";") if x.strip()]),
    }
    def est(k):
        h = sections[k]
        items = re.findall(r"<li>(.*?)</li>", h, re.S) or [h]
        extra = 1.0 if k == "patho" else 0
        return 2.2 + sum(-(-len(re.sub(r"<[^>]+>", "", i)) // 46) + extra for i in items)
    m["est"] = max(sum(est(k) for k, _, sd in BRANCHES if sd == side) for side in "LR")
    dens = 1 if m["est"] < 22 else 2 if m["est"] < 27 else 3 if m["est"] < 31 else 4
    def branch(k, label, side):
        return f'<section class="cm-branch b-{k}"><h2>{label}</h2>{sections[k]}</section>'
    left = "".join(branch(k, l, s) for k, l, s in BRANCHES if s == "L")
    right = "".join(branch(k, l, s) for k, l, s in BRANCHES if s == "R")
    tag = f'<span class="cm-tag">{md_html(m["tag"])}</span>' if m["tag"] else ""
    deck = f'../powerpoints/view.html?deck=chapter-{n:02d}'
    guide = f'../files/review-guides/Gould_Ch{n:02d}_Review_Guide.pdf'
    guide_text = f'../files/review-guides/Gould_Ch{n:02d}_Review_Guide_text.pdf'
    note = THIN_NOTE if m["thin"] else NOTE
    pn = ""
    if prev: pn += f'<a class="cm-prev" href="{prev["slug"]}.html">← {md_html(prev["name"])}</a>'
    if nxt: pn += f'<a class="cm-next" href="{nxt["slug"]}.html">{md_html(nxt["name"])} →</a>'
    body = f'''
  <main id="main" class="wrap cm-wrap">
    <nav class="cm-crumbs" aria-label="Breadcrumb"><a href="index.html">Concept Maps</a> <span>›</span> <a href="index.html#ch{n}">Chapter {n}: {html.escape(ctitle)}</a></nav>
    <article class="cmap dens-{dens}{' is-thin' if m['thin'] else ''}" id="map">
      <div class="cm-print-head">Chapter {n}: {html.escape(ctitle)} · Concept map</div>
      <div class="cm-grid">
        <div class="cm-col cm-left">{left}</div>
        <div class="cm-centre"><div class="cm-node"><span class="cm-ch">Chapter {n}</span><h1>{md_html(m["name"])}</h1>{tag}</div></div>
        <div class="cm-col cm-right">{right}</div>
      </div>
      <p class="cm-note{' thin' if m['thin'] else ''}">{note}</p>
    </article>
    {FIG.figure_html(IMGDATA["images"].get(IMGDATA["maps"].get(m["slug"])), "../", "cm-fig", alt="Illustration related to " + plain(m["name"]), toggle_label="Show clinical image")}
    <div class="cm-actions">
      <button type="button" class="cm-print" onclick="window.print()">Print this map</button>
      <a class="cm-link" href="{deck}">Chapter {n} deck</a>
      <span class="cm-guide-label">Chapter {n} review guide:</span>
      <a class="cm-link" href="{guide}" target="_blank" rel="noopener">With images</a>
      <a class="cm-link" href="{guide_text}" target="_blank" rel="noopener">Text-only</a>
      <a class="cm-link" href="index.html#ch{n}">All Chapter {n} maps</a>
    </div>
    <div class="cm-pn">{pn}</div>
  </main>
'''
    return head(f"{plain(m['name'])} · Concept Map", "../", body_attr=' data-page="map"') + body + FOOT % ""

def render_index(chapters):
    rel = "../"
    total = sum(len(v) for v in chapters.values())
    wk_html = []
    for wk, chs, blurb in WEEKS:
        cls = " exam" if wk in (3, 9) else (" midterm" if wk == 6 else (" finals" if wk == 12 else ""))
        badge = f'<div class="week-badge"><small>Week</small><strong>{wk}</strong></div>'
        if not chs:
            wk_html.append(f'<article class="week-card{cls}" data-wk="1" data-wk-name="week {wk}"><div class="week-top">{badge}<div><h2>Week {wk}</h2><p>{html.escape(blurb)}</p></div></div></article>')
            continue
        blocks = []
        for n in chs:
            ms = chapters[n]
            lis = "".join(
                f'<li data-q="{html.escape(plain(m["name"]+" "+m["tag"]).lower())}"><a href="{m["slug"]}.html">{md_html(m["name"])}</a></li>' for m in ms)
            blocks.append(f'<section class="cm-chapter" id="ch{n}" data-q="chapter {n} {html.escape(TOC[str(n)]["title"].lower())}">'
                          f'<h3><span class="chip map">Ch {n}</span>{html.escape(TOC[str(n)]["title"])} <small>{len(ms)} map{"s" if len(ms)!=1 else ""}</small></h3>'
                          f'<ul class="cm-links">{lis}</ul></section>')
        wk_html.append(f'<article class="week-card{cls}" data-wk="1" data-wk-name="week {wk}"><div class="week-top">{badge}<div><h2>Week {wk}</h2><p>{html.escape(blurb)}</p></div></div>{"".join(blocks)}</article>')
    body = f'''
  <main id="main" class="wrap">
    <div class="page-head">
      <h1>Concept maps</h1>
      <p>{total} disease concept maps, grouped by week and chapter. Each map puts the disease in the center with definition, causes, pathophysiology, signs and symptoms, diagnostics, treatment, complications and nursing considerations around it. Open one to read or print it.</p>
    </div>
    <p class="cm-aid">{NOTE}</p>
    <div class="cm-filter">
      <input id="cm-search" type="search" placeholder="Filter diseases, chapters… (e.g. asthma, ch 14, stroke)" aria-label="Filter concept maps">
      <span class="cm-count" aria-live="polite"></span>
    </div>
    <p class="empty-search" id="cm-empty">No concept maps match that filter. Try part of a disease name or a chapter number.</p>
    <div class="week-list cm-index">
{"".join(wk_html)}
    </div>
  </main>
'''
    return head("Concept Maps", rel) + body + FOOT % '  <script src="../js/concept-maps.js"></script>\n'

CSS = r'''/* Concept Maps tab */
.cm-aid { margin: 0 0 18px; padding: 10px 14px; background: var(--gold-soft); color: #5c4314; border-radius: 10px; font-size: 14px; max-width: 860px; }
.cm-filter { display: flex; align-items: center; gap: 10px; max-width: 560px; margin: 0 0 20px; background: #fff; border: 1px solid var(--line); border-radius: 999px; padding: 8px 10px 8px 18px; box-shadow: var(--shadow); }
.cm-filter input { flex: 1; border: 0; outline: none; font: inherit; font-size: 15px; color: var(--ink); background: transparent; min-width: 0; }
.cm-count { font-size: 12px; color: var(--muted); white-space: nowrap; padding-right: 6px; }
.cm-index .week-card [hidden], .cm-index .is-hidden { display: none !important; }
.cm-chapter { padding: 6px 20px 16px; border-top: 1px solid var(--line); margin-top: 10px; }
.cm-chapter h3 { display: flex; align-items: center; flex-wrap: wrap; gap: 8px 10px; font-size: 1.02rem; margin: 10px 0 8px; color: var(--navy); }
.cm-chapter h3 small { color: var(--muted); font-weight: 600; font-size: 12px; }
.cm-links { list-style: none; margin: 0; padding: 0; columns: 3 250px; column-gap: 18px; }
.cm-links li { break-inside: avoid; margin: 0 0 4px; }
.cm-links a { display: block; padding: 7px 10px; border-radius: 10px; background: var(--teal-wash); color: var(--ink); text-decoration: none; font-size: 14px; font-weight: 600; line-height: 1.3; border: 1px solid transparent; }
.cm-links a:hover { border-color: var(--teal); background: var(--teal-soft); color: var(--navy); }
.week-card .cm-chapter:first-of-type { margin-top: 14px; }

/* ---- single map ---- */
.cm-wrap { max-width: 1240px; }
.cm-crumbs { font-size: 13px; color: var(--muted); margin: 0 0 14px; }
.cm-crumbs a { color: var(--teal-deep); text-decoration: none; font-weight: 600; }
.cm-crumbs a:hover { text-decoration: underline; }
.cmap { --node-w: 210px; --gap: 54px; background: #fff; border: 1px solid var(--line); border-radius: var(--radius); box-shadow: var(--shadow); padding: 22px; font-size: 15px; }
.cm-print-head { display: none; }
.cm-grid { display: grid; grid-template-columns: minmax(0, 1fr) var(--node-w) minmax(0, 1fr); column-gap: var(--gap); align-items: stretch; }
.cm-col { display: flex; flex-direction: column; gap: 14px; }
.cm-centre { position: relative; display: flex; align-items: center; justify-content: center; }
.cm-centre::before { content: ""; position: absolute; top: 24px; bottom: 24px; left: 50%; width: 4px; margin-left: -2px; background: var(--teal-2); border-radius: 2px; opacity: .55; }
.cm-node { position: relative; z-index: 2; background: linear-gradient(180deg, var(--navy) 0%, var(--navy-3) 100%); color: #fff; border-radius: 24px; padding: 20px 16px; text-align: center; box-shadow: var(--shadow-lg); width: 100%; border: 3px solid var(--teal-2); }
.cm-ch { display: block; text-transform: uppercase; letter-spacing: .12em; font-size: 10.5px; font-weight: 700; color: var(--teal-2); margin-bottom: 6px; }
.cm-node h1 { font-family: var(--serif, "Source Serif 4", serif); font-size: 1.28em; line-height: 1.2; margin: 0; font-weight: 600; overflow-wrap: anywhere; }
.cm-tag { display: block; margin-top: 8px; font-style: italic; font-size: .82em; color: #bfe9ee; }
.cm-branch { --c: var(--teal); position: relative; background: #fff; border: 1px solid var(--line); border-left: 6px solid var(--c); border-radius: 12px; padding: 10px 14px 12px; }
.cm-branch h2 { margin: 0 0 6px; font-size: .78em; text-transform: uppercase; letter-spacing: .09em; color: var(--c); font-weight: 700; }
.cm-branch p { margin: 0; line-height: 1.4; }
.cm-branch ul { margin: 0; padding-left: 1.1em; }
.cm-branch li { margin: 0 0 3px; line-height: 1.38; overflow-wrap: anywhere; }
.cm-branch li:last-child { margin-bottom: 0; }
.b-def { --c: var(--navy-3); } .b-cause { --c: var(--gold); } .b-patho { --c: var(--teal); } .b-signs { --c: var(--rose); }
.b-dx { --c: #3a5ea8; } .b-tx { --c: var(--green); } .b-comp { --c: #b4532a; } .b-nurse { --c: var(--teal-deep); }
.chain { list-style: none; margin: 0; padding: 0; counter-reset: st; }
.chain li { position: relative; margin: 0 0 18px; padding: 6px 10px; background: var(--teal-wash); border: 1px solid #cfe6ea; border-radius: 8px; line-height: 1.35; }
.chain li:last-child { margin-bottom: 0; background: var(--rose-soft); border-color: #ecc9cf; }
.chain li:not(:last-child)::after { content: "↓"; position: absolute; left: 50%; bottom: -17px; transform: translateX(-50%); color: var(--teal); font-weight: 700; line-height: 16px; font-size: 15px; }
/* desktop connectors to the centre spine */
.cm-left .cm-branch::after, .cm-right .cm-branch::after { content: ""; position: absolute; top: 22px; height: 4px; background: var(--teal-2); opacity: .55; width: calc(var(--gap) + var(--node-w) / 2); }
.cm-left .cm-branch::after { left: 100%; margin-left: 0; border-radius: 2px; }
.cm-right .cm-branch::after { right: 100%; }
.cm-right .cm-branch { border-left-width: 1px; border-right: 6px solid var(--c); }
.cm-right .cm-branch h2 { text-align: right; }
.cm-fig { margin: 18px auto 0; max-width: 640px; text-align: center; }
.cm-fig img { max-width: 100%; height: auto; max-height: 460px; width: auto; border: 1px solid var(--line); border-radius: 10px; background: #fff; }
.cm-fig figcaption, .fig-all { font-size: 12.5px; line-height: 1.45; color: #4a5a63; margin-top: 6px; }
.cm-fig figcaption { text-align: left; } .fig-mod { color: #6b7a82; }
.cm-fig-toggle { margin: 18px auto 0; max-width: 640px; border: 1px dashed var(--line); border-radius: 10px; padding: 8px 12px; }
.cm-fig-toggle > summary { cursor: pointer; font-weight: 600; color: var(--teal-deep, #1b6e7a); }
.cm-fig-toggle .cm-fig { margin-top: 10px; }
.cm-note { margin: 16px 0 0; padding: 9px 12px; font-size: 12.5px; color: #5c4314; background: var(--gold-soft); border-radius: 8px; line-height: 1.4; }
.cm-note.thin { background: var(--rose-soft); color: var(--rose); }
.cm-actions { display: flex; flex-wrap: wrap; gap: 10px; margin: 18px 0 8px; }
.cm-print, .cm-link { font: inherit; font-size: 14px; font-weight: 600; padding: 9px 16px; border-radius: 999px; text-decoration: none; cursor: pointer; border: 1px solid var(--line); background: #fff; color: var(--navy); }
.cm-print { background: var(--teal); border-color: var(--teal); color: #fff; }
.cm-print:hover { background: var(--teal-deep); } .cm-link:hover { border-color: var(--teal); background: var(--teal-soft); }
.cm-pn { display: flex; justify-content: space-between; gap: 12px; flex-wrap: wrap; margin-top: 8px; }
.cm-pn a { color: var(--teal-deep); font-weight: 600; text-decoration: none; font-size: 14px; max-width: 48%; }
.cm-pn a:hover { text-decoration: underline; }
.cm-next { margin-left: auto; text-align: right; }
@media (max-width: 900px) {
  .cmap { padding: 14px; --gap: 0px; }
  .cm-grid { display: flex; flex-direction: column; gap: 14px; padding-left: 18px; position: relative; }
  .cm-grid::before { content: ""; position: absolute; left: 5px; top: 20px; bottom: 20px; width: 4px; background: var(--teal-2); opacity: .55; border-radius: 2px; }
  .cm-col { display: contents; }
  .cm-centre { order: -1; margin-left: -18px; }
  .cm-centre::before { display: none; }
  .cm-node { padding: 14px 12px; }
  .cm-left .cm-branch::after, .cm-right .cm-branch::after { left: -18px; right: auto; top: 20px; width: 18px; }
  .cm-right .cm-branch { border-right: 1px solid var(--line); border-left: 6px solid var(--c); }
  .cm-right .cm-branch h2 { text-align: left; }
  .cm-pn a { max-width: 100%; }
}
@media (max-width: 520px) { .wrap.cm-wrap { padding: 20px 12px 48px; } .cm-links { columns: 1; } .cm-chapter { padding: 6px 12px 14px; } }

/* ---- print: one map per page, landscape ---- */
@media print {
  @page { size: letter landscape; margin: 8mm; }
  html, body { background: #fff !important; }
  .site-header, .site-footer, .skip-link, .cm-actions, .cm-pn, .cm-crumbs, .nav-toggle, .cm-fig, .cm-fig-toggle { display: none !important; }
  .wrap.cm-wrap { padding: 0; max-width: none; }
  .cmap { border: 0; box-shadow: none; padding: 0; font-size: 13pt; --node-w: 50mm; --gap: 8mm; break-inside: avoid; page-break-inside: avoid; }
  .cmap.dens-2 { font-size: 12pt; } .cmap.dens-3 { font-size: 11pt; } .cmap.dens-4 { font-size: 10.5pt; }
  .cm-node h1 { font-size: 1.1em; overflow-wrap: break-word; } .cm-node { padding: 12px 8px; }
  .cm-print-head { display: block; font-size: 8pt; color: #5c6d76; margin-bottom: 4px; text-align: right; }
  .cm-grid { display: grid !important; grid-template-columns: minmax(0, 1fr) var(--node-w) minmax(0, 1fr); column-gap: var(--gap); padding-left: 0; }
  .cm-grid::before { display: none; }
  .cm-col { display: flex !important; flex-direction: column; gap: 6px; }
  .cm-centre { order: 0; margin-left: 0; }
  .cm-centre::before { display: block; }
  .cm-left .cm-branch::after, .cm-right .cm-branch::after { top: 14px; width: calc(var(--gap) + var(--node-w) / 2); }
  .cm-left .cm-branch::after { left: 100%; } .cm-right .cm-branch::after { right: 100%; left: auto; }
  .cm-right .cm-branch { border-left-width: 1px; border-right: 5px solid var(--c); } .cm-right .cm-branch h2 { text-align: right; }
  .cm-branch { padding: 5px 8px 6px; break-inside: avoid; border-radius: 8px; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  .cm-branch li { margin-bottom: 1px; }
  .chain li { margin-bottom: 11px; padding: 3px 6px; } .chain li:not(:last-child)::after { bottom: -11px; line-height: 10px; font-size: 10px; }
  .cm-node, .chain li, .cm-note, .cm-centre::before, .cm-branch::after { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  .cm-note { font-size: 7.5pt; margin-top: 6px; padding: 4px 8px; }
}
'''
JS = r'''(function () {
  var input = document.getElementById("cm-search");
  if (!input) return;
  var weeks = Array.prototype.slice.call(document.querySelectorAll(".week-card[data-wk]"));
  var count = document.querySelector(".cm-count");
  var empty = document.getElementById("cm-empty");
  function apply() {
    var q = input.value.trim().toLowerCase().replace(/\s+/g, " ");
    var chNum = (q.match(/^ch(?:apter|\.)?\s*(\d+)$/) || [])[1];
    var wkHit = /^week \d+$/.test(q);
    var shown = 0;
    weeks.forEach(function (wk) {
      var chapters = Array.prototype.slice.call(wk.querySelectorAll(".cm-chapter"));
      var wkMatch = wkHit && (wk.getAttribute("data-wk-name") || "") === q;
      if (!chapters.length) { wk.classList.toggle("is-hidden", !!q && !wkMatch); return; }
      var any = false;
      chapters.forEach(function (ch) {
        var chHit = wkMatch || (chNum ? ch.id === "ch" + chNum : false);
        var links = Array.prototype.slice.call(ch.querySelectorAll("li"));
        var vis = 0;
        links.forEach(function (li) {
          var ok = !q || chHit || (!chNum && !wkHit && ((li.getAttribute("data-q") || "").indexOf(q) !== -1 || (ch.getAttribute("data-q") || "").indexOf(q) !== -1));
          li.classList.toggle("is-hidden", !ok);
          if (ok) vis += 1;
        });
        ch.classList.toggle("is-hidden", vis === 0);
        if (vis) { any = true; shown += vis; }
      });
      wk.classList.toggle("is-hidden", !any);
    });
    if (count) count.textContent = q ? shown + " shown" : "";
    if (empty) empty.classList.toggle("show", !!q && shown === 0);
  }
  input.addEventListener("input", apply);
  apply();
})();
'''

# ---------- site patching ----------
def patch_nav():
    n_patched = 0
    for p in SITE.rglob("*.html"):
        if ".git" in p.parts or "concept-maps" in p.parts: continue
        t = p.read_text(encoding="utf-8")
        if 'data-nav="maps"' in t or 'data-nav="videos"' not in t: continue
        t2 = re.sub(r'(\n[ \t]*)(<a href="([^"]*?)videos/index\.html" data-nav="videos">)',
                    lambda m: f'{m.group(1)}<a href="{m.group(3)}concept-maps/index.html" data-nav="maps">Concept Maps</a>{m.group(1)}{m.group(2)}', t, count=1)
        if t2 != t: p.write_text(t2, encoding="utf-8"); n_patched += 1
    return n_patched

def patch_common_js():
    f = SITE / "js" / "common.js"; t = f.read_text()
    if "maps:" in t: return False
    t = t.replace('path.indexOf("/downloads") === -1,', 'path.indexOf("/downloads") === -1 && path.indexOf("/concept-maps") === -1,', 1)
    t = t.replace('downloads: path.indexOf("/downloads") !== -1\n', 'downloads: path.indexOf("/downloads") !== -1,\n      maps: path.indexOf("/concept-maps") !== -1\n', 1)
    f.write_text(t); return True

def patch_home(chapters):
    f = SITE / "index.html"; t = f.read_text(encoding="utf-8"); n_added = 0
    for n, ms in chapters.items():
        if f'href="concept-maps/index.html#ch{n}"' in t: continue
        item = (f'<li><a class="resource" href="concept-maps/index.html#ch{n}"><span class="chip map">Ch {n}</span>'
                f'<span>Chapter {n} concept maps<small class="guide-meta">{len(ms)} disease map{"s" if len(ms)!=1 else ""}</small></span></a></li>')
        pat = re.compile(rf'(<li><a class="resource" href="powerpoints/view\.html\?deck=chapter-{n:02d}(?:-expanded)?">.*?</li>)(?!<li><a class="resource" href="powerpoints/view\.html\?deck=chapter-{n:02d}-expanded)')
        ms_ = list(pat.finditer(t))
        if not ms_: print(f"  WARN: no deck li for ch{n} on home page"); continue
        m = ms_[-1]
        t = t[:m.end()] + item + t[m.end():]; n_added += 1
    if 'id="concept-maps-card"' not in t:
        card = f'''
<article class="week-card" id="concept-maps-card" data-search="concept maps disease map nursing pathophysiology chapter">
  <div class="week-top">
    <div class="week-badge"><small>Maps</small><strong>{sum(len(v) for v in chapters.values())}</strong></div>
    <div>
      <h2>Concept Maps</h2>
      <p>A one-page concept map for each disease, grouped by week and chapter. Study aid, printable.</p>
    </div>
  </div>
  <ul class="resource-list"><li><a class="resource" href="concept-maps/index.html"><span class="chip map">Maps</span><span>Open all concept maps</span></a></li></ul>
</article>
'''
        anchor = '<article class="week-card" id="downloads-card"'
        i = t.find(anchor)
        if i != -1:
            j = t.find("</article>", i) + len("</article>")
            t = t[:j] + "\n" + card + t[j:]
        else:
            print("  WARN: downloads card anchor missing; concept maps card not added")
    f.write_text(t, encoding="utf-8"); return n_added

def main():
    chapters = {}
    for wk, chs, _ in WEEKS:
        for n in chs: chapters[n] = load_chapter(n)
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.html"): old.unlink()
    for n, ms in chapters.items():
        for i, m in enumerate(ms):
            (OUT / f"{m['slug']}.html").write_text(render_map(m, ms[i-1] if i else None, ms[i+1] if i + 1 < len(ms) else None), encoding="utf-8")
    (OUT / "index.html").write_text(render_index(chapters), encoding="utf-8")
    (SITE / "css" / "concept-maps.css").write_text(CSS, encoding="utf-8")
    (SITE / "js" / "concept-maps.js").write_text(JS, encoding="utf-8")
    nav = patch_nav(); cj = patch_common_js(); hl = patch_home(chapters)
    manifest = {str(n): [dict(slug=m["slug"], name=plain(m["name"]), tag=m["tag"], thin=m["thin"], est=m.get("est")) for m in ms] for n, ms in chapters.items()}
    (HERE / "manifest.json").write_text(json.dumps(manifest, indent=1))
    print(f"maps: {sum(len(v) for v in chapters.values())}; nav patched on {nav} pages; common.js patched: {cj}; home links added: {hl}")
    for n, ms in chapters.items(): print(f"  ch{n}: {len(ms)}" + (f" ({sum(m['thin'] for m in ms)} thin)" if any(m['thin'] for m in ms) else ""))

if __name__ == "__main__":
    main()
