#!/usr/bin/env python3
"""Idempotent site wiring for credited images (re-run after changing data/image_credits.json):
  1. css/styles.css: figure/caption styles (marked block)
  2. js/common.js: 'Image credits' link in every page footer (marked block)
  3. practice/*.html: embed rationaleImage in each practice test's quiz JSON for the chosen questions
  4. images/thumbs + credits/index.html: the Image Credits page listing every image with full attribution
"""
import json, re, html, glob
from pathlib import Path
from PIL import Image
import figure as FIG
SITE = FIG.SITE
D = FIG.load(); IM = D["images"]

# ---- 1. CSS
CSS_MARK = "/* ==== credited images ==== */"
CSS = CSS_MARK + '''
.q-fig, .cm-fig, .gfig { margin: 10px 0 0; }
.q-fig { max-width: 440px; }
.q-fig img { display: block; max-width: 100%; height: auto; max-height: 300px; width: auto; border: 1px solid var(--line, #d7dfe3); border-radius: 8px; background: #fff; }
.q-fig figcaption { font-size: 12px; line-height: 1.4; color: #4a5a63; margin-top: 4px; }
.q-fig figcaption a, .cm-fig figcaption a { color: var(--teal-deep, #1b6e7a); }
.site-footer .footer-credits { font-size: 13px; }
.site-footer .footer-credits a { color: inherit; text-decoration: underline; }
/* ==== end credited images ==== */
'''
p = SITE / "css/styles.css"; t = p.read_text()
t = re.sub(re.escape(CSS_MARK) + r".*?/\* ==== end credited images ==== \*/\n", "", t, flags=re.S)
p.write_text(t.rstrip("\n") + "\n\n" + CSS)

# ---- 2. footer link via common.js
JS_MARK = "/* image-credits footer link */"
JS = JS_MARK + '''
(function () {
  var cs = document.currentScript, root = "";
  if (cs && cs.src) root = cs.src.replace(/js\\/common\\.js.*$/, "");
  var inner = document.querySelector(".site-footer .footer-inner");
  if (!inner || inner.querySelector(".footer-credits")) return;
  var d = document.createElement("div");
  d.className = "footer-credits";
  d.innerHTML = '<a href="' + root + 'credits/index.html">Image credits</a>';
  inner.appendChild(d);
})();
'''
p = SITE / "js/common.js"; t = p.read_text()
t = t.split(JS_MARK)[0].rstrip("\n") + "\n\n" + JS
p.write_text(t)

# ---- 3. practice tests
Q = D.get("questions", {}).get("practice", {})
for f in glob.glob(str(SITE / "practice/*.html")):
    t = Path(f).read_text(encoding="utf-8")
    m = re.search(r'(<script type="application/json" id="quiz-data">)(.*?)(</script>)', t, re.S)
    if not m: continue
    o = json.loads(m.group(2)); mine = Q.get(o["id"], {})
    for i, q in enumerate(o["questions"]):
        q.pop("rationaleImage", None)
        iid = mine.get(str(i))
        if iid and not IM[iid].get("sensitive"): q["rationaleImage"] = FIG.compact(IM[iid])
    new = json.dumps(o, ensure_ascii=False)
    assert "</script" not in new
    Path(f).write_text(t[:m.start(2)] + new + t[m.end(2):], encoding="utf-8")

# ---- 4. credits page
(SITE / "images/thumbs").mkdir(exist_ok=True)
for iid, c in IM.items():
    tp = SITE / "images/thumbs" / f"{iid}.jpg"
    if not tp.exists():
        im = Image.open(SITE / c["file"]).convert("RGB"); im.thumbnail((200, 200)); im.save(tp, "JPEG", quality=70, optimize=True)
use = {i: {"maps": [], "guides": [], "q": 0} for i in IM}
def map_name(slug):
    f = SITE / "concept-maps" / f"{slug}.html"
    m = re.search(r"<h1>(.*?)</h1>", f.read_text(encoding="utf-8")) if f.exists() else None
    return html.unescape(re.sub(r"<[^>]+>", "", m.group(1))) if m else slug
for slug, iid in D["maps"].items(): use[iid]["maps"].append((slug, map_name(slug)))
for ch, l in D.get("guides", {}).items():
    for g in l:
        if ch not in use[g["id"]]["guides"]: use[g["id"]]["guides"].append(ch)
for iid in D.get("questions", {}).get("pool", {}).values(): use[iid]["q"] += 1
for z in Q.values():
    for iid in z.values(): use[iid]["q"] += 1
