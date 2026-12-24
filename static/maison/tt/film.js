/* The film on the Learn page (templates/web/tt/includes/film.html). Nothing is asked of YouTube until Play is pressed.
   Listens on the document, so it also works after the client's page changes put the page in place. */
(function () {
  "use strict";
  document.addEventListener("click", function (event) {
    var button = event.target.closest("[data-film-play]");
    if (!button) return;
    var screen = button.closest("[data-film-id]");
    var frame = document.createElement("iframe");
    // Before the address: YouTube's player refuses to play (error 153) when it is told no referrer.
    frame.referrerPolicy = "strict-origin-when-cross-origin";
    frame.allow = "autoplay; encrypted-media; picture-in-picture";
    frame.allowFullscreen = true;
    frame.title = screen.getAttribute("data-film-title");
    frame.src = "https://www.youtube-nocookie.com/embed/" + encodeURIComponent(screen.getAttribute("data-film-id")) + "?autoplay=1&playsinline=1&rel=0";
    screen.replaceChildren(frame);
    frame.focus();
  });
})();
