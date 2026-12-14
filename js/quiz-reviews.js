(function () {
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
