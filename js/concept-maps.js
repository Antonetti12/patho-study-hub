(function () {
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
