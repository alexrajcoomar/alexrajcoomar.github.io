/* ---- one drawing, two places. What Home draws of a claim stands in that
   claim's paper too (build/opened.py). When the reader goes from one page to
   the other it is seen to go: it sets out from where it stood in the window a
   moment ago. The page that is left says where two of its points were; this
   lays the drawing that is here over them, and lets it go to its place. ---- */
window.travel = function (e, d, is, was, words) {
  "use strict";
  var b = d && d.getBoundingClientRect(), root = document.documentElement;
  if (!b || !is || !was || b.bottom <= 0 || b.top >= innerHeight) return false;
  var x = (was[2] - was[0]) / (is[2] - is[0]), y = (was[3] - was[1]) / (is[3] - is[1]);
  if (!(x > 0.4 && x < 2.5 && y > 0.4 && y < 2.5)) return false;
  root.style.setProperty("--from", "matrix(" + [x, 0, 0, y, x * (b.left - is[0]) + was[0] - b.left, y * (b.top - is[1]) + was[1] - b.top].map(function (v) { return v.toFixed(5); }).join() + ")");
  root.classList.toggle("by-wood", d.classList.contains("wood"));
  window.travel.names(d, words, "scene", "says");
  e.viewTransition.finished.then(function () { window.travel.names(d, words, "", ""); root.style.removeProperty("--from"); root.classList.remove("by-wood"); });
  return true;
};
window.travel.names = function (d, words, pic, said) {
  if (d) d.style.viewTransitionName = pic;
  if (words) words.style.viewTransitionName = said;
};
