#!/usr/bin/env python3
"""Build a Gould's Pathophysiology (8th ed.) chapter review guide PDF from chNN.md.

Usage:
    python3 build.py ch01            # -> Gould_Ch01_Review_Guide.pdf + previews/ch01_p1.png
    python3 build.py 1 26 2          # several chapters (numbers or chNN)
    python3 build.py --all           # every chNN.md in this folder
    python3 build.py ch01 --no-preview

Inputs per chapter
    chNN.md                 the guide text (format below)
    rationales/chNN.txt     one line per 7th-ed test bank question:  N | <## or ### heading in chNN.md> | one-line why
    extras/chNN.json       optional original questions (num, stem, options, answer, heading, why) appended after the test bank
    testbank/testbank.json  parsed test bank (testbank/parse_testbank.py); stems, options and keys come from here,
                            so questions, choices and keys are never retyped by hand.
    toc_8th.json            8th-ed headings (make_toc.py); build warns if a TOC heading is missing from chNN.md.

chNN.md format (plain Markdown):
    # Chapter N: <8th ed. title from TOC_8th.md>
    ## Learning Objectives   (numbered list)
    ## Key Terms             (table Term | Definition)
    ## <each 8th-ed TOC heading, in book order>   (### for obvious subsections)
       > **Clinical tip:** ...  orange callout   > **Exam tip:** ... teal callout   > **Memory:** ... gold callout
    ## Clinical Examples     (bullets; orange box)        optional
    ## Memory Aids           (bullets; gold box)
    ## Chapter Summary       (bullets; navy box)
    ## Practice Questions    (1-2 sentence intro only; build.py appends EVERY test-bank question for the chapter with
                              all its choices (a-e) and numbered sub-items, no answers shown, then adds a separate
                              ## Answer Key section on a new page: number, correct letter + answer text, one-line why)

Checks (build fails on 1-2, warns on 3):
    1. every test-bank question for the chapter has a rationale line, and no extras
    2. every rationale points to a heading that exists in chNN.md
    3. every 8th-ed TOC heading for the chapter appears as a ##/### heading in chNN.md

Look = the user's A&P Quick Review packet (/workspace/ap_packet/build.py fancy style). Rendering = one headless
Chrome over DevTools (_chrome.py); `google-chrome --print-to-pdf` hangs on this box.
Intermediate HTML goes to render/ (not build/, which the box may wipe).
Requires: google-chrome, poppler-utils, markdown-it-py, websocket-client.
"""
import argparse, datetime, html, json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from _chrome import Chrome  # noqa: E402
from markdown_it import MarkdownIt

BOOK = "Gould's Pathophysiology for the Health Professions"
EDITION = "8th Edition"
AUTHORS = "Hubert, Sahawneh &amp; Sahawneh"
HEADER_LEFT = f"{BOOK} \u2022 {EDITION}"
NAVY, TEAL, ORANGE, GOLD, SLATE = "#1c355e", "#1b6e7a", "#c45c26", "#d39b16", "#6b7d8f"
RENDER = ROOT / "render"

