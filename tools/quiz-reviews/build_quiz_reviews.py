#!/usr/bin/env python3
"""Build the weekly Quiz Reviews for the Patho Study Hub.

A weekly quiz (15 questions) is taken each week on the PREVIOUS week's material.
Quiz pages live in <site>/quiz-reviews/ and draw 15 questions at random (spread
across the covered chapters) from an embedded pool on every page load / Retake.

Pool = chapter-guide questions (Gould test bank + original guide extras, with their
rationales) + scored site practice-test questions (verified suggested answers).
Questions without an answer or a rationale are left out; duplicates are removed.

Re-run:  python3 build_quiz_reviews.py   (idempotent; needs pools.py output pool.json)
"""
import json, re, html, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = Path("/workspace/patho_site")
OUT = SITE / "quiz-reviews"
TOC = json.loads(Path("/workspace/gould_guides/toc_8th.json").read_text())
WEEKS = {1: [1, 26, 2], 2: [5, 7, 6, 8], 3: [14], 4: [15, 9, 4], 5: [25, 13], 6: [],
         7: [12], 8: [10, 11, 16], 9: [17], 10: [19, 18], 11: [21, 20], 12: []}
N_QUESTIONS = 15

def esc(s): return html.escape(s or "", quote=True)

def chapters_text(chs):
    names = [f"Chapter {c}" for c in chs]
    if len(names) == 1: return names[0]
    return ", ".join(names[:-1]) + " and " + names[-1]

def quizzes():
    out = []
    for w in range(2, 13):
        covers = w - 1
        chs = WEEKS[covers]
        if not chs:  # the previous week was an exam week with no new chapters
            continue
        out.append(dict(week=w, covers=covers, chapters=chs, slug=f"week-{w}-quiz-review"))
    return out

def load_pool():
    return json.loads((HERE / "pool.json").read_text())

sys.path.insert(0, str(HERE.parent / "images"))
import figure as FIG
_CR = FIG.load()
QIMG = {ref: _CR["images"][iid] for ref, iid in _CR.get("questions", {}).get("pool", {}).items() if not _CR["images"][iid].get("sensitive")}

def slim(q):
    d = dict(id=q["ref"], ch=q["chapter"], p=q["prompt"], o=q["options"], k=q["kind"],
             c=q["correct"] or [], r=q["rationale"], off=bool(q.get("official")))
    if q["kind"] == "short_answer":
        d["kw"] = q.get("keywords") or []
    im = QIMG.get(q["ref"])
    if im: d["im"] = FIG.compact(im)   # rationale image (credited), shown only in post-Submit feedback
    return d

# ---------------- page shell ----------------
def shell(title, main, scripts="", depth=1):
    rel = "../" * depth
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="noindex, nofollow, noarchive">
  <title>{esc(title)} · Pathophysiology Study Hub</title>
  <meta name="description" content="Self-hosted Pathophysiology study hub: lecture decks, practice quizzes, videos, and exam review.">
  <link rel="icon" href="{rel}favicon.svg" type="image/svg+xml">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Source+Sans+3:wght@400;500;600;700&family=Source+Serif+4:opsz,wght@8..60,500;8..60,600&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="{rel}css/styles.css">
  <link rel="stylesheet" href="{rel}css/quiz-reviews.css">
</head>

