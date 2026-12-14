(function () {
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
