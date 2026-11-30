// Dash loads every .js file in assets/ automatically.
// The home hero's photos 2-5 only get their image once the hero has the "ready" class
// (see .hero-slides.ready in style.css), so photo 1 downloads first and the page shows fast.
// Dash draws pages after this script runs, and redraws the hero when you navigate back home,
// so watch the page for a hero that isn't ready yet.
(function () {
  function markReady() {
    document.querySelectorAll(".hero-slides:not(.ready)").forEach(function (el) {
      setTimeout(function () { el.classList.add("ready"); }, 800);
    });
  }
  new MutationObserver(markReady).observe(document.documentElement, { childList: true, subtree: true });
  markReady();
})();
