/* Thread and Tongues shell: the follow strip steps aside; below 900px, the Menu button and focused fields kept clear of the tab bar. No dependency on room.js or app.js.
   Listens on the document, because the client's page changes replace the header while audio keeps playing. */
(function () {
  "use strict";
  var wide = window.matchMedia("(min-width:900px)");
  function parts() {
    var button = document.querySelector(".tt-menu-btn");
    var nav = document.getElementById("tt-nav");
    return button && nav && { button: button, nav: nav, open: button.getAttribute("aria-expanded") === "true" };
  }
  function set(menu, open) {
    menu.nav.classList.toggle("open", open);
    menu.button.setAttribute("aria-expanded", String(open));
  }
  document.addEventListener("click", function (event) {
    var menu = parts();
    if (!menu) return;
    if (menu.button.contains(event.target)) {
      set(menu, !menu.open);
      // A keyboard user is moved onto the links.
      if (!menu.open && event.detail === 0) menu.nav.querySelector("a").focus();
    } else if (!menu.nav.contains(event.target) || event.target.closest("a")) set(menu, false);
  });
  document.addEventListener("keydown", function (event) {
    var menu = event.key === "Escape" && parts();
    if (!menu || !menu.open) return;
    event.preventDefault();
    var inside = menu.nav.contains(document.activeElement) || document.activeElement === menu.button;
    set(menu, false);
    if (inside) menu.button.focus();
  });
  // On the member's own pages and the account forms: when the text cursor lies across the bottom edge of the window, the browser scrolls only far
  // enough to show the cursor, and the field stays under the tab bar. Ask again; a field already in view, counting the scroll
  // margins tt.css gives a focused element (the strip above, the tab bar below), does not move.
  document.addEventListener("focusin", function (event) {
    var field = event.target;
    if (wide.matches || !field.matches(".tt-ac input,.tt-ac textarea,.tt-au input")) return;
    requestAnimationFrame(function () {
      if (field === document.activeElement) field.scrollIntoView({ block: "nearest" });
    });
  });
  // The strip steps aside while all six of its links can be seen further down, in the home page's follow section or the
  // footer: each wholly inside the window and above the tab bar and the mini player. Never before its own row has scrolled
  // off, which would leave an empty band, nor while the keyboard is in it.
  var queued = false;
  function lowerEdge() {
    return Array.prototype.reduce.call(document.querySelectorAll(".tt-tabs,#persistent-media"), function (edge, bar) {
      var box = bar.getBoundingClientRect();
      // The mini player is fixed or sticky; the full player of the audio page stands in the page's flow and covers nothing.
      return box.height > 0 && window.getComputedStyle(bar).position !== "static" ? Math.min(edge, box.top) : edge;
    }, window.innerHeight);
  }
  function allSeen(selector, edge) {
    var links = document.querySelectorAll(selector);
    return links.length > 0 && Array.prototype.every.call(links, function (link) {
      var box = link.getBoundingClientRect();
      return box.height > 0 && box.top >= 0 && box.bottom <= edge + 1;
    });
  }
  function place() {
    queued = false;
    var strip = document.querySelector(".tt-strip");
    if (!strip) return;
    var edge = lowerEdge();
    strip.classList.toggle("is-away", window.scrollY >= strip.offsetHeight && !strip.querySelector(":focus-visible") &&
      (allSeen('#tt-follow a[target="_blank"]', edge) || allSeen('.tt-foot a[target="_blank"]', edge)));
  }
  function later() { if (!queued) { queued = true; requestAnimationFrame(place); } }
  window.addEventListener("scroll", later, { passive: true });
  window.addEventListener("resize", later);
  window.addEventListener("maison:navigated", later);
  // The player opens, grows and closes without the page moving.
  var dock = document.getElementById("persistent-media");
  if (dock && window.ResizeObserver) new ResizeObserver(later).observe(dock);
  later();
  var close = function (event) { var menu = event.matches && parts(); if (menu) set(menu, false); };
  if (wide.addEventListener) wide.addEventListener("change", close); else wide.addListener(close);
})();
