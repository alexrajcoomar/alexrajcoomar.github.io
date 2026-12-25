/* ---- Consulting: 112 claims, one test. The page holds the drawing at its
   end, every claim where it finished. While it is being worked, the whole of
   it is ruled faintly and the scroll inks it in from the left: in by run,
   through the test, out to what became of each claim. The ring under the
   drawing does the same by hand, and a run can be taken in hand by name. All
   that moves is the width of one clip: the lines are the build's, and every
   count is a count of them. ---- */
(function () {
  "use strict";
  var sec = document.getElementById("consulting"), fig = sec && sec.querySelector(".fig-cl");
  if (!fig || !window.hand) return;
  var draw = fig.querySelector(".cl-draw"), svg = draw.querySelector("svg"), ring = draw.querySelector(".cl-hand");
  var edge = svg.querySelector("#cl-front rect"), ghost = document.createElementNS("http://www.w3.org/2000/svg", "path");
  var rows = [].slice.call(fig.querySelectorAll(".cl-runs li")), counts = [].slice.call(fig.querySelectorAll(".cl-o"));
  var filed = fig.querySelector(".cl-filed b"), said = fig.querySelector(".cl-say"), go = fig.querySelector(".cl-go");
  var W = +ring.max, GATE = +svg.getAttribute("data-gate"), LINES = { h: ".cl-h", n: ".cl-n", k: ".cl-x", d: ".cl-d" };
  var lit = -1, front = W, raf = 0, h = null, picks = [];

  function count(g, r) { return svg.querySelectorAll(LINES[g] + (r < 0 ? "" : ".r" + r)).length; }
  function tally(r) {
    return count("h", r) + " held, " + count("n", r) + " narrowed, " + count("k", r) + " killed, " + count("d", r) + " in doubt";
  }

  /* the finished drawing ruled faintly under the inked one: the same lines */
  ghost.setAttribute("class", "cl-ghost");
  ghost.setAttribute("d", [].map.call(svg.querySelectorAll(".cl-in,.cl-l,.cl-x"), function (l) { return l.getAttribute("d"); }).join(""));
  svg.insertBefore(ghost, svg.firstChild);

  /* how far the claims have come, in the drawing's own units from its left */
  function carry(x) {
    front = Math.max(0, Math.min(W, x));
    /* the clip runs a little ahead of the claims, and further at the end, so
       the last of the lines is inked before the count beside it is */
    edge.setAttribute("width", (front + 20 + 20 * Math.max(0, (front - W + 60) / 60)).toFixed(1));
    ghost.style.opacity = front < W - 60 ? "" : (0.3 * (W - front) / 60).toFixed(3);
    counts.forEach(function (c) { c.classList.toggle("in", front >= (c.getAttribute("data-g") === "k" ? GATE : W - 34)); });
    ring.value = Math.round(front);
    /* a screen reader keeps the answer until the reader carries them by hand */
    if (h && h.held) {
      ring.setAttribute("aria-valuetext", front < GATE - 4 ? "Claims on their way to the test" : front < GATE + 14 ? "Claims at the test" :
        front < W - 34 ? "Past the test, parting into what became of them" : "Every claim is past the test: " + tally(lit));
    }
  }
  function take() { cancelAnimationFrame(raf); if (h) h.hold(); }
  /* a press carries them the rest of the way, shortly */
  function arrive() {
    var from = front, t0 = 0;
    if (from >= W || window.hand.still.matches) { carry(W); return; }
    raf = requestAnimationFrame(function step(t) {
      t0 = t0 || t;
      var u = Math.min(1, (t - t0) / 320);
      carry(from + (W - from) * (1 - Math.pow(1 - u, 3)));
      if (u < 1) raf = requestAnimationFrame(step);
    });
  }

  /* one run in hand, or all three (-1) */
  function light(r) {
    lit = r;
    if (r < 0) svg.removeAttribute("data-lit"); else svg.setAttribute("data-lit", r);
    rows.forEach(function (li, i) { li.classList.toggle("on", i === r); picks[i].setAttribute("aria-pressed", String(i === r)); });
    counts.forEach(function (c) { c.querySelector("b").textContent = count(c.getAttribute("data-g"), r); });
    filed.textContent = count("h", r) + count("n", r) + count("k", r) + count("d", r);
  }
  function press(r) {
    take(); light(r); arrive();
    if (r < 0) { said.textContent = "All three runs, " + filed.textContent + " claims: " + tally(-1) + "."; return; }
    var li = rows[r], links = [].map.call(li.querySelectorAll(".cl-on a"), function (a) { return a.textContent; });
    said.textContent = li.getAttribute("data-name") + ". " + li.querySelector(".cl-num").textContent + ": " + li.querySelector(".cl-tally").textContent +
      ". " + li.querySelector(".cl-ver").textContent + ", resting on " + links.join(", ").replace(/, ([^,]*)$/, " and $1") + ".";
  }

  rows.forEach(function (li, i) {
    var was = li.querySelector(".cl-pick"), b = document.createElement("button");
    b.type = "button"; b.className = "cl-pick"; b.title = was.title; b.setAttribute("aria-pressed", "false");
    while (was.firstChild) b.appendChild(was.firstChild);
    li.replaceChild(b, was);
    picks.push(b);
    b.addEventListener("click", function () { press(lit === i ? -1 : i); });
    /* a claim the verdict rests on is picked out of the drawing while its
       link is pointed at or focused */
    [].forEach.call(li.querySelectorAll(".cl-on a"), function (a) {
      function show(on) {
        [].forEach.call(svg.querySelectorAll('.r' + i + '[data-c="' + a.textContent + '"]'), function (l) { l.classList.toggle("hot", on); });
      }
      ["pointerenter", "focus"].forEach(function (n) { a.addEventListener(n, function () { show(true); }); });
      ["pointerleave", "blur"].forEach(function (n) { a.addEventListener(n, function () { show(false); }); });
    });
    b.addEventListener("keydown", function (e) {
      var by = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key];
      var to = e.key === "Home" ? 0 : e.key === "End" ? rows.length - 1 : by ? (i + by + rows.length) % rows.length : -1;
      if (to < 0) return;
      e.preventDefault(); picks[to].focus();
    });
  });
  fig.addEventListener("keydown", function (e) { if (e.key === "Escape" && lit >= 0) press(-1); });
  if (go) go.addEventListener("click", function () { press((lit + 2) % (rows.length + 1) - 1); });
  ring.addEventListener("input", function () { take(); carry(+ring.value); });
  ring.addEventListener("keydown", function (e) {
    var by = { ArrowRight: 35, ArrowUp: 35, ArrowLeft: -35, ArrowDown: -35, PageUp: 140, PageDown: -140, Home: -W, End: W }[e.key];
    if (by === undefined) return;
    e.preventDefault(); take(); carry(front + by);
  });
  fig.classList.add("cl-live");

  /* the figure and the drawing are shown before the longer words, and are read
     and tabbed in the order they are seen */
  var say = sec.querySelector(".ex-say"), plot = sec.querySelector(".ex-draw");
  if (say && plot) { say.parentNode.insertBefore(plot, say); plot.parentNode.insertBefore(say.querySelector(".ex-fig"), plot); }
  /* scroll inks it: gently away from the left, slowest where the claims meet
     the test, and at rest at the end for the last tenth of the way */
  var way = window.hand.pace([[0, 0, 0], [0.42, GATE / W, 0.6], [0.92, 1, 0]]);
  h = window.hand.follow(draw, { whole: true, set: function (p) { carry(way(p) * W); } });
})();