EXTRA_CSS = r"""
.gchart { break-inside: avoid; page-break-inside: avoid; margin: 7pt 0 9pt; border: 0.8pt solid #b9c9cf; border-radius: 4pt; overflow: hidden; }
.gchart-title { background: #1b4f72; color: #fff; font-weight: 700; font-size: 9.5pt; padding: 3.5pt 7pt; display: flex; justify-content: space-between; align-items: baseline; gap: 8pt; }
.gchart-label { font-weight: 400; font-size: 6.6pt; font-style: italic; opacity: .9; white-space: nowrap; }
.gchart table.gchart-table { width: 100%; border-collapse: collapse; margin: 0; font-size: 8pt; }
.gchart-table th { background: #e3eef2; color: #14384f; text-align: left; padding: 2.5pt 5pt; border-bottom: 0.6pt solid #b9c9cf; }
.gchart-table td { padding: 2.5pt 5pt; border-bottom: 0.4pt solid #dbe4e8; vertical-align: top; line-height: 1.28; }
.gchart-table tr:nth-child(even) td { background: #f6fafb; }
.gchart-note { margin: 2pt 7pt 4pt; font-size: 7pt; color: #5c6d76; font-style: italic; }
.gsteps { display: flex; align-items: stretch; gap: 3pt; padding: 6pt; }
.gstep { flex: 1; border: 0.6pt solid #b9c9cf; border-radius: 4pt; background: #f6fafb; padding: 4pt 4pt 5pt; text-align: center; font-size: 7.4pt; line-height: 1.25; }
.gstep strong { display: block; color: #14384f; font-size: 8pt; margin: 1pt 0; } .gstep span { display: block; }
.gstep-n { display: inline-block !important; width: 12pt; height: 12pt; line-height: 12pt; border-radius: 50%; background: #1b6e7a; color: #fff; font-weight: 700; font-size: 7.5pt; }
.gstep-arrow { align-self: center; color: #1b6e7a; font-weight: 700; font-size: 11pt; }

.gfig { break-inside: avoid; page-break-inside: avoid; margin: 7pt auto 8pt; max-width: 60%; text-align: center; }
.gfig img { max-width: 100%; max-height: 62mm; width: auto; height: auto; border: 0.5pt solid #cfd8dc; border-radius: 3pt; }
.gfig figcaption { font-size: 6.8pt; line-height: 1.3; color: #5c6d76; text-align: left; margin-top: 2pt; }
.gfig figcaption a { color: #1b6e7a; text-decoration: none; }

@page :first { margin-top: 0.4in; @top-left-corner { content: none; } @top-left { content: none; }
               @top-right { content: none; } @top-right-corner { content: none; } }
body { font-size: 10pt; line-height: 1.25; }
/* page-1 hero */
.hero { position: relative; background: #1c355e; color: #fff; border-radius: 8pt; overflow: hidden;
        border-bottom: 4pt solid #c45c26; margin: 0 0 9pt; }
.hero .band { background: #1b6e7a; border-bottom: 3pt solid #c45c26; text-align: center; padding: 8pt 10pt 7pt; }
.hero .band .l1 { font-weight: bold; font-size: 9.6pt; letter-spacing: 1.6pt; text-transform: uppercase; }
.hero .band .l2 { font-size: 7.8pt; letter-spacing: 1.2pt; color: #d7ecee; margin-top: 2pt; text-transform: uppercase; }
.hero .ecg { position: absolute; right: 0; top: 34pt; width: 38%; height: 50pt; opacity: 0.45; }
.hero .main { position: relative; padding: 16pt 18pt 12pt 94pt; min-height: 66pt; }
.hero .num { position: absolute; left: 18pt; top: 15pt; width: 60pt; height: 60pt; border-radius: 50%;
             background: #1b6e7a; border: 2.5pt solid #fff; text-align: center;
             font: bold 28pt/60pt "Liberation Serif", Georgia, serif; }
.hero .kicker { font: bold 8pt "Liberation Sans", Arial, sans-serif; letter-spacing: 1.8pt; color: #f2a477; text-transform: uppercase; }
.hero h1 { font: bold 25pt/1.08 "Liberation Serif", Georgia, serif; margin: 3pt 0 4pt; color: #fff; border: 0; padding: 0; }
.hero .sub { font: 10pt "Liberation Serif", Georgia, serif; color: #dfe7f0; }
.hero .chips { display: flex; flex-wrap: wrap; justify-content: center; gap: 5pt 6pt; padding: 2pt 12pt 11pt; }
.hero .chip { display: flex; align-items: center; gap: 4pt; background: rgba(255,255,255,0.08);
              border: 0.8pt solid rgba(255,255,255,0.35); border-radius: 11pt; padding: 2.5pt 8pt 2.5pt 3pt; font-size: 7.8pt; }
.hero .chip .ico { width: 14pt; height: 14pt; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center; }
.hero .chip .ico svg { width: 9pt; height: 9pt; }
/* boxed sections */
.learning-objectives, .chapter-summary, .clinical-examples {
  border-radius: 6pt; padding: 0 9pt 5pt; margin: 8pt 0 7pt;
  -webkit-box-decoration-break: clone; box-decoration-break: clone; }
.learning-objectives h2, .chapter-summary h2, .clinical-examples h2 {
  margin: 0 -9pt 5pt; padding: 3.5pt 9pt; border-radius: 5pt 5pt 0 0; border: 0; color: #fff; font-size: 11pt; }
.learning-objectives h2 .ico, .chapter-summary h2 .ico, .clinical-examples h2 .ico { background: #fff; }
.learning-objectives { background: #e8f3f4; border: 1.25pt solid #1b6e7a; }
.learning-objectives h2 { background: #1b6e7a; }
.learning-objectives > ol { columns: 2; column-gap: 0.3in; margin-bottom: 0; }
.learning-objectives > ol > li { break-inside: avoid; }
.clinical-examples { background: #fcefe7; border: 1.25pt solid #c45c26; }
.clinical-examples h2 { background: #c45c26; }
.clinical-examples li::marker { content: "\271A  "; color: #c45c26; font-size: 8pt; }
.clinical-examples li { break-inside: avoid; }
.chapter-summary { background: #eef3f9; border: 1.25pt solid #1c355e; }
.chapter-summary h2 { background: #1c355e; }
.chapter-summary li { break-inside: avoid; }
.chapter-summary li::marker { content: "\25B8  "; color: #c45c26; }
.memory-aids { break-inside: auto; }
.memory-aids li { break-inside: avoid; }
/* sub-sections (### = TOC subsections) */
h3 { font-size: 11pt; color: #1c355e; margin: 9pt 0 4pt; padding: 1.5pt 0 1.5pt 7pt; border-left: 3.5pt solid #c45c26; }
section > p:has(> strong:only-child) { break-after: avoid; page-break-after: avoid; margin: 6pt 0 2.5pt; }
section > p:has(> strong:only-child) > strong { color: #1b6e7a; font-size: 10.5pt; }
/* inline callouts */
blockquote { margin: 5pt 0 7pt; padding: 4pt 9pt 4pt 30pt; border-radius: 5pt; position: relative; break-inside: avoid;
             background: #f1f5f9; border-left: 4pt solid #6b7d8f; }
blockquote p { margin: 0; }
blockquote .bq-ico { position: absolute; left: 7pt; top: 4.5pt; width: 15pt; height: 15pt; border-radius: 50%;
                     display: inline-flex; align-items: center; justify-content: center; }
blockquote .bq-ico svg { width: 9.5pt; height: 9.5pt; }
blockquote.clinical { background: #fcefe7; border-left-color: #c45c26; }
blockquote.clinical strong:first-child { color: #c45c26; }
blockquote.exam { background: #e8f3f4; border-left-color: #1b6e7a; }
blockquote.exam strong:first-child { color: #1b6e7a; }
blockquote.memory { background: #fff7dc; border-left-color: #d39b16; }
blockquote.memory strong:first-child { color: #a8780b; }
/* test bank practice questions + answer key (generated) */
.practice-questions { break-before: page; page-break-before: always; }
.practice-questions > p { font-size: 9pt; color: #41566b; margin-bottom: 5pt; break-after: avoid; page-break-after: avoid; }
.practice-questions ol.pq { columns: 2; column-gap: 0.3in; column-rule: 0.75pt solid #c9d3de; margin: 0; padding-left: 20pt; }
.practice-questions ol.pq > li { break-inside: avoid; page-break-inside: avoid; margin-bottom: 6pt; }
.practice-questions ol.sub { list-style: none; padding-left: 8pt; margin: 1pt 0 1pt; columns: 1; }
.practice-questions ol.sub > li { margin: 0; color: #41566b; }
.practice-questions ul.opts, .practice-questions ul.opts-long { list-style: none; padding-left: 8pt; margin: 1.5pt 0 0; }
.practice-questions ul.opts { display: grid; grid-template-columns: 1fr 1fr; column-gap: 6pt; }
.practice-questions ul.opts > li, .practice-questions ul.opts-long > li { margin: 0; }
.practice-questions .ol { font-weight: bold; color: #1b6e7a; }
.answer-key { break-before: page; page-break-before: always; break-inside: auto; font-size: 8.3pt; }
.answer-key > p { font-size: 9pt; color: #41566b; margin-bottom: 4pt; }
.answer-key ol.ak { columns: 2; column-gap: 0.3in; column-rule: 0.75pt solid #c9d3de; margin: 0; padding-left: 20pt; line-height: 1.18; }
.answer-key ol.ak > li { break-inside: avoid; page-break-inside: avoid; margin: 0 0 2.2pt; }
.answer-key ol.ak .k { display: inline-block; min-width: 9pt; text-align: center; background: #1b6e7a; color: #fff;
                       border-radius: 2pt; padding: 0 3pt; font-weight: bold; margin-right: 3pt; }
.answer-key ol.ak .at { font-weight: bold; color: #1c355e; }
.answer-key ol.ak .see { color: #7a8896; font-size: 7.4pt; white-space: nowrap; }
.answer-key ol.ak .fix { display: block; margin: 0.6pt 0 0.4pt; padding: 0.8pt 3pt; border-radius: 2pt; font-size: 7.4pt; line-height: 1.2; }
.answer-key ol.ak .fix.c { background: #e6f4ea; border-left: 2pt solid #2e7d32; }
.answer-key ol.ak .fix.d { background: #fff4e0; border-left: 2pt solid #c77700; }
.answer-key ol.ak .badge { font-weight: bold; text-transform: uppercase; letter-spacing: 0.3pt; margin-right: 3pt; }
.answer-key ol.ak .fix.c .badge { color: #2e7d32; } .answer-key ol.ak .fix.d .badge { color: #a35f00; }
.answer-key ol.ak .src { color: #5b6b7a; font-style: italic; }
.answer-key ol.ak .url { word-break: break-all; font-style: normal; }
/* styled per-disorder cards (detected from Pathophysiology/Manifestations/... tables) */
table.disorder-card { border: 1.25pt solid #1c355e; margin: 5pt 0 7pt; font-size: 8.8pt; line-height: 1.22;
                      break-inside: avoid; page-break-inside: avoid; border-radius: 4pt; overflow: hidden; }
table.disorder-card thead th { background: #1c355e; color: #fff; font-size: 9.8pt; font-weight: bold;
                               padding: 3.2pt 6.5pt; border: 0; border-bottom: 2.2pt solid #c45c26; }
table.disorder-card .dc-hdr { display: flex; justify-content: space-between; align-items: baseline; gap: 10pt; }
table.disorder-card .dc-tag { font-size: 8pt; font-weight: normal; color: #d7ecee; font-style: italic; white-space: nowrap; }
table.disorder-card tbody td { border: 0.65pt solid #c3cfda; padding: 2.2pt 5.5pt; }
table.disorder-card tbody tr:nth-child(even) td:last-child { background: #f4f8fb; }
table.disorder-card tbody tr:nth-child(odd) td:last-child { background: #fff; }
table.disorder-card tbody td:first-child { width: 16%; background: #e8f3f4; color: #1c355e; font-weight: bold; white-space: nowrap; }
"""