def sort_key(i): return IM[i]["title"].lower()
rows = []
for iid in sorted(IM, key=sort_key):
    c = IM[iid]; u = use[iid]
    uses = []
    if u["maps"]:
        names = ", ".join(f'<a href="../concept-maps/{s}.html">{html.escape(n)}</a>' for s, n in sorted(u["maps"], key=lambda x: x[1].lower()))
        uses.append(f"<span>Concept map{'s' if len(u['maps']) > 1 else ''}: {names}</span>")
    if u["guides"]:
        uses.append("<span>Review guide" + ("s" if len(u["guides"]) > 1 else "") + ": " + ", ".join(f'<a href="../files/review-guides/Gould_Ch{int(ch):02d}_Review_Guide.pdf">Ch {ch}</a>' for ch in sorted(u["guides"], key=int)) + "</span>")
    if u["q"]: uses.append(f"<span>Quiz &amp; practice-test rationales ({u['q']})</span>")
    sens = '<span class="cr-note">Clinical photo, shown behind a “Show clinical image” toggle.</span>' if c.get("sensitive") else ""
    rows.append(f'''<li class="cr-item" id="{iid}" data-search="{html.escape((c["title"] + " " + c["author"] + " " + c["license"] + " " + " ".join(n for _, n in u["maps"])).lower())}">
<img src="../images/thumbs/{iid}.jpg" alt="" width="{min(200, c["w"])}" loading="lazy">
<div><strong><a href="{html.escape(c["source_url"])}" target="_blank" rel="noopener">{html.escape(c["title"])}</a></strong>
<dl><dt>Author</dt><dd>{html.escape(c["author"])}</dd>
<dt>License</dt><dd><a href="{html.escape(c["license_url"])}" target="_blank" rel="noopener">{html.escape(c["license"])}</a></dd>
<dt>Source</dt><dd><a href="{html.escape(c["source_url"])}" target="_blank" rel="noopener">Wikimedia Commons file page</a></dd>
<dt>Changes</dt><dd>{html.escape(c["modifications"])} Local copy: <a href="../{c["file"]}">{c["file"]}</a>.</dd>
<dt>Used in</dt><dd>{" ".join(uses)}{sens}</dd></dl></div></li>''')
from collections import Counter
lic = Counter(c["license"] for c in IM.values())
lic_html = ", ".join(f"{html.escape(k)}: {v}" for k, v in sorted(lic.items(), key=lambda x: -x[1]))
tpl = (SITE / "concept-maps/ch01-atrophy.html").read_text(encoding="utf-8")
head = tpl[:tpl.index('<main')].replace("Atrophy · Concept Map", "Image Credits").replace('href="../css/concept-maps.css"', 'href="../css/credits.css"').replace('<body data-page="map">', '<body data-page="credits">')
foot = tpl[tpl.index('</main>') + len('</main>'):]
body = f'''<main id="main" class="wrap cr-wrap">
    <h1>Image credits</h1>
    <p class="cr-intro">Every picture on this site comes from Wikimedia Commons and is used under an open license (public domain, CC0, CC BY or CC BY-SA). Titles link to the original file page; license names link to the license. We resized and compressed each image for the web (see “Changes”). Images are decorative study aids and are not from the Gould textbook.</p>
    <p class="cr-intro"><strong>{len(IM)} images</strong> — licenses: {lic_html}.</p>
    <label class="cr-search"><span>Filter</span><input id="cr-filter" type="search" placeholder="Search by title, author, license or topic" autocomplete="off"></label>
    <p class="cr-count" id="cr-count"></p>
    <ol class="cr-list">
{chr(10).join(rows)}
    </ol>
  </main>'''
(SITE / "credits").mkdir(exist_ok=True)
(SITE / "credits/index.html").write_text(head + body + foot.replace('</body></html>', '<script src="../js/credits.js"></script>\n</body></html>'), encoding="utf-8")
(SITE / "css/credits.css").write_text('''.cr-wrap h1 { margin-bottom: 8px; }
.cr-intro { max-width: 70ch; line-height: 1.5; }
.cr-search { display: flex; gap: 10px; align-items: center; margin: 14px 0 4px; }
.cr-search input { flex: 1; max-width: 420px; padding: 8px 10px; border: 1px solid var(--line, #d7dfe3); border-radius: 8px; font: inherit; }
.cr-count { color: #5c6d76; font-size: 14px; margin: 4px 0 12px; }
.cr-list { list-style: none; padding: 0; margin: 0; display: grid; gap: 12px; }
.cr-item { display: grid; grid-template-columns: 120px 1fr; gap: 14px; padding: 12px; background: #fff; border: 1px solid var(--line, #d7dfe3); border-radius: 12px; }
.cr-item > div { min-width: 0; }
.cr-item img { width: 120px; height: auto; max-height: 120px; object-fit: contain; border-radius: 6px; background: #f4f7f8; }
.cr-item dl { display: grid; grid-template-columns: max-content 1fr; gap: 2px 12px; margin: 6px 0 0; font-size: 14px; line-height: 1.4; }
.cr-item dt { color: #5c6d76; font-weight: 600; } .cr-item dd { margin: 0; overflow-wrap: anywhere; }
.cr-item dd span { display: block; } .cr-note { color: #8a5a00; font-style: italic; }
.cr-item[hidden] { display: none; }
@media (max-width: 560px) { .cr-item { grid-template-columns: 80px 1fr; gap: 10px; padding: 10px; } .cr-item img { width: 80px; } .cr-item dl { grid-template-columns: 1fr; } .cr-item dt { margin-top: 4px; } }
''', encoding="utf-8")
(SITE / "js/credits.js").write_text('''(function () {
  var input = document.getElementById("cr-filter"), count = document.getElementById("cr-count");
  var items = Array.prototype.slice.call(document.querySelectorAll(".cr-item"));
  function apply() {
    var q = input.value.trim().toLowerCase(), n = 0;
    items.forEach(function (li) { var show = !q || li.getAttribute("data-search").indexOf(q) !== -1; li.hidden = !show; if (show) n++; });
    count.textContent = "Showing " + n + " of " + items.length + " images";
  }
  input.addEventListener("input", apply); apply();
  if (location.hash) { var t = document.getElementById(location.hash.slice(1)); if (t) t.scrollIntoView(); }
})();
''', encoding="utf-8")
print("credits page:", len(IM), "images;", lic)
