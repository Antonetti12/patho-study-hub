(function () {
  const cfg = window.SITE_CONFIG || {};
  const title = cfg.title || "Pathophysiology Study Hub";

  document.querySelectorAll("[data-site-title]").forEach(function (el) {
    el.textContent = title;
  });

  const owner = (cfg.ownerName || "").trim();
  document.querySelectorAll("[data-owner]").forEach(function (el) {
    if (owner) {
      el.textContent = owner;
      el.classList.add("is-on");
      el.hidden = false;
    } else {
      el.textContent = "";
      el.hidden = true;
    }
  });

  if (document.title && document.title.indexOf("{{SITE_TITLE}}") !== -1) {
    document.title = document.title.replace("{{SITE_TITLE}}", title);
  } else if (document.title && document.title.indexOf(title) === -1 && document.body && document.body.dataset.pageTitle) {
    document.title = document.body.dataset.pageTitle + " · " + title;
  }

  const path = (location.pathname || "").replace(/\\/g, "/");
  document.querySelectorAll(".nav a[data-nav]").forEach(function (a) {
    const key = a.getAttribute("data-nav");
    const map = {
      home: /(?:^|\/)(index\.html)?$/.test(path) && path.indexOf("/powerpoints") === -1 && path.indexOf("/practice") === -1 && path.indexOf("/docs") === -1 && path.indexOf("/videos") === -1 && path.indexOf("/review-guides") === -1 && path.indexOf("/downloads") === -1 && path.indexOf("/concept-maps") === -1,
      powerpoints: path.indexOf("/powerpoints") !== -1,
      practice: path.indexOf("/practice") !== -1 || path.indexOf("/quiz-reviews") !== -1,
      docs: path.indexOf("/docs") !== -1,
      videos: path.indexOf("/videos") !== -1,
      guides: path.indexOf("/review-guides") !== -1,
      downloads: path.indexOf("/downloads") !== -1,
      maps: path.indexOf("/concept-maps") !== -1
    };
    if (map[key]) a.setAttribute("aria-current", "page");
  });

  const toggle = document.querySelector(".nav-toggle");
  const nav = document.querySelector(".nav");
  if (toggle && nav) {
    toggle.addEventListener("click", function () {
      const open = nav.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });
  }

  const year = document.querySelector("[data-year]");
  if (year) year.textContent = String(new Date().getFullYear());

  const search = document.querySelector("#site-search");
  if (search) {
    const cards = Array.from(document.querySelectorAll("[data-search]"));
    const count = document.querySelector(".search-count");
    const empty = document.querySelector(".empty-search");
    function apply() {
      const q = search.value.trim().toLowerCase();
      let shown = 0;
      cards.forEach(function (card) {
        const hay = (card.getAttribute("data-search") || card.textContent || "").toLowerCase();
        const ok = !q || hay.indexOf(q) !== -1;
        card.classList.toggle("is-hidden", !ok);
        if (ok) shown += 1;
      });
      if (count) count.textContent = q ? shown + " shown" : "";
      if (empty) empty.classList.toggle("show", shown === 0);
    }
    search.addEventListener("input", apply);
    apply();
  }
})();

/* image-credits footer link */
(function () {
  var cs = document.currentScript, root = "";
  if (cs && cs.src) root = cs.src.replace(/js\/common\.js.*$/, "");
  var inner = document.querySelector(".site-footer .footer-inner");
  if (!inner || inner.querySelector(".footer-credits")) return;
  var d = document.createElement("div");
  d.className = "footer-credits";
  d.innerHTML = '<a href="' + root + 'credits/index.html">Image credits</a>';
  inner.appendChild(d);
})();

/* ==== EN / 中文 language toggle (sync_lang_toggle.py) ==== */
(function () {
  if (window.__langToggle) return; window.__langToggle = true;
  var EN = { hf: "/healthcare-foundations-hub/", patho: "/patho-study-hub/" };
  var ZH = { hf: "/study-hub-zh/hf/", patho: "/study-hub-zh/patho/" };
  var LOCAL = { hf: "/hf_site/", patho: "/patho_site/" };
  var LOCAL_ZH = { hf: "/zh_site/hf/", patho: "/zh_site/patho/" };
  function site() {
    var p = location.pathname;
    var list = [
      [ZH.hf, "hf", "zh"], [ZH.patho, "patho", "zh"],
      [EN.hf, "hf", "en"], [EN.patho, "patho", "en"],
      [LOCAL_ZH.hf, "hf", "zh"], [LOCAL_ZH.patho, "patho", "zh"],
      [LOCAL.hf, "hf", "en"], [LOCAL.patho, "patho", "en"]
    ];
    for (var i = 0; i < list.length; i++) {
      var at = p.indexOf(list[i][0]);
      if (at !== -1) return { prefix: p.slice(0, at), rest: p.slice(at + list[i][0].length), course: list[i][1], lang: list[i][2] };
    }
    // Served from the site folder itself (e.g. a local preview server)
    var cs = document.querySelector('script[src*="js/common.js"]');
    var zh = (document.documentElement.lang || "").toLowerCase().indexOf("zh") === 0;
    var course = /healthcare-foundations|护理学基础/.test(document.title) ? "hf" : "patho";
    var pre = "";
    if (cs) { var m = cs.getAttribute("src").match(/^(.*?)js\/common\.js/); pre = m ? m[1] : ""; }
    var rest = p.replace(/^.*\//, "");
    if (pre === "../") rest = p.split("/").slice(-2).join("/");
    return { rest: rest, course: course, lang: zh ? "zh" : "en", absoluteOnly: true };
  }
  function run() {
    var s = site();
    var rest = s.rest;
    if (/(^|\/)404\.html$/.test(rest)) rest = rest.replace(/404\.html$/, "");
    var zh = s.lang === "zh";
    var base = zh ? "https://antonetti12.github.io" + EN[s.course] : "https://antonetti12.github.io" + ZH[s.course];
    var href = base + rest + location.search + location.hash;
    var head = document.querySelector(".site-header .header-inner");
    if (head && !head.querySelector(".lang-switch")) {
      var a = document.createElement("a");
      a.className = "lang-switch";
      a.href = href;
      a.hreflang = zh ? "en" : "zh-CN";
      a.lang = zh ? "en" : "zh-CN";
      a.textContent = zh ? "English" : "中文";
      a.title = zh ? "View this page in English" : "查看本页的中文版 (View this page in Chinese)";
      a.setAttribute("aria-label", a.title);
      var menu = head.querySelector(".nav-toggle");
      head.insertBefore(a, menu || head.querySelector(".nav"));
    }
    var foot = document.querySelector(".site-footer .footer-inner");
    if (!foot && !document.querySelector(".all-hubs-bar")) {
      var bar = document.createElement("div");
      bar.className = "all-hubs-bar";
      document.body.appendChild(bar);
      foot = bar;
    }
    if (foot && !foot.querySelector(".all-hubs")) {
      var d = document.createElement("div");
      d.className = "all-hubs";
      var h = document.createElement("a");
      h.href = "https://antonetti12.github.io/";
      h.textContent = zh ? "总中心 · All Hubs" : "All Hubs";
      d.appendChild(h);
      foot.appendChild(d);
    }
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", run); else run();
})();
/* ==== end EN / 中文 language toggle ==== */