def _svg(inner, color="#fff"):
    return (f'<svg viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2.4" stroke-linecap="round" '
            f'stroke-linejoin="round" xmlns="http://www.w3.org/2000/svg">{inner}</svg>')

SHAPES = {
    "concept": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4.5"/><circle cx="12" cy="12" r="0.8" fill="C"/>',
    "book": '<path d="M4 5.5h6.5a2 2 0 0 1 2 2V20a1.6 1.6 0 0 0-1.6-1.6H4z"/><path d="M20 5.5h-6.5a2 2 0 0 0-2 2V20a1.6 1.6 0 0 1 1.6-1.6H20z"/>',
    "star": '<path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1-4.4-4.3 6.1-.9z" fill="C"/>',
    "cross": '<path d="M9.5 3.5h5v6h6v5h-6v6h-5v-6h-6v-5h6z" fill="C"/>',
    "bulb": '<path d="M9 17.5h6M10 21h4"/><path d="M12 3a6 6 0 0 0-3.6 10.8c.6.5.9 1.2.9 2v.2h5.4v-.2c0-.8.3-1.5.9-2A6 6 0 0 0 12 3z"/>',
    "q": '<path d="M8.6 8.5a3.5 3.5 0 1 1 5 3.2c-1 .5-1.6 1.3-1.6 2.4v.7"/><circle cx="12" cy="19" r="0.9" fill="C"/>',
    "check": '<path d="M4.5 12.5l4.8 4.8L19.5 7"/>',
    "flag": '<path d="M5 21V4"/><path d="M5 4h12l-2.5 4L17 12H5"/>',
    "list": '<path d="M9 6h11M9 12h11M9 18h11"/><circle cx="4.5" cy="6" r="1" fill="C"/><circle cx="4.5" cy="12" r="1" fill="C"/><circle cx="4.5" cy="18" r="1" fill="C"/>',
}
SECTIONS = {  # slug -> (icon, color, boxed)
    "learning-objectives": ("flag", TEAL, True), "key-terms": ("book", TEAL, False),
    "clinical-examples": ("cross", ORANGE, True), "memory-aids": ("bulb", GOLD, True),
    "chapter-summary": ("list", NAVY, True), "practice-questions": ("q", NAVY, False),
    "answer-key": ("check", SLATE, True),
}
CHIPS = [("learning-objectives", "Objectives"), ("key-terms", "Key Terms"), ("_core", "8th-ed. Chapter Outline"),
         ("memory-aids", "Memory Aids"), ("chapter-summary", "Summary"),
         ("practice-questions", "All Test-Bank Questions"), ("answer-key", "Answer Key + Why")]

