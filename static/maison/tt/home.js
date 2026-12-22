/* Home from 900px up: two pages of features and a shelf to turn through. Without this file both stay sideways rows.
   Positions are data-off and data-page; home.css has a rule for each. */
(function () {
  "use strict";
  var wide = window.matchMedia("(min-width:900px)");
  function all(root, selector) { return Array.prototype.slice.call(root.querySelectorAll(selector)); }
  function show(nodes, on) { nodes.forEach(function (node) { node.hidden = !on; }); }

  function features(root) {
    var line = root.querySelector(".tt-line"), row = line.firstElementChild, cards = all(row, "li");
    var turns = all(root, "[data-tt-turn]"), knots = all(root, "[data-tt-page]"), label = root.querySelector("[aria-live]");
    function go(page) {
      line.setAttribute("data-page", page);
      cards.forEach(function (card, i) { card.inert = i >> 2 !== page; });
      knots.forEach(function (knot) { knot.setAttribute("aria-pressed", String(+knot.getAttribute("data-tt-page") === page)); });
      label.textContent = label.getAttribute("data-page-" + (page + 1));
    }
    root.addEventListener("click", function (event) {
      var button = event.target.closest("[data-tt-turn],[data-tt-page]");
      if (button) go(+(button.getAttribute("data-tt-turn") || button.getAttribute("data-tt-page")));
    });
    return function (on) {
      show(turns.concat(all(root, "[data-tt-controls]")), on);
      line.classList.toggle("is-paged", on);
      row.scrollLeft = 0;
      if (on) { row.removeAttribute("tabindex"); go(0); }
      else { row.tabIndex = 0; line.removeAttribute("data-page"); cards.forEach(function (card) { card.inert = false; }); }
    };
  }

  function shelf(root) {
    var row = root.querySelector(".tt-row"), detail = root.querySelector("[data-tt-detail]");
    if (!row || !detail) return null;
    var items = all(row, "li"), n = items.length, now = (n - 1) >> 1, on = false;
    var say = detail.querySelector("[data-tt-say]"), open = detail.querySelector("[data-tt-open]"), listen = detail.querySelector("[data-tt-listen]");
    var first = { href: open.href, label: open.textContent };
    function go(index) {
      now = (index + n) % n;
      items.forEach(function (item, i) {
        var off = (i - now + n) % n;
        if (off > n / 2) off -= n;
        item.setAttribute("data-off", Math.abs(off) > 3 ? "out" : off);
      });
      var link = items[now].firstElementChild, data = link.dataset, sample = link.href.indexOf(open.dataset.first) > 0;
      all(say, "[data-say]").forEach(function (node) {
        var key = node.dataset.say;
        node.textContent = data[key];
        node.lang = key === "kicker" ? "en" : key === "author" ? data.authorLang : data.lang;
      });
      open.href = sample ? first.href : link.href;
      open.textContent = sample ? first.label : open.dataset.label;
      if (listen) listen.hidden = !sample;
    }
    root.addEventListener("click", function (event) {
      var step = event.target.closest("[data-tt-step]"), item = event.target.closest(".tt-row>li");
      if (step) go(now + +step.getAttribute("data-tt-step"));
      else if (on && item && items.indexOf(item) !== now && !(event.ctrlKey || event.metaKey || event.shiftKey)) {
        event.preventDefault();
        go(items.indexOf(item));
      }
    });
    return function (wideNow) {
      on = wideNow;
      row.classList.toggle("is-flow", on);
      row.scrollLeft = 0;
      show([say], on);
      show(all(detail, "[data-tt-step]"), on && n > 1);
      if (on) { row.removeAttribute("tabindex"); go(now); }
      else { row.tabIndex = 0; go(0); items.forEach(function (item) { item.removeAttribute("data-off"); }); now = (n - 1) >> 1; }
    };
  }

  var parts = [];
  function sync() { parts.forEach(function (part) { if (part) part(wide.matches); }); }
  function start() {
    var a = document.getElementById("tt-features"), b = document.getElementById("tt-shelf");
    parts = [a && features(a), b && shelf(b)];
    sync();
  }
  start();
  window.addEventListener("maison:navigated", start);
  wide.addEventListener("change", sync);
})();
