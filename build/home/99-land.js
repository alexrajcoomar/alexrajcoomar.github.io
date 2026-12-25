/* ---- landing. An address that names a scene is followed before the drawings
   above it have taken their height, so the scene slid away as they did, by
   most of a phone's window. The page lands again, at once and without a glide,
   while those heights settle, and stops the moment the reader does anything.
   Each landing is told to the hand, so the drawing the address names, and
   those above it, are at their answer. Going back or reloading keeps the
   browser's own place, and the hand sees that jump for itself. ---- */
(function () {
  "use strict";
  var el = location.hash && document.getElementById(location.hash.slice(1)), nav = performance.getEntriesByType && performance.getEntriesByType("navigation")[0];
  if (!el || !el.closest(".exhibits") || (nav && nav.type !== "navigate") || !("ResizeObserver" in window)) return;
  var own = ["wheel", "touchstart", "pointerdown", "keydown"], see = new ResizeObserver(land);
  function land() { if (window.hand) hand.leap(el); el.scrollIntoView({ behavior: "instant" }); }
  function stop() { see.disconnect(); own.forEach(function (n) { removeEventListener(n, stop, true); }); }
  own.forEach(function (n) { addEventListener(n, stop, { capture: true, passive: true }); });
  see.observe(el.closest(".exhibits"));
  setTimeout(stop, 3000);
})();