def icon(key, white_badge):
    shape, col, _ = SECTIONS.get(key, ("concept", TEAL, False))
    c = col if white_badge else "#fff"
    return _svg(SHAPES[shape].replace('"C"', f'"{c}"'), c)

ECG = ('<svg class="ecg" viewBox="0 0 600 90" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">'
       '<polyline fill="none" stroke="#c45c26" stroke-width="3" stroke-linejoin="round" stroke-linecap="round" '
       'points="0,55 330,55 350,55 362,40 374,55 400,55 412,62 426,8 442,82 456,55 480,55 498,44 520,55 600,55"/></svg>')

MD = MarkdownIt("commonmark", {"html": False, "typographer": False}).enable("table").enable("strikethrough")

def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", re.sub(r"<[^>]+>", "", html.unescape(text)).lower()).strip("-")

def norm(h):
    return re.sub(r"[^a-z0-9]+", " ", h.lower().replace("’", "'")).strip()

def preprocess(md):
    out, in_q, q_indent = [], False, 3
    for line in md.splitlines():
        if line.startswith("## "):
            in_q = line.strip().lower().startswith(("## practice questions", "## quick quiz"))
        if in_q:
            q = re.match(r"^(\d+[.)])\s+", line)
            if q: q_indent = len(q.group(0))
            o = re.match(r"^\s+([a-dA-D][.)]\s+.*)$", line)
            if o: line = " " * q_indent + "- " + o.group(1)
        out.append(line)
    return "\n".join(out) + "\n"

