/* ---- the way back. A reader who opens a piece from a scene should be able to
   return to that scene, not to the top of the page. The press leaves a note of
   the scene for the page it opens, and only that page reads it: hire_end() in
   build/build_site.py names the scene on its link back. A drawing that stands in
   the piece as well sends along how the reader has set it. ---- */
(function () {
  "use strict";
  var gone = null;
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest(".exhibits a[href]"), sec = a && a.closest("section[id]");
    if (!sec) return;
    var own = sec.getAttribute("data-role") || (sec.previousElementSibling && sec.previousElementSibling.getAttribute("data-role"));
    try { sessionStorage.setItem("from", JSON.stringify({ role: own, at: sec.id, to: a.pathname.split("/").pop(), set: sec.leave && sec.leave() })); } catch (x) {}
    gone = sec.leave && a.pathname.split("/").pop() === sec.getAttribute("data-url") ? sec : null;
  });
  /* and the drawing goes along. The note says where two of its points stood in
     the window; the piece starts its own from there, so what is seen is one
     drawing that goes from its place here to its place there */
  function pic(sec) { return sec.querySelector(".wood,.rl-stage,.ps"); }
  addEventListener("pageswap", function (e) { if (e.viewTransition && gone) window.travel.names(pic(gone), gone.querySelector(".scene"), "gone", "said"); });
  addEventListener("pageshow", function (e) { if (e.persisted && gone) window.travel.names(pic(gone), gone.querySelector(".scene"), "", ""); gone = null; });
  /* and it comes back with the reader who goes back, if it still stands here */
  addEventListener("pagereveal", function (e) {
    var b = null, sec, d;
    try { b = JSON.parse(sessionStorage.getItem("back") || "null"); sessionStorage.removeItem("back"); } catch (x) {}
    sec = b && document.getElementById(b.at); d = sec && pic(sec);
    if (!e.viewTransition || !d || !sec.marks || (d.className === "wood" && !sec.classList.contains("wooded"))) return;
    window.travel.names(d, sec.querySelector(".scene"), "", "");
    window.travel(e, d, sec.marks(), b.marks, sec.querySelector(".scene"));
  });
})();
