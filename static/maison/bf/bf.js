/* B+F shell: the Menu button below 1200px. No dependency on room.js or app.js. */
(function () {
  "use strict";
  var button = document.querySelector(".bf-menu-btn");
  var nav = button && document.getElementById(button.getAttribute("aria-controls"));
  if (!nav) return;
  var wide = window.matchMedia("(min-width:1200px)");
  function set(open, returnFocus) {
    nav.classList.toggle("open", open);
    button.setAttribute("aria-expanded", String(open));
    if (!open && returnFocus) button.focus();
  }
  button.addEventListener("click", function (event) {
    var open = button.getAttribute("aria-expanded") !== "true";
    set(open, false);
    // The links come before the button in the page, so a keyboard user is moved onto them.
    if (open && event.detail === 0) nav.querySelector("a").focus();
  });
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && button.getAttribute("aria-expanded") === "true") {
      event.preventDefault();
      set(false, nav.contains(document.activeElement) || document.activeElement === button);
    }
  });
  document.addEventListener("click", function (event) {
    if (!nav.contains(event.target) && !button.contains(event.target)) set(false, false);
  });
  nav.addEventListener("click", function (event) { if (event.target.closest("a")) set(false, false); });
  var close = function (event) { if (event.matches) set(false, false); };
  if (wide.addEventListener) wide.addEventListener("change", close); else wide.addListener(close);
})();
