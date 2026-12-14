#!/usr/bin/env python3
"""Publish built Gould review guides into the study-hub site (/workspace/patho_site).

python3 publish_site.py        # copy every built Gould_ChNN_Review_Guide.pdf in COURSE order, regenerate
                               # review-guides/index.html (built = live link, others = "Coming soon"),
                               # and (idempotently) add the nav link, home card, CSS and nav-highlight JS.
Commit/push is done separately (git in /workspace/patho_site).
"""
import html, json, re, shutil, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = Path("/workspace/patho_site")
DEST = SITE / "files" / "review-guides"
# HSC203 Pathophysiology Course Calendar (Day Calendar), pages 1–2
# (Fort Lauderdale, Jacksonville, and Tampa). No calendar dates are listed.
WEEKS = [
    (1, [1, 26, 2], "Chapters 1, 26, and 2"),
    (2, [5, 7, 6, 8], "Chapters 5, 7, 6, and 8. Thursday: holiday."),
    (3, [14], "Monday: Exam 1, then Chapter 14."),
    (4, [15, 9, 4], "Chapters 15, 9, and 4"),
    (5, [25, 13], "Chapters 25 and 13"),
    (6, [], "Midterm Examination (Thursday). Friday: holiday. No new chapters."),
    (7, [12], "Chapter 12"),
    (8, [10, 11, 16], "Chapters 10, 11, and 16"),
    (9, [17], "Monday: Exam 2, then Chapter 17."),
    (10, [19, 18], "Chapters 19 and 18"),
    (11, [21, 20], "Chapters 21 and 20"),
    (12, [], "Final Examination (Friday). No new chapters."),
]
toc = json.loads((ROOT / "toc_8th.json").read_text())
tb = json.loads((ROOT / "testbank" / "testbank.json").read_text())

def pages(p):
    out = subprocess.run(["pdfinfo", str(p)], capture_output=True, text=True).stdout
    m = re.search(r"^Pages:\s+(\d+)", out, re.M)
    return int(m.group(1)) if m else 0


ZIP_NAME = "Patho_Study_Hub_Offline_Windows.zip"

def write_downloads(head_tpl, foot, guide_cards):
    head = head_tpl.replace("<title>Review Guides · Pathophysiology Study Hub</title>",
                            "<title>Downloads · Pathophysiology Study Hub</title>")
    zinfo = SITE / "data" / "offline_zip.json"
    zj = json.loads(zinfo.read_text()) if zinfo.exists() else {}
    if "href" in zj: zj = {"windows": zj}
    zip_html = ""
    for key, label, how in (("windows", "Windows", "unzip (Extract All), then double-click start.bat — it can check for updates. Or run update.bat anytime"),
                            ("mac", "macOS", "unzip, open the folder, then double-click index.html (or START HERE.html). Optional: the .command launcher can check for updates, or run update.command")):
        z = zj.get(key)
        if z:
            zip_html += (f'<li><a class="resource" href="{html.escape(z["href"])}" download><span class="chip guide">ZIP</span>'
                         f'<span>Whole site for offline use ({label})<small class="guide-meta">{html.escape(z["size"])} · {how}</small></span></a></li>')
        else:
            zip_html += (f'<li><span class="resource soon" aria-disabled="true"><span class="chip guide">ZIP</span>'
                         f'<span>Whole site for offline use ({label})<small class="guide-meta">Coming soon</small></span></span></li>')
    main_html = f'''<main id="main" class="wrap">
    <div class="page-head">
      <h1>Downloads</h1>
      <p>Save the chapter review guides to your device, or grab the whole study hub to use offline. New guides appear here as they are finished. The offline zip can update itself when you have internet (it downloads the latest files from the study hub). If you are offline, it just opens the copy you already have.</p>
    </div>
    <div class="week-list">
<article class="week-card" data-search="offline zip windows mac macos download whole site">
  <div class="week-top">
    <div class="week-badge"><small>Offline</small><strong>ZIP</strong></div>
    <div><h2>Offline copy of the site</h2><p>Every page and file, with links that work without internet. When you are online, start.bat / the Mac launcher can check for updates, or you can run update.bat / update.command.</p></div>
  </div>
  <ul class="resource-list">{zip_html}</ul>
</article>
{"".join(guide_cards)}
    </div>
  '''
    (SITE / "downloads").mkdir(exist_ok=True)
    (SITE / "downloads" / "index.html").write_text(head + main_html + foot, encoding="utf-8")