def split_stem(stem):
    """'Which ... ? 1. Hypoxia 2. Cold ...' -> ('Which ... ?', ['Hypoxia', 'Cold', ...])"""
    m = re.search(r"\s1\.\s+(?=\S)", stem)
    if not m or not re.search(r"\s2\.\s", stem[m.start():]):
        return stem, []
    items = re.split(r"\s*\b\d\.\s+", stem[m.start():].strip())
    return stem[:m.start()].strip(), [x.strip() for x in items if x.strip()]

def load_testbank(n, headings):
    """Return (practice_html, answer_key_html, count); exit on missing/extra rationales or unknown headings."""
    tb = json.loads((ROOT / "testbank" / "testbank.json").read_text(encoding="utf-8")).get(str(n))
    if not tb:
        print(f"  note: no test bank chapter {n}"); return "", "", 0
    rfile = ROOT / "rationales" / f"ch{n:02d}.txt"
    if not rfile.exists(): sys.exit(f"missing {rfile}")
    why = {}
    for ln in rfile.read_text(encoding="utf-8").splitlines():
        if not ln.strip() or ln.startswith("#"): continue
        num, see, text = [x.strip() for x in ln.split("|", 2)]
        why[int(num)] = (see, text)
    nums = [q["num"] for q in tb["questions"]]
    errs = [f"no rationale for Q{x}" for x in nums if x not in why] + [f"rationale for unknown Q{x}" for x in why if x not in nums]
    hset = {norm(h) for h in headings}
    errs += [f"Q{x}: heading '{s}' not in ch{n:02d}.md" for x, (s, _) in why.items() if norm(s) not in hset]
    if errs: sys.exit("Test bank errors:\n  " + "\n  ".join(errs))
    ovf = ROOT / "answer_overrides.json"
    ov = {o["q"]: o for o in (json.loads(ovf.read_text(encoding="utf-8")) if ovf.exists() else []) if o["chapter"] == n}
    bad = [x for x in ov if x not in nums]
    if bad: sys.exit(f"override for unknown Q{bad}")
    pq, ak = [], []
    for q in tb["questions"]:
        stem, subs = split_stem(re.sub(r"[“\"]\s*[”\"]", "“______”", q["stem"]))
        sub = ("<ol class=\"sub\">" + "".join(f"<li>{i}. {html.escape(t)}</li>" for i, t in enumerate(subs, 1)) + "</ol>") if subs else ""
        opts = q["options"]
        long_ = any(len(v) > 26 for v in opts.values())
        oh = "".join(f'<li><span class="ol">{k}.</span> {html.escape(v)}</li>' for k, v in opts.items())
        pq.append(f'<li value="{q["num"]}">{html.escape(stem)}{sub}<ul class="{"opts-long" if long_ else "opts"}">{oh}</ul></li>')
        k = q["answer"].lower(); see, text = why[q["num"]]
        o = ov.get(q["num"]); fix = ""
        if o:
            if o["original"].lower() != k: sys.exit(f"override ch{n} Q{q['num']}: original {o['original']} != test bank key {k}")
            srcs = (f' <span class="src">Source: {html.escape(o["source"])}' + (f' (<span class="url">{html.escape(o["url"])}</span>)' if o["url"] else "") + "</span>") if o["source"] else ""
            if o["corrected"]:
                c = o["corrected"].lower(); text = o["why"]
                fix = (f'<span class="fix c"><span class="badge">Corrected</span>Test bank key: {k.upper()}; corrected to {c.upper()}.{srcs}</span>')
                k = c
            else:
                fix = f'<span class="fix d"><span class="badge">Disputed</span>Official key kept. {html.escape(o["why"])}{srcs}</span>'
        ak.append(f'<li value="{q["num"]}"><span class="k">{k}</span><span class="at">{html.escape(opts[k])}</span> '
                  f'&mdash; {MD.renderInline(text)} <span class="see">[{html.escape(see)}]</span>{fix}</li>')
    extras_path = ROOT / "extras" / f"ch{n:02d}.json"
    extras = json.loads(extras_path.read_text(encoding="utf-8")) if extras_path.exists() else []
    official = set(nums)
    for q in extras:
        if q["num"] in official: sys.exit(f"extras ch{n} Q{q['num']} collides with the test bank")
        if norm(q["heading"]) not in hset: sys.exit(f"extras Q{q['num']}: heading '{q['heading']}' not in ch{n:02d}.md")
        opts = q["options"]
        stem, subs = split_stem(q["stem"])
        sub = ("<ol class=\"sub\">" + "".join(f"<li>{i}. {html.escape(t)}</li>" for i, t in enumerate(subs, 1)) + "</ol>") if subs else ""
        long_ = any(len(v) > 26 for v in opts.values())
        oh = "".join(f'<li><span class="ol">{k}.</span> {html.escape(v)}</li>' for k, v in opts.items())
        pq.append(f'<li value="{q["num"]}">{html.escape(stem)}{sub}<ul class="{"opts-long" if long_ else "opts"}">{oh}</ul></li>')
        k = q["answer"].lower()
        if k not in opts: sys.exit(f"extras Q{q['num']}: answer {k} is not a choice")
        tag = '<span class="fix d"><span class="badge">Original</span>Not from the Gould test bank.</span>'
        ak.append(f'<li value="{q["num"]}"><span class="k">{k}</span><span class="at">{html.escape(opts[k])}</span> '
                  f'&mdash; {MD.renderInline(q["why"])} <span class="see">[{html.escape(q["heading"])}]</span>{tag}</li>')
    return (f'<ol class="pq">{"".join(pq)}</ol>', f'<ol class="ak">{"".join(ak)}</ol>', len(pq))

