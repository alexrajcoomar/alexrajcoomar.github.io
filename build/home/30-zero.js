/* ---- the nought in the tax scene. The reader meets it whole, with the
   question and a table whose differences are still to be worked out. Scrolling
   parts it as it comes up the window, from the totals' $0.00 to the two errors
   standing open, and the table answers it: the differences come, the two that
   are wrong in the colour of their half, and on a wide screen a hairline runs from each to it, drawn
   as far as the nought is open. The amounts never change, only the distance.
   The slider, the nought and the blue words take it in hand. ---- */
(function () {
  "use strict";
  var fig = document.querySelector(".fig-zero"), pull = fig && fig.querySelector(".z-pull");
  if (!pull || !window.hand) return;
  var scene = fig.closest(".scene"), box = fig.querySelector(".z-box"), pic = box.querySelector("svg");
  var go = fig.querySelector(".z-go"), still = matchMedia("(prefers-reduced-motion:reduce)"), raf = 0, at = 100, geo = null;
  var cells = [scene.querySelector(".fig-rec .off:not(.neg) td:last-child"), scene.querySelector(".fig-rec .off.neg td:last-child")];
  fig.classList.add("z-live");

  /* the two leader lines, laid over the scene */
  var NS = "http://www.w3.org/2000/svg", lead = document.createElementNS(NS, "svg");
  lead.setAttribute("class", "z-lead"); lead.setAttribute("aria-hidden", "true"); lead.setAttribute("focusable", "false");
  var lines = ["z-l-over", "z-l-under"].map(function (c) {
    var p = document.createElementNS(NS, "path"), d = document.createElementNS(NS, "circle");
    p.setAttribute("class", c); p.setAttribute("pathLength", "1"); d.setAttribute("class", c); d.setAttribute("r", "0");
    lead.appendChild(p); lead.appendChild(d);
    return { p: p, d: d };
  });
  scene.appendChild(lead);
  /* its words: the difference while it is shut, the two errors once it is open
     by a third */
  function both(a, b) { return [].slice.call(a).concat([].slice.call(b)); }
  var shut = both(fig.querySelectorAll(".z-c"), scene.querySelectorAll(".ex-ask"));
  var apart = both(fig.querySelectorAll(".z-a,.z-b"), scene.querySelectorAll(".ex-ask + .ex-p,.fig-rec tbody td:last-child"));
  function shown(list, on) { list.forEach(function (e) { e.classList.add("word"); e.classList.toggle("off", !on); }); }

  /* where the rows and the nought stand, read once and again on a resize */
  function measure() {
    var s = scene.getBoundingClientRect(), b = pic.getBoundingClientRect();
    geo = null;
    if (!cells[0] || !cells[1]) return;
    var r = cells.map(function (c) { var q = c.getBoundingClientRect(); return [q.right - s.left, q.top + q.height / 2 - s.top]; });
    var k = b.width / 1000;
    /* only where the table stands beside the nought */
    if (r[0][0] + 16 < b.left - s.left) geo = { r: r, x: b.left - s.left + 141 * k, y: b.top - s.top, k: k };
  }
  function leaders(o) {
    lead.style.display = geo ? "" : "none";
    if (!geo) return;
    lines.forEach(function (l, i) {
      var from = geo.r[i], ty = geo.y + geo.k * (i ? 844 + 165 * o : 346 - 165 * o), x = from[0] + 6;
      var knee = x + Math.min(22, (geo.x - x) * 0.4);
      l.p.setAttribute("d", "M" + x.toFixed(1) + " " + from[1].toFixed(1) + "H" + knee.toFixed(1) + "L" + geo.x.toFixed(1) + " " + ty.toFixed(1));
      l.p.style.strokeDashoffset = (1 - o).toFixed(4);
      l.p.style.visibility = o > 0.004 ? "" : "hidden";
      l.d.setAttribute("cx", geo.x.toFixed(1)); l.d.setAttribute("cy", ty.toFixed(1));
      l.d.setAttribute("r", (2.8 * hand.part(o, 0.78, 0.96)).toFixed(2));
    });
  }
  function set(v) {
    at = Math.max(0, Math.min(100, v));
    pull.value = at;
    scene.style.setProperty("--o", (at / 100).toFixed(4));
    pull.setAttribute("aria-valuetext", at < 25 ? pull.dataset.shut : pull.dataset.open);
    if (go) go.textContent = at < 50 ? "Pull the zero apart." : "Close the zero.";
    shown(shut, at < 33); shown(apart, at >= 33);
    leaders(at / 100);
  }
  /* the nought stays whole until the question beside it and its $0.00 have been
     on screen for a while, parts at an even pace, and then stands open. The words under it change while
     they are still below the window */
  var way = hand.pace([[0.4, 0, 0], [0.7, 0.5, 1.9], [0.96, 1, 0]]);
  measure();
  pull.step = "any";
  var h = hand.follow(box, { whole: true, set: function (p) { set(100 * way(p)); } });
  function again() { measure(); leaders(at / 100); }
  if (window.ResizeObserver) new ResizeObserver(again).observe(scene); else addEventListener("resize", again);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(again);

  function hold() { h.hold(); cancelAnimationFrame(raf); }
  function travel(end) {
    var from = at, t0 = 0;
    hold();
    if (still.matches) { set(end); return; }
    raf = requestAnimationFrame(function step(now) {
      t0 = t0 || now;
      var u = Math.min(1, (now - t0) / 380);
      set(from + (end - from) * (1 - Math.pow(1 - u, 3)));
      if (u < 1) raf = requestAnimationFrame(step);
    });
  }
  function toggle() { travel(at > 50 ? 0 : 100); }
  pull.addEventListener("pointerdown", hold);
  pull.addEventListener("input", function () { hold(); set(+pull.value); });
  pull.addEventListener("keydown", function (e) {
    var by = { ArrowRight: 10, ArrowUp: 10, ArrowLeft: -10, ArrowDown: -10, Home: -100, End: 100 }[e.key];
    if (by === undefined) return;
    e.preventDefault(); hold(); set(at + by);
  });
  pic.addEventListener("click", toggle);
  if (go) go.addEventListener("click", toggle);
})();