def wire_downloads():
    for p in SITE.rglob("*.html"):
        if ".git" in p.parts: continue
        t = p.read_text(encoding="utf-8")
        if 'data-nav="downloads"' in t or 'data-nav="guides"' not in t: continue
        t2 = re.sub(r'(<a href="([^"]*?)review-guides/index\.html" data-nav="guides">Review Guides</a>)',
                    lambda m: m.group(1) + f'\n        <a href="{m.group(2)}downloads/index.html" data-nav="downloads">Downloads</a>', t, count=1)
        if t2 != t: p.write_text(t2, encoding="utf-8")
    idx = SITE / "index.html"; t = idx.read_text(encoding="utf-8")
    if 'id="downloads-card"' not in t:
        card = '''
<article class="week-card" id="downloads-card" data-search="downloads download pdf offline zip windows">
  <div class="week-top">
    <div class="week-badge"><small>Save</small><strong>⬇</strong></div>
    <div>
      <h2>Downloads</h2>
      <p>Download the chapter review guides, or the whole site as an offline zip for Windows.</p>
    </div>
  </div>
  <ul class="resource-list"><li><a class="resource" href="downloads/index.html"><span class="chip guide">Get</span><span>Open downloads</span></a></li></ul>
</article>
'''
        j = t.index('id="review-guides-card"'); j = t.index("</article>", j) + len("</article>")
        t = t[:j] + "\n" + card + t[j:]
        idx.write_text(t, encoding="utf-8")
    js = SITE / "js" / "common.js"; j = js.read_text(encoding="utf-8")
    if "downloads:" not in j:
        j = j.replace('path.indexOf("/review-guides") === -1,', 'path.indexOf("/review-guides") === -1 && path.indexOf("/downloads") === -1,', 1)
        j = j.replace('guides: path.indexOf("/review-guides") !== -1', 'guides: path.indexOf("/review-guides") !== -1,\n      downloads: path.indexOf("/downloads") !== -1', 1)
        js.write_text(j, encoding="utf-8")

