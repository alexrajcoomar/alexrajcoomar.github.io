/* ---- the way back. A reader who opens a piece from a scene should be able to
   return to that scene, not to the top of the page. The press leaves a note of
   the scene for the page it opens, and only that page reads it: hire_end() in
   build/build_site.py names the scene on its link back. ---- */
(function () {
  "use strict";
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest(".exhibits a[href]"), sec = a && a.closest("section[id]");
    if (!sec) return;
    var own = sec.getAttribute("data-role") || (sec.previousElementSibling && sec.previousElementSibling.getAttribute("data-role"));
    try { sessionStorage.setItem("from", JSON.stringify({ role: own, at: sec.id, to: a.pathname.split("/").pop() })); } catch (x) {}
  });
})();