<body>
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
{main}
  <footer class="site-footer">
    <div class="footer-inner">
      <div><strong data-site-title>Pathophysiology Study Hub</strong> · self-hosted study materials · <span data-year></span></div>
      <div><span data-owner hidden></span></div>
    </div>
  </footer>
  <script src="{rel}js/config.js"></script>
  <script src="{rel}js/common.js"></script>
{scripts}</body></html>
'''

def quiz_page(qz, pool):
    chs = qz["chapters"]
    data = dict(week=qz["week"], covers=qz["covers"], chapters=chs, n=N_QUESTIONS,
                questions=[slim(q) for q in pool])
    js = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    ch_list = chapters_text(chs)
    main = f'''
  <main id="main" class="wrap qr-wrap">
    <div class="page-head">
      <p class="eyebrow">Weekly quiz review</p>
      <h1>Week {qz["week"]} Quiz Review <span class="qr-covers">(covers Week {qz["covers"]})</span></h1>
      <p>The Week {qz["week"]} quiz is on <strong>last week’s material: Week {qz["covers"]}</strong>, {esc(ch_list)}. Each start draws {N_QUESTIONS} random questions from a pool of <strong>{len(pool)}</strong>, spread across {"those chapters" if len(chs) > 1 else "the chapter"}. Submit to see your score, your answer, the correct answer and the rationale for every question.</p>
      <div class="quiz-meta"><span class="pill">{N_QUESTIONS} questions per quiz</span><span class="pill">{len(pool)} in the pool</span><span class="pill">Covers Week {qz["covers"]}</span></div>
    </div>
    <div id="results" class="results" hidden></div>
    <div class="qr-toolbar" id="qr-toolbar" hidden>
      <label class="qr-toggle"><input type="checkbox" id="qr-missed"> Show only missed</label>
      <span class="qr-missed-note" id="qr-missed-note"></span>
    </div>
    <form id="quiz-form" novalidate>
      <div id="qr-questions"></div>
      <div class="quiz-actions">
        <button class="btn" type="submit" id="qr-submit">Submit</button>
        <button class="btn secondary" type="button" id="qr-retake">Retake (new 15 questions)</button>
        <a class="btn ghost" href="index.html">All quiz reviews</a>
      </div>
    </form>
    <noscript><p>This quiz review needs JavaScript to draw its random questions.</p></noscript>
  </main>
'''
    scripts = f'  <script type="application/json" id="qr-data">{js}</script>\n  <script src="../js/quiz-reviews.js"></script>\n'
    return shell(f"Week {qz['week']} Quiz Review (covers Week {qz['covers']})", main, scripts)

def index_page(qzs, pools):
    cards = []
    for qz in qzs:
        pool = pools[qz["week"]]
        by = {}
        for q in pool: by[q["chapter"]] = by.get(q["chapter"], 0) + 1
        breakdown = " · ".join(f"Ch {c}: {by.get(c, 0)}" for c in qz["chapters"])
        cards.append(f'''<a class="test-card" href="{qz["slug"]}.html">
  <span class="ch-badge">Taken in Week {qz["week"]}</span>
  <h2>Week {qz["week"]} Quiz Review (covers Week {qz["covers"]})</h2>
  <p>The Week {qz["week"]} quiz is on last week’s material: <strong>Week {qz["covers"]}</strong>, {esc(chapters_text(qz["chapters"]))}.</p>
  <p>{N_QUESTIONS} random questions per quiz · pool of {len(pool)} ({breakdown})</p>
</a>''')
    main = f'''
  <main id="main" class="wrap">
    <div class="page-head">
      <h1>Weekly quiz reviews</h1>
      <p>Each week the class takes a {N_QUESTIONS}-question quiz on the material from the week before. Every quiz review below draws {N_QUESTIONS} random questions from the question pool for the week it covers, spread across that week’s chapters. Questions come from the chapter review guides (Gould test bank plus the guide’s added questions) and the site’s scored practice-test questions; duplicates were removed and only questions with a verified answer and a rationale are used.</p>
    </div>
    <div class="card-grid">
{"".join(cards)}
    </div>
  </main>