def main():
    DEST.mkdir(parents=True, exist_ok=True)
    live = 0
    cards = []
    dl_cards = []
    for wk, chs, blurb in WEEKS:
        items, dl_items = [], []
        extra = " midterm" if wk == 6 else (" finals" if wk == 12 else (" exam" if wk in (3, 9) else ""))
        for n in chs:
            title = html.escape(f"Chapter {n}: {toc[str(n)]['title']}")
            src = ROOT / f"Gould_Ch{n:02d}_Review_Guide.pdf"
            txt = ROOT / f"Gould_Ch{n:02d}_Review_Guide_text.pdf"
            nq = len(tb[str(n)]["questions"])
            _xf = ROOT / "extras" / f"ch{n:02d}.json"
            if _xf.exists(): nq += len(json.loads(_xf.read_text()))
            if src.exists():
                shutil.copy2(src, DEST / src.name); live += 1
                shutil.copy2(txt, DEST / txt.name)
                items.append(f'<li class="guide-versions"><div class="guide-head"><span class="chip guide">Ch {n}</span><span>{title}'
                             f'<small class="guide-meta">{nq} practice questions + answer key</small></span></div>'
                             f'<div class="guide-links"><a class="guide-ver img" href="../files/review-guides/{src.name}" target="_blank" rel="noopener">With images<small>{pages(src)} pages</small></a>'
                             f'<a class="guide-ver txt" href="../files/review-guides/{txt.name}" target="_blank" rel="noopener">Text-only<small>{pages(txt)} pages · printer-friendly</small></a></div></li>')
                kb = src.stat().st_size // 1024
                tkb = txt.stat().st_size // 1024
                dl_items.append(f'<li class="guide-versions"><div class="guide-head"><span class="chip guide">Ch {n}</span><span>{title}'
                               f'<small class="guide-meta">PDF · two versions</small></span></div>'
                               f'<div class="guide-links"><a class="guide-ver img" href="../files/review-guides/{src.name}" download>With images<small>{pages(src)} pages · {kb:,} KB</small></a>'
                               f'<a class="guide-ver txt" href="../files/review-guides/{txt.name}" download>Text-only<small>{pages(txt)} pages · {tkb:,} KB</small></a></div></li>')
            else:
                items.append(f'<li><span class="resource soon" aria-disabled="true"><span class="chip guide">Ch {n}</span>'
                             f'<span>{title}<small class="guide-meta">Coming soon</small></span></span></li>')
        kw = " ".join(f"chapter {n} {toc[str(n)]['title'].lower()}" for n in chs)
        ul = f'<ul class="resource-list">{"".join(items)}</ul>' if items else ""
        dul = f'<ul class="resource-list">{"".join(dl_items)}</ul>' if dl_items else ""
        note = ""
        if not chs:
            note = f'<p class="week-note">{html.escape(blurb)}</p>'
        card = (f'<article class="week-card{extra}" data-search="week {wk} {html.escape(kw)}">'
                f'<div class="week-top"><div class="week-badge"><small>Week</small><strong>{wk}</strong></div>'
                f'<div><h2>Week {wk}</h2><p>{html.escape(blurb)}</p></div></div>{ul}{note}</article>')
        cards.append(card)
        dl_cards.append(card if not dl_items else card.replace(ul, dul, 1) if ul else card)
    tpl = (SITE / "videos" / "index.html").read_text(encoding="utf-8")
    head = tpl[:tpl.index('<main id="main"')]
    foot = tpl[tpl.index("</main>"):]
    head = head.replace("<title>Videos &amp; links · Pathophysiology Study Hub</title>",
                        "<title>Review Guides · Pathophysiology Study Hub</title>")
    main_html = f'''<main id="main" class="wrap">
    <div class="page-head">
      <h1>Chapter review guides</h1>
      <p>Grouped by week from the HSC203 Pathophysiology course calendar.</p>
    </div>
    <div class="week-list">
{chr(10).join(cards)}
    </div>
  '''
    (SITE / "review-guides").mkdir(exist_ok=True)
    write_downloads(head, foot, dl_cards)
    (SITE / "review-guides" / "index.html").write_text(head + main_html + foot, encoding="utf-8")
    # one-time site wiring (idempotent)
    for p in SITE.rglob("*.html"):
        if ".git" in p.parts: continue
        t = p.read_text(encoding="utf-8")
        if 'data-nav="guides"' in t or 'data-nav="docs"' not in t: continue
        t2 = re.sub(r'(<a href="([^"]*?)docs/index\.html" data-nav="docs">Study Docs</a>)',
                    lambda m: m.group(1) + f'\n        <a href="{m.group(2)}review-guides/index.html" data-nav="guides">Review Guides</a>', t, count=1)
        if t2 != t: p.write_text(t2, encoding="utf-8")
    idx = SITE / "index.html"; t = idx.read_text(encoding="utf-8")
    if 'id="review-guides-card"' not in t:
        card = '''
<article class="week-card" id="review-guides-card" data-search="review guides chapter review guide pdf answer key test bank">
  <div class="week-top">
    <div class="week-badge"><small>Guides</small><strong>PDF</strong></div>
    <div>
      <h2>Chapter review guides</h2>
      <p>A review PDF for every course chapter, grouped by week, with practice questions and an answer key.</p>
    </div>
  </div>
  <ul class="resource-list"><li><a class="resource" href="review-guides/index.html"><span class="chip guide">Guides</span><span>Open the review guides</span></a></li></ul>
</article>
'''
        marker = '<div class="week-list">'
        i = t.index(marker) + len(marker)
        # insert after the first ("Start here") card
        j = t.index("</article>", i) + len("</article>")
        t = t[:j] + "\n" + card + t[j:]
        idx.write_text(t, encoding="utf-8")
    css = SITE / "css" / "styles.css"; c = css.read_text(encoding="utf-8")
    if "/* review guides */" not in c:
        c += '''
/* review guides */
.chip.guide { background: var(--navy); }
.resource .guide-meta { display: block; font-size: 0.82em; color: var(--muted); font-weight: 400; }
.resource.soon { opacity: 0.6; cursor: default; background: #fff; border-style: dashed; }
.resource.soon:hover { border-color: var(--line); background: #fff; color: inherit; }
'''
        css.write_text(c, encoding="utf-8")
    js = SITE / "js" / "common.js"; j = js.read_text(encoding="utf-8")
    if "guides:" not in j:
        j = j.replace('path.indexOf("/videos") === -1,', 'path.indexOf("/videos") === -1 && path.indexOf("/review-guides") === -1,', 1)
        j = j.replace('videos: path.indexOf("/videos") !== -1', 'videos: path.indexOf("/videos") !== -1,\n      guides: path.indexOf("/review-guides") !== -1', 1)
        js.write_text(j, encoding="utf-8")
    wire_downloads()
    print(f"published {live}/22 guides -> {SITE/'review-guides/index.html'}")

if __name__ == "__main__":
    main()
