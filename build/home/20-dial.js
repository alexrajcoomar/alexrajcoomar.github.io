/* ---- the sampling dial. The page already holds the drawing at the answer,
   the sample from the start the case drew. This turns the needle: scrolling
   turns it back from the last start there is, through the starts that miss the
   wrong payment, to that one, and any touch of the reader's takes it for good. A start picks, in every ring, the payment it
   crosses, so only the arcs that change and the needle are touched. No frame
   is asked for except while a press carries the needle to its place. ---- */
window.dial = (function () {
  "use strict";
  function money(c) { return "$" + (c / 100).toLocaleString("en-CA", { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }
  function mount(box, follow) {
    var D = JSON.parse(box.querySelector(".dl-data").textContent), J = D.j, E = D.e, T = E[E.length - 1], S = D.s;
    var q = function (c) { return box.querySelector(c); };
    var arcs = box.querySelectorAll(".dl-pm"), face = q(".dl-face"), needle = q(".dl-needle"), rings = needle.querySelectorAll("circle");
    var turn = q(".dl-turn"), read = q(".dl-read b"), input = q(".dl-in"), state = q(".dl-state"), sr = q(".dl-sr"), live = q(".dl-live"), go = q(".dl-go"), next = q(".dl-next");
    var names = box.querySelector(".dl-names"), list = box.querySelector(".dl-picks");
    names = names ? JSON.parse(names.textContent) : null;
    var on = {}, odd = -1, now = S, said = "", raf = 0, drag = false, f = null, held = false, first = next ? next.textContent : "";
    [].forEach.call(arcs, function (a, i) { if (a.classList.contains("on")) on[i] = 1; if (a.classList.contains("x")) odd = i; });
    /* the payments a start picks: the one each start + k intervals falls in */
    function picks(s) {
      var out = {}, n = 0, p, lo, hi, m;
      for (p = s; p <= T; p += J) {
        lo = 0; hi = E.length - 1;
        while (lo < hi) { m = (lo + hi) >> 1; if (E[m] < p) lo = m + 1; else hi = m; }
        out[lo] = 1; n++;
      }
      return { set: out, n: n };
    }
    function set(s) {
      s = Math.max(1, Math.min(J, Math.round(s)));
      var p = picks(s), k, deg = (s / J * 360).toFixed(3), caught = !!p.set[odd];
      for (k in on) if (!p.set[k]) arcs[k].classList.remove("on");
      for (k in p.set) if (!on[k]) arcs[k].classList.add("on");
      on = p.set; now = s;
      /* in the case, the list of the payments this start picks follows the needle */
      if (names && list) {
        list.innerHTML = Object.keys(p.set).map(Number).sort(function (a, b) { return a - b; }).map(function (i) {
          return '<li data-i="' + i + '"' + (i === odd ? ' class="odd"' : "") + ">" + names[i][0] + ", " + names[i][1] + ", " + money(names[i][2]) + "</li>";
        }).join("");
      }
      needle.setAttribute("transform", "rotate(" + deg + " 500 500)");
      turn.style.transform = "rotate(" + deg + "deg)";
      read.textContent = money(s);
      input.value = s;
      /* two starts in a whole turn leave the last ring, two cents short, empty */
      rings[rings.length - 1].style.display = p.n < rings.length ? "none" : "";
      var words = (caught ? state.dataset.hit : state.dataset.miss) + (p.n < rings.length ? " " + state.dataset.short : "");
      if (words !== said) { said = words; state.textContent = words; box.classList.toggle("miss", !caught); }
      /* a screen reader keeps the answer until the reader turns it by hand */
      if (held) { var t = "Start " + money(s) + ". " + words; input.setAttribute("aria-valuetext", t); sr.textContent = t; }
    }
    function hold() { cancelAnimationFrame(raf); held = true; if (f) f.hold(); }
    /* a press carries the needle the short way round, through true starts */
    function travel(to) {
      var from = now, d = ((to - from) % J + J) % J, t0 = 0;
      if (d > J / 2) d -= J;
      function done() { set(to); live.textContent = input.getAttribute("aria-valuetext"); }
      if (matchMedia("(prefers-reduced-motion:reduce)").matches) { done(); return; }
      raf = requestAnimationFrame(function step(t) {
        t0 = t0 || t;
        var u = Math.min(1, (t - t0) / 320), v = Math.round(from + d * (1 - Math.pow(1 - u, 3)));
        if (u < 1) { set(((v - 1) % J + J) % J + 1); raf = requestAnimationFrame(step); } else done();
      });
    }
    function aim(e) {
      var r = face.getBoundingClientRect(), a = Math.atan2(e.clientX - r.left - r.width / 2, r.top + r.height / 2 - e.clientY);
      set(Math.round((a < 0 ? a + 2 * Math.PI : a) / (2 * Math.PI) * J) || J);
    }
    /* a finger takes only the ring with the arrows, so the page still scrolls */
    face.addEventListener("pointerdown", function (e) {
      var grip = e.target.classList.contains("dl-grip"), r = face.getBoundingClientRect();
      if (e.button || (e.pointerType === "touch" && !grip)) return;
      if (!grip && Math.hypot(e.clientX - r.left - r.width / 2, e.clientY - r.top - r.height / 2) < r.width * 0.14) return;
      e.preventDefault(); hold(); drag = true;
      try { face.setPointerCapture(e.pointerId); } catch (x) {}
      if (!grip) aim(e);
    });
    face.addEventListener("pointermove", function (e) { if (drag) aim(e); });
    ["pointerup", "pointercancel", "lostpointercapture"].forEach(function (n) { face.addEventListener(n, function () { drag = false; }); });
    input.addEventListener("input", function () { hold(); set(+input.value); });
    input.addEventListener("keydown", function (e) {
      var by = { ArrowRight: 1000, ArrowUp: 1000, ArrowLeft: -1000, ArrowDown: -1000, PageUp: 10000, PageDown: -10000, Home: -J, End: J }[e.key];
      if (by === undefined) return;
      e.preventDefault(); hold(); set(now + by);
    });
    if (go) go.addEventListener("click", function () {
      hold();
      /* to the middle of the starts that miss, or back to the drawn one */
      var i, caught = !!on[odd], a = (E[odd - 1] || 0) % J, b = E[odd] % J, miss = (b + 1 + (a > b ? a : a + J)) >> 1;
      travel(caught ? (miss - 1) % J + 1 : S);
      next.textContent = caught ? next.dataset.back : first;
    });
    face.classList.add("dl-live-face");
    /* scrolling: from the last start, at the top, which catches the payment;
       back through the starts that miss it, slower, once the whole dial is on
       screen; and to rest on the start the case drew, just past where the
       payment is caught again. Less than one turn, so nothing is passed twice
       and the ring on the line below crosses it once. The two starts after the
       first leave a ring empty and need more words, so they are not used */
    if (follow && window.hand) {
      var way = window.hand.pace([[0.02, 0, 0], [0.62, 0.7, 1], [0.94, 1, 0]]);
      f = window.hand.follow(face, { whole: true, set: function (p) { set(J - 2 - way(p) * (J - 2 - S)); } });
    }
  }
  var home = document.querySelector("#sample .dl");
  if (home) mount(home, true);
  return { mount: mount };
})();