sys.path.insert(0, "/workspace/patho_site/tools/images")
import figure as FIG
_IMG = FIG.load()
CREDITS_URL = "https://antonetti12.github.io/patho-study-hub/credits/index.html"
import charts as CHARTS_MOD
def guide_charts(n):
    return [(norm(sec), h) for sec, h in CHARTS_MOD.CHARTS.get(n, [])]

def guide_figs(n):
    """[(norm(section), figure html)] for chapter n from data/image_credits.json 'guides' (non-sensitive images only)."""
    out = []
    for g in _IMG.get("guides", {}).get(str(n), []):
        c = _IMG["images"][g["id"]]
        if c.get("sensitive"): continue
        cap = FIG.credit_line(c)
        out.append((norm(g["section"]), f'<figure class="gfig"><img src="file://{FIG.SITE}/{c["file"]}" alt="{html.escape(c["title"])}">'
                    f'<figcaption>{cap}</figcaption></figure>'))
    return out

def render_chapter(n, raw, images=True):
    m = re.search(r"^#\s+(.+)$", raw, re.M)
    title = m.group(1).strip() if m else f"Chapter {n}"
    name = re.sub(r"^Chapter\s+\d+\s*[:.\-]\s*", "", title)
    rest = raw[m.end():] if m else raw
    headings = re.findall(r"^#{2,3}\s+(.+?)\s*$", rest, re.M)
    # TOC check
    toc = json.loads((ROOT / "toc_8th.json").read_text(encoding="utf-8")).get(str(n), {"headings": []})
    hset = {norm(h) for h in headings}
    missing = [h for h in toc["headings"] if norm(h) not in hset]
    if missing: print("  WARNING: 8th-ed TOC headings not in guide: " + "; ".join(missing))
    pq_html, ak_html, nq = load_testbank(n, headings)
    if re.search(r"^## (Answer Key|Test Bank Answer Overview)\s*$", rest, re.M):
        sys.exit("chNN.md must not contain '## Answer Key' / '## Test Bank Answer Overview'; build.py generates the key")
    if pq_html:
        if not re.search(r"^## Practice Questions\s*$", rest, re.M):
            rest += f"\n\n## Practice Questions\n\nAll {nq} Chapter {n} questions from the Gould test bank. Answers are in the Answer Key on the next page.\n"
        nfix = ak_html.count('fix c'); ndis = ak_html.count('fix d')
        note = ""
        if nfix or ndis:
            note = (" Because the test bank is one edition behind, a few keys were checked against current sources: "
                    "**Corrected** items show the answer supported by the cited source, and **Disputed** items keep the official key with a caution.")
        rest += (f"\n\n## Answer Key\n\nCorrect answer and why for each of the {nq} practice questions. "
                 f"Brackets name the section above that covers it.{note}\n")
    body = MD.render(preprocess(rest))
    body = re.sub(r'(&lt;|&gt;|≤|≥) (?=[\d.])', '\\1\u00a0', body)
    def bq(mm):
        inner = mm.group(1)
        lab = re.search(r"<strong>([^<:]+):?</strong>", inner)
        kind = lab.group(1).lower() if lab else ""
        cls, shape, col = ("clinical", "cross", ORANGE) if "clinic" in kind else \
                          ("memory", "bulb", GOLD) if "memor" in kind else ("exam", "star", TEAL)
        return (f'<blockquote class="{cls}"><span class="bq-ico" style="background:{col}">'
                f'{_svg(SHAPES[shape].replace(chr(34)+"C"+chr(34), chr(34)+"#fff"+chr(34)))}</span>{inner}</blockquote>')
    body = re.sub(r"<blockquote>(.*?)</blockquote>", bq, body, flags=re.S)
    def opts(mm):
        items = re.findall(r"<li>(.*?)</li>", mm.group(1), re.S)
        long_ = any(len(re.sub(r"<[^>]+>", "", i)) > 26 for i in items)
        return f'<ul class="{"opts-long" if long_ else "opts"}">{mm.group(1)}</ul>'
    body = re.sub(r"<ul>((?:\s*<li>[a-dA-D][.)].*?</li>)+\s*)</ul>", opts, body, flags=re.S)
    def style_disorder_table(mm):
        tbl = mm.group(0)
        if not re.search(r'<td>(?:<strong>)?Pathophysiology(?:</strong>)?</td>', tbl):
            return tbl
        tbl = tbl.replace('<table>', '<table class="disorder-card">', 1)
        # Merge empty second header cell, or show category tag at top right
        tbl = re.sub(
            r'<thead>\s*<tr>\s*<th>(.*?)</th>\s*<th>\s*</th>\s*</tr>\s*</thead>',
            r'<thead><tr><th colspan="2">\1</th></tr></thead>',
            tbl, count=1, flags=re.S
        )
        tbl = re.sub(
            r'<thead>\s*<tr>\s*<th>(.*?)</th>\s*<th>(.*?)</th>\s*</tr>\s*</thead>',
            r'<thead><tr><th colspan="2"><div class="dc-hdr"><span>\1</span><span class="dc-tag">\2</span></div></th></tr></thead>',
            tbl, count=1, flags=re.S
        )
        return tbl
    body = re.sub(r'<table>.*?</table>', style_disorder_table, body, flags=re.S)
    parts = re.split(r"(?=<h2>)", body)
    gfigs = guide_figs(n) if images else []
    gcharts = guide_charts(n)
    used_charts = set()
    def hnorm(inner):
        return norm(html.unescape(re.sub(r"<[^>]+>", "", inner)))
    def put_charts(seg):
        """Insert each chart right after its <h2>/<h3> heading inside seg."""
        for m in list(re.finditer(r"<h([23])>(.*?)</h\1>", seg, re.S))[::-1]:
            key = hnorm(m.group(2))
            mine = [h for sec, h in gcharts if sec == key]
            if mine:
                used_charts.add(key)
                seg = seg[:m.end()] + "".join(mine) + seg[m.end():]
        return seg
    out = [parts[0]]
    for part in parts[1:]:
        h = re.match(r"<h2>(.*?)</h2>", part, re.S)
        key = slug(h.group(1))
        boxed = SECTIONS.get(key, (None, None, False))[2]
        part = part.replace(h.group(0), f'<h2><span class="ico">{icon(key, boxed)}</span>{h.group(1)}</h2>', 1)
        htxt = norm(re.sub(r"<[^>]+>", "", h.group(1)).replace("&amp;", "&").replace("&#39;", "'"))
        mine = [f for sec, f in gfigs if sec == htxt]
        if mine:
            hend = part.find("</h2>") + 5
            cut = part.find("<h3", hend)
            if cut == -1:
                cut = part.find("</p>", hend)
                cut = cut + 4 if cut != -1 else hend
            tail = part[cut:]
            part = part[:cut] + mine[0] + (tail + "".join(mine[1:]) if len(mine) > 1 else tail)
        part = put_charts(part)
        if key == "practice-questions": part += pq_html
        if key == "answer-key": part += ak_html
        out.append(f'<section class="{key}">{part}</section>')
    miss = [sec for sec, _ in gcharts if sec not in used_charts]
    if miss: print("  WARNING: chart sections not found: " + "; ".join(miss))
    return name, "".join(out), nq, len(toc["headings"]) - len(missing), len(toc["headings"])