'''
    return shell("Weekly Quiz Reviews", main)

CSS = r'''/* Weekly quiz reviews */
.qr-wrap { max-width: 900px; }
.qr-covers { color: var(--teal-deep); font-weight: 600; }
.qr-toolbar[hidden] { display: none; }
.qr-toolbar { display: flex; align-items: center; gap: 14px; flex-wrap: wrap; margin: 0 0 14px; }
.qr-toggle { display: inline-flex; align-items: center; gap: 8px; font-weight: 600; cursor: pointer; background: #fff; border: 1px solid var(--line); border-radius: 999px; padding: 7px 14px; }
.qr-toggle input { accent-color: var(--teal); width: 16px; height: 16px; }
.qr-missed-note { color: var(--muted); font-size: 14px; }
.q-card .qr-ch { float: right; font-size: 11px; font-weight: 700; color: var(--muted); letter-spacing: .06em; text-transform: uppercase; }
.q-card h2 { clear: both; }
.q-hint.sata { color: var(--teal-deep); font-weight: 600; }
.q-feedback .qr-line { font-weight: 500; margin: 4px 0 0; color: var(--ink); }
.q-feedback .qr-line strong { font-weight: 700; }
.q-feedback .why { margin-top: 6px; }
.q-card.is-filtered { display: none; }
.results .qr-break { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; }
.results .qr-break span { background: rgba(255,255,255,0.1); border-radius: 999px; padding: 3px 10px; font-size: 13px; }
.chip.qreview { background: #7a4fb5; }
@media (max-width: 520px) { .quiz-actions .btn { flex: 1 1 auto; text-align: center; } }
'''

JS = r'''(function () {
  var node = document.getElementById("qr-data");
  if (!node) return;
  var data = JSON.parse(node.textContent);
  var LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";
  var form = document.getElementById("quiz-form");
  var box = document.getElementById("qr-questions");
  var results = document.getElementById("results");
  var toolbar = document.getElementById("qr-toolbar");
  var missedBox = document.getElementById("qr-missed");
  var missedNote = document.getElementById("qr-missed-note");
  var current = [];
  var graded = false;
  var lastIds = [];

  function shuffle(a) {
    a = a.slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }

  // Draw n questions, spread across the covered chapters (round robin), no repeats.
  function draw() {
    var groups = data.chapters.map(function (ch) {
      return shuffle(data.questions.filter(function (q) { return q.ch === ch; }));
    });
    var picked = [], guard = 0;
    while (picked.length < data.n && guard++ < 1000) {
      var moved = false;
      for (var g = 0; g < groups.length && picked.length < data.n; g++) {
        if (groups[g].length) { picked.push(groups[g].pop()); moved = true; }
      }
      if (!moved) break;
    }
    return shuffle(picked);
  }

  function hasLetter(opt) { return /^\s*[A-Ea-e][.)]\s/.test(opt); }

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }

  function render() {
    box.innerHTML = "";
    current.forEach(function (q, i) {
      var card = el("article", "q-card");
      card.id = "q-" + i;
      var num = el("div", "q-num", "Question " + (i + 1));
      num.appendChild(el("span", "qr-ch", "Chapter " + q.ch));
      card.appendChild(num);
      card.appendChild(el("h2", null, q.p));
      if (q.k === "multiple_select") card.appendChild(el("p", "q-hint sata", "Select all that apply."));
      if (q.k === "short_answer") {
        var ta = document.createElement("textarea");
        ta.className = "short-answer"; ta.name = "q" + i; ta.rows = 3; ta.placeholder = "Write your answer";
        card.appendChild(ta);
      } else {
        q.o.forEach(function (opt, j) {
          var lab = el("label", "opt");
          lab.setAttribute("data-index", String(j));
          var inp = document.createElement("input");
          inp.type = q.k === "multiple_select" ? "checkbox" : "radio";
          inp.name = "q" + i; inp.value = String(j);
          lab.appendChild(inp);
          lab.appendChild(el("span", null, hasLetter(opt) ? opt : LETTERS[j] + ". " + opt));
          card.appendChild(lab);
        });
      }
      box.appendChild(card);
    });
  }

  function start() {
    var tries = 0, picked;
    do { picked = draw(); tries++; } while (tries < 8 && sameSet(picked, lastIds));
    current = picked;
    lastIds = picked.map(function (q) { return q.id; });
    graded = false;
    render();
    results.hidden = true; results.innerHTML = "";
    toolbar.hidden = true;
    missedBox.checked = false;
    applyMissed();
    document.getElementById("qr-submit").disabled = false;
  }
  function sameSet(picked, ids) {
    if (!ids.length || picked.length !== ids.length) return false;
    var s = {}; ids.forEach(function (i) { s[i] = 1; });
    return picked.every(function (q) { return s[q.id]; });
  }

  function chosen(i) {
    return Array.prototype.slice.call(form.querySelectorAll("input[name='q" + i + "']:checked"))
      .map(function (e) { return Number(e.value); }).sort(function (a, b) { return a - b; });
  }
  function eq(a, b) {
    if (a.length !== b.length) return false;
    for (var i = 0; i < a.length; i++) if (a[i] !== b[i]) return false;
    return true;
  }
  function normText(s) {
    return String(s || "").toLowerCase().normalize("NFKD").replace(/[^a-z0-9\s+]+/g, " ").replace(/\s+/g, " ").trim();
  }
  function letters(q, idx) {
    return idx.map(function (j) { return LETTERS[j] + ". " + q.o[j]; }).join("; ");
  }

  function line(label, value) {
    var p = el("p", "qr-line");
    p.appendChild(el("strong", null, label + " "));
    p.appendChild(document.createTextNode(value));
    return p;
  }

  function grade() {
    var correct = 0, answered = 0;
    var byCh = {};
    current.forEach(function (q, i) {
      var card = document.getElementById("q-" + i);
      card.classList.remove("correct", "incorrect");
      Array.prototype.forEach.call(card.querySelectorAll(".opt"), function (o) { o.classList.remove("is-correct", "is-chosen-wrong"); });
      var old = card.querySelector(".q-feedback"); if (old) old.remove();
      var ok, yours;
      if (q.k === "short_answer") {
        var ta = form.querySelector("textarea[name='q" + i + "']");
        var val = ta ? ta.value.trim() : "";
        if (val) answered++;
        var t = normText(val);
        ok = !!t && (q.kw || []).some(function (kw) { return t.indexOf(normText(kw)) !== -1; });
        yours = val || "(no answer)";
        var fb = feedback(ok, yours, (q.kw && q.kw.length ? q.kw[0].charAt(0).toUpperCase() + q.kw[0].slice(1) : ""), q);
        card.appendChild(fb);
      } else {
        var sel = chosen(i);
        if (sel.length) answered++;
        ok = sel.length > 0 && eq(sel, q.c.slice().sort(function (a, b) { return a - b; }));
        q.c.forEach(function (j) { var o = card.querySelector('.opt[data-index="' + j + '"]'); if (o) o.classList.add("is-correct"); });
        sel.forEach(function (j) { if (q.c.indexOf(j) === -1) { var o = card.querySelector('.opt[data-index="' + j + '"]'); if (o) o.classList.add("is-chosen-wrong"); } });
        yours = sel.length ? letters(q, sel) : "(no answer)";
        card.appendChild(feedback(ok, yours, letters(q, q.c), q));
      }
      card.classList.add(ok ? "correct" : "incorrect");
      card.setAttribute("data-ok", ok ? "1" : "0");
      if (ok) correct++;
      byCh[q.ch] = byCh[q.ch] || { ok: 0, n: 0 };
      byCh[q.ch].n++; if (ok) byCh[q.ch].ok++;
      Array.prototype.forEach.call(card.querySelectorAll("input, textarea"), function (e) { e.disabled = true; });
    });
    graded = true;
    var n = current.length;
    var pct = n ? Math.round((correct / n) * 100) : 0;
    var h = "<h2>Results</h2><div class=\"score\">" + correct + " / " + n + "</div>";
    h += "<p>" + pct + "% — you answered " + answered + " of " + n + " questions.</p>";
    h += "<p>Scored from verified answers and the Gould test-bank answer keys (not the instructor’s key).</p>";
    var br = data.chapters.filter(function (c) { return byCh[c]; }).map(function (c) {
      return "<span>Chapter " + c + ": " + byCh[c].ok + " / " + byCh[c].n + "</span>";
    }).join("");
    if (br) h += "<div class=\"qr-break\">" + br + "</div>";
    results.innerHTML = h;
    results.hidden = false;
    toolbar.hidden = false;
    applyMissed();
    results.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function rationaleFigure(im) {
    var fig = document.createElement("figure");
    fig.className = "q-fig";
    var img = document.createElement("img");
    img.src = "../" + im.f; img.alt = im.t; img.loading = "lazy"; img.width = im.w; img.height = im.h;
    fig.appendChild(img);
    var cap = document.createElement("figcaption");
    function link(text, href) { var a = document.createElement("a"); a.href = href; a.target = "_blank"; a.rel = "noopener"; a.textContent = text; return a; }
    cap.appendChild(document.createTextNode("Image: \u201c" + im.t + "\u201d by " + im.a + ", "));
    cap.appendChild(link(im.l, im.lu));
    cap.appendChild(document.createTextNode(", via "));
    cap.appendChild(link("Wikimedia Commons", im.s));
    cap.appendChild(document.createTextNode(". " + im.m + " "));
    cap.appendChild(link("All image credits", "../credits/index.html"));
    fig.appendChild(cap);
    return fig;
  }

  function feedback(ok, yours, correctText, q) {
    var fb = el("div", "q-feedback " + (ok ? "ok" : "bad"));
    fb.appendChild(el("div", null, ok ? "Correct" : "Incorrect"));
    fb.appendChild(line("Your answer:", yours));
    fb.appendChild(line("Correct answer:", correctText));
    if (q.r) {
      var why = el("p", "why");
      why.appendChild(el("strong", null, "Rationale: "));
      why.appendChild(document.createTextNode(q.r));
      fb.appendChild(why);
    }
    if (q.im) fb.appendChild(rationaleFigure(q.im));
    return fb;
  }

  function applyMissed() {
    var only = missedBox.checked && graded;
    var missed = 0;
    Array.prototype.forEach.call(box.querySelectorAll(".q-card"), function (c) {
      var ok = c.getAttribute("data-ok") === "1";
      if (!ok) missed++;
      c.classList.toggle("is-filtered", only && ok);
    });
    missedNote.textContent = graded ? (missed ? missed + " missed" : "No missed questions — perfect score!") : "";
  }

  form.addEventListener("submit", function (e) { e.preventDefault(); if (!graded) grade(); });
  document.getElementById("qr-retake").addEventListener("click", function () {
    start();
    window.scrollTo({ top: 0, behavior: "smooth" });
  });
  missedBox.addEventListener("change", applyMissed);
  start();
  window.__QR__ = { get current() { return current; }, start: start };
})();
'''

def patch_home(qzs, pools):
    f = SITE / "index.html"; t = f.read_text(encoding="utf-8"); added = 0
    for qz in qzs:
        href = f'quiz-reviews/{qz["slug"]}.html'
        if href in t: continue
        item = (f'<li><a class="resource" href="{href}"><span class="chip qreview">Quiz review</span>'
                f'<span>Week {qz["week"]} Quiz Review (covers Week {qz["covers"]})'
                f'<small class="guide-meta">{N_QUESTIONS} random questions on last week’s material · pool of {len(pools[qz["week"]])}</small></span></a></li>')
        # locate the week card whose heading is "Week N"
        m = re.search(rf'<h2>Week {qz["week"]}</h2>', t)
        if not m: print("  WARN no card for week", qz["week"]); continue
        end = t.find("</article>", m.end())
        ul_end = t.rfind("</ul>", m.end(), end)
        if ul_end == -1:
            # card with no resource list (none expected)
            t = t[:end] + f'<ul class="resource-list">{item}</ul>' + t[end:]
        else:
            t = t[:ul_end] + item + t[ul_end:]
        added += 1
    f.write_text(t, encoding="utf-8"); return added

def patch_practice_index(qzs, pools):
    f = SITE / "practice" / "index.html"; t = f.read_text(encoding="utf-8")
    if 'id="quiz-reviews"' in t: return False
    cards = []
    for qz in qzs:
        cards.append(f'''<a class="test-card" href="../quiz-reviews/{qz["slug"]}.html">
  <span class="ch-badge">Taken in Week {qz["week"]}</span>
  <h2>Week {qz["week"]} Quiz Review (covers Week {qz["covers"]})</h2>
  <p>The Week {qz["week"]} quiz is on last week’s material: <strong>Week {qz["covers"]}</strong>, {esc(chapters_text(qz["chapters"]))}.</p>
  <p>{N_QUESTIONS} random questions per quiz · pool of {len(pools[qz["week"]])}</p>
</a>''')
    sec = f'''
    <section id="quiz-reviews" class="qr-section">
    <div class="page-head" style="margin-top:36px">
      <h2 style="font-family:var(--serif);font-size:1.7rem;margin:0 0 8px">Weekly quiz reviews</h2>
      <p>A {N_QUESTIONS}-question quiz each week on the previous week’s material. Each quiz review draws {N_QUESTIONS} random questions from that week’s pool. <a href="../quiz-reviews/index.html">Open the Quiz Reviews page</a>.</p>
    </div>
    <div class="card-grid">
{"".join(cards)}
    </div>
    </section>
'''
    i = t.rfind("</main>")
    t = t[:i] + sec + "  " + t[i:]
    if "quiz-reviews.css" not in t:
        t = t.replace('<link rel="stylesheet" href="../css/styles.css">', '<link rel="stylesheet" href="../css/styles.css">\n  <link rel="stylesheet" href="../css/quiz-reviews.css">', 1)
    f.write_text(t, encoding="utf-8"); return True

def main():
    pool = load_pool()
    qzs = quizzes()
    pools = {qz["week"]: [q for q in pool if q["chapter"] in qz["chapters"]] for qz in qzs}
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.html"): old.unlink()
    for qz in qzs:
        (OUT / f'{qz["slug"]}.html').write_text(quiz_page(qz, pools[qz["week"]]), encoding="utf-8")
    (OUT / "index.html").write_text(index_page(qzs, pools), encoding="utf-8")
    (SITE / "css" / "quiz-reviews.css").write_text(CSS, encoding="utf-8")
    (SITE / "js" / "quiz-reviews.js").write_text(JS, encoding="utf-8")
    # chip style shared site-wide
    sc = SITE / "css" / "styles.css"; s = sc.read_text(encoding="utf-8")
    if ".chip.qreview" not in s:
        sc.write_text(s + "\n.chip.qreview { background: #7a4fb5; }\n", encoding="utf-8")
    CSS2 = CSS.replace(".chip.qreview { background: #7a4fb5; }\n", "")
    (SITE / "css" / "quiz-reviews.css").write_text(CSS2, encoding="utf-8")
    h = patch_home(qzs, pools); p = patch_practice_index(qzs, pools)
    print(f"quiz reviews: {len(qzs)}; home links added: {h}; practice index section added: {p}")
    for qz in qzs:
        by = {}
        for q in pools[qz["week"]]: by[q["chapter"]] = by.get(q["chapter"], 0) + 1
        print(f'  Week {qz["week"]} quiz review covers Week {qz["covers"]} {qz["chapters"]}: pool {len(pools[qz["week"]])} {by}')

if __name__ == "__main__":
    main()
