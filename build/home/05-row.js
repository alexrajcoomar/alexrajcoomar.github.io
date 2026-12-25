/* ------------------- on a phone, Home's first row stays -------------------
   The exhibits run for many screens, and a reader convinced halfway down
   wants the resume. Once the header has scrolled away, its first row (the
   name, the controls, Resume) holds at the top; scrolled back, it is the
   whole header again. It is the same header, so nothing is said twice, and
   the page keeps the height the header had, so nothing under it moves. */
(function () {
  "use strict";
  var bar = document.querySelector("header.top"), home = document.querySelector(".home");
  if (!bar || !home || !window.matchMedia) return;
  var phone = matchMedia("(max-width:44rem)"), root = document.documentElement, on = false, h = tall();
  /* to the fraction of a pixel, or the page would shift by the rounding */
  function tall() { return bar.getBoundingClientRect().height; }
  function set() {
    var want = phone.matches && scrollY > h;
    if (want === on) return;
    on = want;
    document.body.style.paddingTop = on ? h + "px" : "";
    root.classList.toggle("toprow", on);
  }
  addEventListener("scroll", set, { passive: true });
  addEventListener("resize", function () { if (on && !phone.matches) set(); if (!on) { h = tall(); set(); } });
  set();
})();
