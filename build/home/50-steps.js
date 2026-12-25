/* ---- the price test on the home page. Each side holds one product's lines
   as steps, a stroke for each unit; how much each line weighs is set by
   which sides are weighted by units, and the steps and the average they
   balance on move together, which is the whole argument. Scrolling walks
   the four ways in order, Neither, Purchases, Both: the purchase steps
   stretch to their units first, then the sale steps. The steps follow the
   scroll exactly; the printed figures change only when one of the four ways
   is reached. A reader who chooses one of the four takes it in hand. ---- */
(function () {
  var box = document.getElementById("iv"), src = document.getElementById("iv-data");
  if (!box || !src) return;
  var data = JSON.parse(src.textContent), rows = data.rows, all = function (q) { return [].slice.call(box.querySelectorAll(q)); };
  var tiles = all(".iv-p"), plot = box.querySelector(".ps"), mid = box.querySelector(".ps-mid"), read = box.querySelector(".iv-read");
  var line = box.closest(".exhibit") || box, total = line.querySelector(".ex-fig b"), count = line.querySelector(".ex-fig span");
  var figb = line.querySelector(".ex-fig");
  var still = matchMedia("(prefers-reduced-motion:reduce)"), sel = 0, raf = 0;
  var side = { c: { on: 1, t: 1 }, s: { on: 1, t: 1 } };
  ["c", "s"].forEach(function (k) {
    var h = box.querySelector(".ps-" + k);
    side[k].units = h.querySelector(".ps-u"); side[k].tops = h.querySelector(".ps-t"); side[k].note = h.querySelector(".ps-n");
  });
  /* the four ways, in the order of data.sums: neither side, purchases,
     sales, both */
  var WAYS = [[0, 0], [1, 0], [0, 1], [1, 1]], NAMES = ["Neither", "Purchases", "Sales", "Both"];
  var group = box.querySelector(".pw"), ways = group ? all(".pw-o") : [];
  var h = null, shown = 3;
  function money(cents) { return "$" + (cents / 100).toLocaleString("en-CA", { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }
  function part(tag, text) { var e = document.createElement(tag); e.textContent = text; return e; }
  function sum(l, f) { return l.reduce(function (a, x) { return a + f(x); }, 0); }
  /* an average as a numerator and a denominator, so two are compared exactly */
  function ratio(l, on) { return on ? [sum(l, function (x) { return x[0] * x[1]; }), sum(l, function (x) { return x[0]; })] : [sum(l, function (x) { return x[1]; }), l.length]; }
  function over(r) { var a = ratio(r[2], side.c.on), b = ratio(r[3], side.s.on); return a[0] * b[1] > b[0] * a[1]; }
  function lines(k) { return rows[sel][k === "c" ? 2 : 3]; }
  function scale() {
    var ps = rows[sel][2].concat(rows[sel][3]).map(function (x) { return x[1]; }), lo = Math.min.apply(0, ps), hi = Math.max.apply(0, ps);
    return [lo - 0.36 * (hi - lo), hi + 0.06 * (hi - lo)];
  }
  function draw() {
    var sc = scale(), Y = function (p) { return (sc[1] - p) / (sc[1] - sc[0]) * 100; }, f = function (x, n) { return +x.toFixed(n); }, at = {};
    ["c", "s"].forEach(function (k) {
      var l = lines(k), whole = sum(l, function (x) { return x[0]; }), x = 0, units = "", tops = "", level = 0;
      l.forEach(function (q) {
        var w = 1000 * (side[k].t * q[0] / whole + (1 - side[k].t) / l.length), y = Y(q[1]), hh = f(100 - y, 2);
        units += "M" + f(x + w / q[0] / 2, 2) + " 100v-" + hh + ("m" + f(w / q[0], 3) + " " + hh + "v-" + hh).repeat(q[0] - 1);
        tops += "M" + f(x, 2) + " " + f(y, 2) + "h" + f(w, 2);
        level += w / 1000 * q[1]; x += w;
      });
      side[k].units.setAttribute("d", units); side[k].tops.setAttribute("d", tops);
      at[k] = Y(level) / 100;
      plot.style.setProperty("--" + k, at[k].toFixed(4));
    });
    /* the space between the two averages opens as they pass, and there the
       labels on the inner sides give way to those on the outer sides */
    mid.classList.toggle("over", at.s > at.c);
  }
  /* the labels of the two averages are there twice: once for a cost under the
     price, once for a cost over it, which is how the page is written. Only
     one pair is seen, and each is printed for one of the ways */
  var pairs = [[], []];
  all(".ps-ca,.ps-sa").forEach(function (p) {
    var q = p.cloneNode(true);
    q.setAttribute("aria-hidden", "true"); q.classList.add("ps-under"); p.classList.add("ps-over");
    mid.appendChild(q); pairs[0].push(q.querySelector("b")); pairs[1].push(p.querySelector("b"));
  });
  function averages(pair, at) {
    var r = rows[sel], v = [ratio(r[2], WAYS[at][0]), ratio(r[3], WAYS[at][1])];
    pairs[pair].forEach(function (e, i) {
      var t = money(v[i][0] / v[i][1]);
      if (e.textContent !== t) e.textContent = t;
    });
  }
  /* everything in words and figures, for the way just reached or chosen */
  function tell() {
    var at = side.c.on + 2 * side.s.on, r = rows[sel], n = 0;
    shown = at;
    rows.forEach(function (q, i) {
      var on = over(q);
      if (on) n++;
      tiles[i].classList.toggle("on", on);
      tiles[i].setAttribute("aria-label", q[0] + (on ? ", flagged" : ", no exception"));
    });
    total.textContent = data.sums[at];
    count.textContent = "to investigate, " + n + " of " + rows.length + " products flagged";
    var a = ratio(r[2], side.c.on), b = ratio(r[3], side.s.on), c = a[0] / a[1], s = b[0] / b[1], up = over(r);
    averages(0, at); averages(1, at);
    read.textContent = "";
    read.appendChild(part("b", "Product " + r[0]));
    read.appendChild(part("strong", up ? money(r[4][at]) + " to investigate" : "No exception"));
    read.appendChild(part("span", up ? "Cost is above price, across a synthetic stock count of " + r[1] + ", on unrounded averages." : "Price stays above cost."));
    ["c", "s"].forEach(function (k) {
      var l = lines(k), big = l.reduce(function (m, x) { return x[0] > m[0] || (x[0] === m[0] && x[1] > m[1]) ? x : m; });
      side[k].note.textContent = l.length + " lines, " + sum(l, function (x) { return x[0]; }) + " units. The largest is " + big[0] + " units at " + money(big[1]) + ".";
    });
    plot.setAttribute("aria-label", r[0] + ": average cost " + money(c) + " against average price " + money(s) + ", " + NAMES[at].toLowerCase() + " weighted by units.");
    ways.forEach(function (w, i) {
      w.setAttribute("aria-checked", i === at ? "true" : "false");
      w.tabIndex = i === at ? 0 : -1;
    });
  }
  function travel(tc, ts, then) {
    cancelAnimationFrame(raf);
    var from = [side.c.t, side.s.t], t0 = 0;
    if (still.matches) { side.c.t = tc; side.s.t = ts; draw(); if (then) then(); return; }
    raf = requestAnimationFrame(function step(now) {
      t0 = t0 || now;
      var u = Math.min(1, (now - t0) / 380), e = 1 - Math.pow(1 - u, 3);
      side.c.t = from[0] + (tc - from[0]) * e; side.s.t = from[1] + (ts - from[1]) * e;
      draw();
      if (u < 1) raf = requestAnimationFrame(step); else if (then) then();
    });
  }
  /* what the scroll changes is not announced; what the reader chooses is */
  function take() { if (h) h.hold(); cancelAnimationFrame(raf); read.setAttribute("aria-live", "polite"); }
  function choose(at, move) {
    take();
    side.c.on = WAYS[at][0]; side.s.on = WAYS[at][1];
    tell();
    if (move) travel(side.c.on, side.s.on); else { side.c.t = side.c.on; side.s.t = side.s.on; draw(); }
  }
  ways.forEach(function (w, i) {
    w.addEventListener("click", function () { choose(i, true); });
    w.addEventListener("keydown", function (e) {
      var to = { ArrowRight: i + 1, ArrowDown: i + 1, ArrowLeft: i - 1, ArrowUp: i - 1, Home: 0, End: ways.length - 1 }[e.key];
      if (to === undefined) return;
      e.preventDefault();
      to = (to + ways.length) % ways.length;
      choose(to, true); ways[to].focus();
    });
  });
  /* scrolling: the first half of the way stretches the purchases, the
     second half the sales, slower where the average cost passes the average
     price: there the labels change sides, and those that come have the figures
     of the way the page is coming to. The last way is reached while the figure over
     the drawing is still on screen. A way counts as reached when its steps stand;
     between two ways the figures stay at the one the page has come past,
     which depends on where the page is and not on how it got there. */
  var sales = window.hand && hand.pace([[0.46, 0, 0], [0.75, 0.77, 1.6], [0.9, 1, 0]]);
  function follow(p) {
    var tc = hand.part(p, 0.06, 0.42), ts = sales(p), at = ts > 0.9995 ? 3 : tc > 0.9995 ? 1 : 0;
    side.c.t = tc; side.s.t = ts;
    if (at !== shown) { side.c.on = WAYS[at][0]; side.s.on = WAYS[at][1]; tell(); }
    draw();
    if (ts > 0) averages(1, 3);
  }
  function show(i) {
    tiles[sel].setAttribute("aria-pressed", "false"); tiles[sel].tabIndex = -1;
    sel = i;
    tiles[i].setAttribute("aria-pressed", "true"); tiles[i].tabIndex = 0;
    take(); side.c.t = side.c.on; side.s.t = side.s.on;
    tell(); draw();
  }
  tiles.forEach(function (b, i) {
    if (b.getAttribute("aria-pressed") === "true") sel = i;
    b.addEventListener("click", function () { show(i); });
    b.addEventListener("keydown", function (e) {
      var cols = getComputedStyle(b.parentElement).gridTemplateColumns.split(" ").length;
      var to = { ArrowRight: i + 1, ArrowLeft: i - 1, ArrowDown: i + cols, ArrowUp: i - cols, Home: 0, End: tiles.length - 1 }[e.key];
      if (to === undefined) return;
      e.preventDefault();
      if (to >= 0 && to < tiles.length) { show(to); tiles[to].focus(); }
    });
  });
  /* the drawing as the reader has set it, for the piece it opens into
     (build/opened.py), and the same put back there */
  line.marks = function () { var b = plot.getBoundingClientRect(); return [b.left, b.bottom, b.right, b.top]; };
  line.leave = function () { return { marks: line.marks(), way: shown, product: sel }; };
  line.take = function (n) {
    if (tiles[n.product]) show(n.product);
    if (WAYS[n.way]) choose(n.way, false);
  };
  /* last, once it is known which product stands in the drawing */
  if (group && window.hand) {
    box.classList.add("pw-live");
    read.removeAttribute("aria-live");
    if (figb) figb.removeAttribute("aria-live");
    /* the four totals stand over the plot and answer with it: the run is over
       while they are still clear of the header */
    h = hand.follow(plot, { set: follow, whole: true, room: function () { return plot.getBoundingClientRect().top - box.querySelector(".pw").getBoundingClientRect().top + 68; } });
  }
})();