def hero(n, name):
    chips = []
    for k, label in CHIPS:
        _, col, boxed = SECTIONS.get(k, ("concept", TEAL, False))
        chips.append(f'<div class="chip"><span class="ico" style="background:{"#fff" if boxed else col}">'
                     f'{icon(k, boxed)}</span>{label}</div>')
    return (f'<div class="hero"><div class="band"><div class="l1">{html.escape(BOOK)} &bull; {EDITION}</div>'
            f'<div class="l2">{AUTHORS} &nbsp;&middot;&nbsp; Chapter Review Guide &nbsp;&middot;&nbsp; Nursing</div></div>{ECG}'
            f'<div class="main"><div class="num">{n}</div><div class="kicker">Chapter {n} &middot; Review Guide</div>'
            f'<h1>{html.escape(name)}</h1><div class="sub">8th-edition outline &middot; every test-bank concept &middot; '
            f'all test-bank questions + answer key</div></div>'
            f'<div class="chips">{"".join(chips)}</div></div>')

def css_str(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'

def build_one(chrome, n, preview=True, images=True):
    src = ROOT / f"ch{n:02d}.md"
    if not src.exists(): sys.exit(f"missing {src}")
    name, body, nq, toc_hit, toc_all = render_chapter(n, src.read_text(encoding="utf-8"), images)
    css = (ROOT / "theme.css").read_text(encoding="utf-8")
    css = (css.replace("__HDR_LEFT__", css_str(HEADER_LEFT))
              .replace("__HDR_RIGHT__", css_str(f"Chapter {n} \u00b7 {name}"))
              .replace("__FOOT_LEFT__", css_str(f"Gould 8th ed. \u2022 Chapter {n} Review Guide \u2022 built {datetime.date.today():%b %-d, %Y}")))
    doc = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
           f'<title>{html.escape(f"Gould Chapter {n}: {name} — Review Guide")}</title>'
           f'<style>{css}\n{EXTRA_CSS}</style></head><body>{hero(n, name)}'
           f'<div id="ch{n:02d}">{body}</div></body></html>')
    RENDER.mkdir(exist_ok=True)
    suffix = "" if images else "_text"
    h = RENDER / f"ch{n:02d}{suffix}.html"; h.write_text(doc, encoding="utf-8")
    pdf = ROOT / f"Gould_Ch{n:02d}_Review_Guide{suffix}.pdf"
    chrome.pdf(h, pdf)
    pages = int(re.search(r"^Pages:\s+(\d+)", subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout, re.M).group(1))
    if preview:
        pv = ROOT / "previews"; pv.mkdir(exist_ok=True)
        subprocess.run(["pdftoppm", "-png", "-r", "110", "-f", "1", "-l", "1", "-singlefile", str(pdf), str(pv / f"ch{n:02d}_p1")], check=True)
    words = len(src.read_text(encoding="utf-8").split())
    print(f"Chapter {n}: {name}\n  {src.name} ({words} words) -> {pdf.name}: {pages} pages; "
          f"TOC headings {toc_hit}/{toc_all}; test-bank questions {nq} (practice + key)")
    return pages

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("chapters", nargs="*", help="chapter ids: ch01 or 1")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--no-preview", action="store_true")
    a = ap.parse_args()
    nums = sorted(int(p.stem[2:]) for p in ROOT.glob("ch[0-9][0-9].md")) if a.all else \
           [int(re.sub(r"\D", "", c)) for c in a.chapters]
    if not nums: ap.error("give chapter ids (e.g. ch01) or --all")
    chrome = Chrome()
    try:
        for n in nums:
            build_one(chrome, n, not a.no_preview, images=True)    # with credited images (existing URL)
            build_one(chrome, n, False, images=False)             # text-only: no credited images/captions
    finally:
        chrome.close()

if __name__ == "__main__":
    main()
