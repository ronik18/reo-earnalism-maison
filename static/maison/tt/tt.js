/* Thread and Tongues shell, below 900px: the Menu button, and focused fields kept clear of the tab bar. No dependency on room.js or app.js.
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
  var close = function (event) { var menu = event.matches && parts(); if (menu) set(menu, false); };
  if (wide.addEventListener) wide.addEventListener("change", close); else wide.addListener(close);
})();
