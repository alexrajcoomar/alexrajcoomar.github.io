/* ---- FP&A: the map stands up. The contour map of a share's value is seen
   from straight above; as the page is scrolled the eye comes down, every line
   rises to its own height and the map becomes a hill: one orthographic view of
   one surface, height in dollars. Then a point climbs the white path, terminal
   growth from 2% to 3% with the growth share held where the published reading
   has it. Every number comes from content/valuation-output.json by way of the
   build. ---- */
(function () {
  "use strict";
  var fig = document.querySelector(".fig-vm"), src = document.getElementById("rl-data");
  if (!fig || !src || !window.hand) return;
  var stage = fig.querySelector(".rl-stage"), cv = stage && stage.querySelector("canvas");
  if (!cv || !cv.getContext) return;
  var g = cv.getContext("2d"), D = JSON.parse(src.textContent);
  var words = stage.querySelector(".rl-words"), big = stage.querySelector(".rl-big");
  var grip = stage.querySelector(".rl-grip"), go = fig.querySelector(".rl-go");
  fig.classList.add("rl-live"); big.classList.add("word");
  /* the camera at rest: 28 degrees above the ground, turned so that the white
     path climbs from the left to the right */
  var EL = 28, AZ = 34, RISE = 0.34;

  var nT = D.tg.length, nG = D.gs.length, lo = Infinity, hi = -Infinity;
  D.v.forEach(function (row) { row.forEach(function (x) { if (x < lo) lo = x; if (x > hi) hi = x; }); });
  var FLOOR = Math.floor((lo - 2) / 10) * 10, wp = D.share / 100, i, j;
  function tu(i) { return (D.tg[i] - D.tg[0]) / (D.tg[nT - 1] - D.tg[0]); }
  function gw(j) { return D.gs[j] / 100; }

  /* where the recorded grid crosses a value, joined in the order the flat
     map's own lines are joined */
  function contour(L) {
    var pts = [], i, j, a, b;
    for (j = 0; j < nG; j++) for (i = 0; i < nT - 1; i++) {
      a = D.v[i][j]; b = D.v[i + 1][j];
      if (a <= L && L < b) pts.push([tu(i) + (tu(i + 1) - tu(i)) * (L - a) / (b - a), gw(j), L]);
    }
    for (i = 0; i < nT; i++) for (j = 0; j < nG - 1; j++) {
      a = D.v[i][j]; b = D.v[i][j + 1];
      if (a <= L && L < b) pts.push([tu(i), gw(j) + (gw(j + 1) - gw(j)) * (L - a) / (b - a), L]);
    }
    return pts.sort(function (p, q) { return (q[1] - p[1]) || (q[0] - p[0]); });
  }
  var fine = [], main = [];
  for (var L = Math.ceil(lo); L < hi; L++) {
    var c0 = contour(L);
    if (c0.length > 1) (L % 10 ? fine : main).push(c0);
  }
  var shut = contour(D.close);
  var south = [], east = [], north = [], west = [];
  for (i = 0; i < nT; i++) south.push([tu(i), 0, D.v[i][0]]);
  for (j = 0; j < nG; j++) east.push([1, gw(j), D.v[nT - 1][j]]);
  for (i = nT - 1; i >= 0; i--) north.push([tu(i), 1, D.v[i][nG - 1]]);
  for (j = nG - 1; j >= 0; j--) west.push([0, gw(j), D.v[0][j]]);
  var rim = south.concat(east, north, west);
  var reach = shut.length ? shut.concat(east.filter(function (p) { return p[1] > shut[shut.length - 1][1]; }),
    north.filter(function (p) { return p[0] > shut[0][0]; })) : [];
  var path = D.path.map(function (v, k) { return [tu(k), wp, v]; }), start = path[0];

  var W = 0, H = 0, dpr = 1, narrow = false, pose = null;
  function mix(a, b, t) { return a + (b - a) * t; }
  function smooth(t) { t = t < 0 ? 0 : t > 1 ? 1 : t; return t * t * (3 - 2 * t); }
  function camera(c) {
    var az = AZ * c * Math.PI / 180, el = (90 - (90 - EL) * c) * Math.PI / 180;
    var m0 = narrow ? { l: 40, r: 8, t: 34, b: 34 } : { l: 56, r: 14, t: 34, b: 34 };
    var m1 = narrow ? { l: 30, r: 26, t: 86, b: 46 } : { l: 76, r: 84, t: 76, b: 52 };
    var m = { l: mix(m0.l, m1.l, c), r: mix(m0.r, m1.r, c), t: mix(m0.t, m1.t, c), b: mix(m0.b, m1.b, c) };
    var Wm = W - m0.l - m0.r, Hm = H - m0.t - m0.b;
    var ca = Math.cos(az), sa = Math.sin(az), se = Math.sin(el), ce = Math.cos(el);
    var kz = RISE * Wm / (hi - FLOOR) * (narrow ? 1.35 : 1);
    function raw(u, w, z) {
      var X = (u - .5) * Wm, Y = (w - .5) * Hm;
      return [X * ca - Y * sa, (X * sa + Y * ca) * se + (z - FLOOR) * kz * ce];
    }
    var x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
    var seen = rim.concat([[0, 0, FLOOR], [1, 0, FLOOR], [0, 1, FLOOR], [1, 1, FLOOR]]);
    for (var k = 0; k < seen.length; k++) {
      var r = raw(seen[k][0], seen[k][1], seen[k][2]);
      if (r[0] < x0) x0 = r[0]; if (r[0] > x1) x1 = r[0]; if (r[1] < y0) y0 = r[1]; if (r[1] > y1) y1 = r[1];
    }
    var aw = W - m.l - m.r, ah = H - m.t - m.b, s = Math.min(aw / (x1 - x0), ah / (y1 - y0));
    var ox = m.l + (aw - s * (x1 - x0)) / 2 - s * x0, oy = m.t + (ah - s * (y1 - y0)) / 2 + s * y1;
    return function (p) { var q = raw(p[0], p[1], p[2]); return [ox + s * q[0], oy - s * q[1]]; };
  }

  var col = {};
  function colours() {
    var cs = getComputedStyle(document.documentElement);
    ["paper", "ink", "ink-2", "ink-3", "accent", "rule-strong"].forEach(function (n) { col[n] = cs.getPropertyValue("--" + n).trim(); });
  }
  function trace(P, pts, close) {
    var q = P(pts[0]);
    g.moveTo(q[0], q[1]);
    for (var k = 1; k < pts.length; k++) { q = P(pts[k]); g.lineTo(q[0], q[1]); }
    if (close) g.closePath();
  }
  function stroke(colour, width, alpha, dash) {
    g.strokeStyle = colour; g.lineWidth = width; g.globalAlpha = alpha; g.setLineDash(dash || []);
    g.stroke(); g.setLineDash([]); g.globalAlpha = 1;
  }
  function line(P, sets, colour, width, alpha, dash) {
    g.beginPath(); sets.forEach(function (pts) { trace(P, pts); }); stroke(colour, width, alpha, dash);
  }
  function fill(P, pts, colour, alpha) {
    g.beginPath(); trace(P, pts, true); g.fillStyle = colour; g.globalAlpha = alpha; g.fill(); g.globalAlpha = 1;
  }
  function seg(a, b, colour, width, alpha, dash) {
    g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); stroke(colour, width, alpha, dash);
  }
  function dot(q, r, inside, ring, width) {
    g.beginPath(); g.arc(q[0], q[1], r, 0, 7); g.fillStyle = inside; g.fill(); g.strokeStyle = ring; g.lineWidth = width; g.stroke();
  }
  /* between the recorded points, a straight line each way */
  function height(u, w) {
    var x = u * (nT - 1), y = w * (nG - 1), a = Math.min(nT - 2, Math.floor(x)), b = Math.min(nG - 2, Math.floor(y));
    x -= a; y -= b;
    return mix(mix(D.v[a][b], D.v[a + 1][b], x), mix(D.v[a][b + 1], D.v[a + 1][b + 1], x), y);
  }
  /* a cut face of the block, hatched from the floor to the surface */
  function face(P, edge, along, steps, c) {
    var floor = edge.map(function (p) { return [p[0], p[1], FLOOR]; }).reverse();
    fill(P, edge.concat(floor), col.paper, 1);
    fill(P, edge.concat(floor), col.accent, .05 * c);
    g.beginPath();
    for (var k = 1; k < steps; k++) {
      var t = k / steps, u = along === 0 ? t : edge[0][0], w = along === 1 ? t : edge[0][1];
      var a = P([u, w, FLOOR]), b = P([u, w, height(u, w)]);
      g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]);
    }
    stroke(along === 0 ? col["ink-3"] : col.accent, .8, .48 * c);
    line(P, [floor], col["rule-strong"], 1, c);
  }

  /* the words: HTML over the canvas, always upright */
  function say(cls, parts) {
    var el = document.createElement("span");
    el.className = "rl-l word " + cls;
    parts.forEach(function (p) { var e = document.createElement(p[0]); e.textContent = p[1]; el.appendChild(e); });
    words.appendChild(el);
    return el;
  }
  function tenth(k) { return (D.tg[k] / 10).toFixed(1) + "% growth"; }
  var T = {
    start: say("rl-flag", [["i", tenth(0)], ["b", D.paid[0]]]),
    end: say("rl-flag", [["i", tenth(nT - 1)], ["b", D.paid[nT - 1]]]),
    now: say("rl-flag", [["i", tenth(0)], ["b", D.paid[0]]]),
    near: say("rl-base", [["b", D.base[0]]]),
    far: say("rl-base", [["b", D.base[1]]]),
    closed: say("rl-shut", [["span", D.closed]]),
    step: say("rl-step", [["span", D.step]]),
    g0: say("rl-end", [["span", "0%"]]),
    g1: say("rl-end", [["span", "100%"]]),
    gp: say("rl-end", [["span", D.share + "%"]]),
    gn: say("rl-axis", [["span", "Growth share of capital spending"]]),
    t0: say("rl-end", [["span", D.tg[0] / 10 + "%"]]),
    t1: say("rl-end", [["span", D.tg[nT - 1] / 10 + "%"]]),
    tn: say("rl-axis", [["span", "Terminal growth"]])
  };
  var marks = D.marks.map(function (m) { var el = say("rl-mark", [["span", "$" + m[0]]]); el.at = [m[1], m[2], m[0]]; return el; });
  var bigAt = [0, 0, 0, 0];
  function measure() {
    [].forEach.call(words.children, function (el) { el.w = el.offsetWidth; el.h = el.offsetHeight; });
    /* the headline does not move: asked here, and not at every frame after the words have been written */
    bigAt = [big.offsetLeft, big.offsetTop, big.offsetWidth, big.offsetHeight];
  }
  /* a word that would sit on another, the grip or the headline gives way to
     it, unless it is one that must show. Where they stand decides; the word
     itself comes and goes in time (.word), and goes on with its point while
     it does */
  var taken = [];
  function free(x, y, w, h) {
    return !taken.some(function (b) { return x < b[0] + b[2] && x + w > b[0] && y < b[1] + b[3] && y + h > b[1]; });
  }
  function put(el, x, y, on, must) {
    on = on && (must || (x >= -1 && y >= -1 && x + el.w <= W + 1 && y + el.h <= H + 1 && free(x, y, el.w, el.h)));
    x = Math.max(0, Math.min(W - el.w, x)); y = Math.max(0, Math.min(H - el.h, y));
    if (on) taken.push([x - 2, y - 1, el.w + 4, el.h + 2]);
    el.style.transform = "translate(" + x.toFixed(1) + "px," + y.toFixed(1) + "px)";
    el.classList.toggle("off", !on);
    return on;
  }
  /* on a narrow stage the words of the ends stand clear above the surface, so
     that its corners show: the highest point of its outline over a stretch */
  function crest(P, x0, x1) {
    var top = H, a = P(rim[rim.length - 1]);
    rim.forEach(function (p) {
      var b = P(p), l = Math.max(x0, Math.min(a[0], b[0])), r = Math.min(x1, Math.max(a[0], b[0]));
      if (l <= r) [l, r].forEach(function (x) { top = Math.min(top, b[0] === a[0] ? Math.min(a[1], b[1]) : a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0])); });
      a = b;
    });
    return top;
  }

  /* each word has a place on the flat map and one on the relief, both hung
     from a point of the surface, and travels between them */
  function between(P, el, c, flat, stood, on, must) {
    var a = P(flat[0]), b = P(stood[0]);
    put(el, mix(a[0] + flat[1], b[0] + stood[1], c), mix(a[1] + flat[2], b[1] + stood[2], c), on, must);
  }

  /* k is how far the point has climbed, in recorded stops. Between two of
     them it is on the straight line that joins them, and the words it carries
     are those of the nearer stop: no value is printed that is not recorded */
  var state = { c: 1, k: nT - 1 }, stop = -1;
  function along(k) {
    var a = path[Math.floor(k)], b = path[Math.ceil(k)], t = k % 1;
    return [mix(a[0], b[0], t), wp, mix(a[2], b[2], t)];
  }
  /* the relief as the reader has set it, for the piece it opens into
     (build/opened.py). There the growth share can be chosen as well, and the
     path is the one at that share */
  function text(el, i, b) { el.firstChild.textContent = i; if (el.lastChild !== el.firstChild) el.lastChild.textContent = b; el.w = el.offsetWidth; el.h = el.offsetHeight; }
  fig.relief = {
    pose: function (p) { return pose(p); },
    set: function (k, share, values, paid) {
      cancelAnimationFrame(raf); raf = 0;
      wp = share / 100; D.paid = paid; stop = -1;
      path = values.map(function (v, n) { return [tu(n), wp, v]; }); start = path[0];
      text(T.start, tenth(0), paid[0]); text(T.end, tenth(nT - 1), paid[nT - 1]); text(T.gp, share + "%");
      loose = true; state.k = k; draw();
    }
  };
  var loose = false, sect = fig.closest("section");
  (sect || fig).marks = fig.marks = function () {
    var b = cv.getBoundingClientRect(), p = pose(start), q = pose(path[nT - 1]);
    return [b.left + p[0], b.top + p[1], b.left + q[0], b.top + q[1]];
  };
  if (sect) sect.leave = function () { return { marks: fig.marks(), at: Math.round(state.k) }; };
  function draw() {
    if (!W) return;
    var c = state.c, k = state.k, P = camera(c), at = along(k);
    pose = P;
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.clearRect(0, 0, W, H);
    g.lineJoin = "round";
    if (c > .001) {
      face(P, south, 0, narrow ? 40 : 80, c);
      face(P, west.slice().reverse(), 1, narrow ? 20 : 40, c);
    }
    fill(P, rim, col.paper, 1);
    fill(P, rim, col.accent, .035 * c);
    if (reach.length) fill(P, reach, col.accent, .22);
    line(P, fine, col.accent, .75, narrow ? .48 : .6);
    line(P, main, col.accent, 1.4, 1);
    line(P, [rim.concat([rim[0]])], col["ink-3"], 1, .35 + .5 * c);
    /* the two ways between the corners: growth share first, up the left edge
       and along the white path; or terminal growth first, dashed */
    var share = west.filter(function (p) { return p[1] <= wp + 1e-9; }).reverse();
    share.push(start);
    var right = east.filter(function (p) { return p[1] <= wp + 1e-9; });
    right.push(path[nT - 1]);
    line(P, [share], col.ink, 1.8, 1);
    line(P, [south, right], col.ink, 1.6, 1, [7, 5]);
    if (shut.length) line(P, [shut], col.ink, 2.2, 1);
    if (c > .001) {
      seg(P([0, 0, FLOOR]), P([0, 0, D.v[0][0]]), col["ink-2"], 1, c);
      seg(P([1, 0, FLOOR]), P([1, 0, D.v[nT - 1][0]]), col["ink-2"], 1, c);
      seg(P([0, wp, FLOOR]), P(start), col.ink, 1, .55 * c, [2, 3]);
    }
    line(P, [path], col.paper, 8, 1);
    line(P, [path], col.ink, 1.6, 1);
    if (k > 0) line(P, [path.slice(0, Math.floor(k) + 1).concat([at])], col.ink, 2.8, 1);
    for (var n = 0; n < nT; n++) dot(P(path[n]), 2.4, n <= k ? col.ink : col.paper, col.ink, 1.2);
    [[0, 0, D.v[0][0]], [1, 0, D.v[nT - 1][0]], start, path[nT - 1]].forEach(function (p) { dot(P(p), 4.5, col.ink, col.paper, 2); });

    taken = [];
    var spot = P(at);
    taken.push([spot[0] - 20, spot[1] - 20, 40, 40]);
    grip.style.transform = "translate(" + (spot[0] - 17).toFixed(1) + "px," + (spot[1] - 17).toFixed(1) + "px)";
    /* the headline has its corner once the map has left it */
    big.classList.toggle("off", c < .86);
    if (c >= .86) taken.push(bigAt);
    var lift = narrow ? 24 : 34, leads = [];
    /* side: 0 to the right of its point on the flat map, 1 to the left of it;
       q: how much of the words stands left of the point on the relief;
       clear: how far they stand above the surface itself, on a narrow stage */
    function flag(el, p, q, side, must, clear) {
      var a = P(p), x1 = Math.max(0, Math.min(W - el.w, a[0] - el.w * q)), y1 = a[1] - lift - el.h;
      if (narrow && clear) y1 = mix(y1, Math.min(y1, crest(P, x1, x1 + el.w) - el.h - 5), clear);
      var x = mix(a[0] + mix(9, -el.w - 9, side), x1, c), y = mix(a[1] - el.h - 7, y1, c);
      if (put(el, x, y, true, must) && c > .4) leads.push([a[0], a[1], Math.max(0, Math.min(H, y + el.h - 1)), (c - .4) / .6]);
    }
    /* the words of the point stand where those of the first stop stand, and
       end where those of the last do; the other two give way to them */
    if (Math.round(k) !== stop) {
      stop = Math.round(k);
      T.now.firstChild.textContent = tenth(stop);
      T.now.lastChild.textContent = D.paid[stop];
      T.now.w = T.now.offsetWidth; T.now.h = T.now.offsetHeight;
    }
    var away = smooth(k), home = smooth(k - nT + 2), last = narrow ? .82 : .58;
    flag(T.now, at, mix(mix(.72, .5, away), last, home), home, true, Math.max(1 - away, home));
    flag(T.start, start, .72, 0, false, 1);
    flag(T.end, path[nT - 1], last, 1, false, 1);
    var v0 = [0, 0, D.v[0][0]], v1 = [1, 0, D.v[nT - 1][0]];
    between(P, T.near, c, [v0, 9, -T.near.h - 7], [v0, -T.near.w - 10, -T.near.h + 4], true, true);
    if (narrow) {
      /* no room to the right of its corner: it stands over it, on a leader of its own */
      var e = P(v1), over = crest(P, W - T.far.w, W) - T.far.h - 5;
      put(T.far, mix(e[0] - T.far.w - 9, W - T.far.w, c), mix(e[1] - T.far.h - 7, over, c), true, true);
      if (c > .4) leads.push([e[0], e[1], over + T.far.h - 1, (c - .4) / .6]);
    } else between(P, T.far, c, [v1, -T.far.w - 9, -T.far.h - 7], [v1, 11, -T.far.h / 2], true, true);
    function z(u, w) { return [u, w, FLOOR]; }
    between(P, T.t0, c, [z(0, 0), 0, 8], [z(0, 0), -4, 9], true);
    between(P, T.t1, c, [z(1, 0), -T.t1.w, 8], [z(1, 0), -T.t1.w / 2, 9], true);
    between(P, T.tn, c, [z(.5, 0), -T.tn.w / 2, 8], [z(.5, 0), -T.tn.w / 2 + 26, 20], true);
    between(P, T.g0, c, [z(0, 0), -T.g0.w - 8, -T.g0.h / 2 - 4], [z(0, 0), -T.g0.w - 8, -T.g0.h / 2 + 3], true);
    between(P, T.g1, c, [z(0, 1), -T.g1.w - 8, -T.g1.h / 2 + 4], [z(0, 1), -T.g1.w - 8, -T.g1.h / 2], true);
    between(P, T.gp, c, [z(0, wp), -T.gp.w - 8, -T.gp.h / 2], [z(0, wp), -T.gp.w - 9, -T.gp.h / 2], true);
    if (loose) { var side = P(z(0, .5)); put(T.gn, side[0] - T.gn.w - 12, side[1] + 6, !narrow); }
    else between(P, T.gn, c, [z(0, 1), 0, -T.gn.h - 8], [z(0, .5), -T.gn.w * .5 - 24, -T.gn.h / 2], !narrow || c < .5);
    var mid = [.41, wp, height(.41, wp)];
    between(P, T.step, c, [mid, -T.step.w / 2, -T.step.h / 2], [mid, -T.step.w / 2, 10], c < .2);
    if (shut.length) {
      var front = shut[shut.length - 1];
      between(P, T.closed, c, [[D.shut[0], D.shut[1], D.close], -T.closed.w - 8, -T.closed.h / 2],
        [front, narrow ? -T.closed.w + 18 : 10, narrow ? 12 : -T.closed.h / 2 + 6], true);
    }
    marks.forEach(function (el) {
      var a = P(el.at);
      put(el, a[0] - el.w / 2, a[1] - el.h / 2, !narrow || el.at[2] % 20 !== 0);
    });
    leads.forEach(function (q) { seg([q[0], q[1] - 7], [q[0], q[2]], col["ink-2"], 1, q[3]); });
  }

  function size() {
    var w = stage.clientWidth, h = stage.clientHeight;
    if (!w || !h) return false;
    var r = Math.min(2.5, window.devicePixelRatio || 1);
    if (w === W && h === H && r === dpr) return false;
    W = w; H = h; dpr = r; narrow = w < 520; stop = -1;
    cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
    measure();
    return true;
  }

  /* the reader's hand */
  var h = null, raf = 0;
  function tell() {
    grip.setAttribute("aria-valuenow", (D.tg[state.k] / 10).toFixed(1));
    grip.setAttribute("aria-valuetext", D.say[state.k]);
  }
  function take() { if (h) h.hold(); cancelAnimationFrame(raf); raf = 0; state.k = Math.round(state.k); }
  function move(k) {
    k = Math.max(0, Math.min(nT - 1, k));
    if (k !== state.k) { state.k = k; tell(); }
    draw();
  }
  grip.addEventListener("keydown", function (e) {
    var to = { ArrowRight: state.k + 1, ArrowUp: state.k + 1, ArrowLeft: state.k - 1, ArrowDown: state.k - 1,
      PageUp: state.k + 5, PageDown: state.k - 5, Home: 0, End: nT - 1 }[e.key];
    if (to === undefined) return;
    e.preventDefault(); take(); move(to);
  });
  grip.addEventListener("focus", tell);
  /* a drag takes the nearest of the eleven recorded stops to the pointer */
  function nearest(e) {
    var box = stage.getBoundingClientRect(), x = e.clientX - box.left, y = e.clientY - box.top, best = 0, far = Infinity;
    path.forEach(function (p, n) {
      var q = pose(p), d = (q[0] - x) * (q[0] - x) + (q[1] - y) * (q[1] - y);
      if (d < far) { far = d; best = n; }
    });
    return [best, far];
  }
  var dragging = false;
  grip.addEventListener("pointerdown", function (e) {
    if (e.button) return;
    e.preventDefault(); take(); draw(); dragging = true; grip.setPointerCapture(e.pointerId); grip.focus({ preventScroll: true }); tell();
  });
  grip.addEventListener("pointermove", function (e) { if (dragging) { var n = nearest(e)[0]; if (n !== state.k) move(n); } });
  ["pointerup", "pointercancel", "lostpointercapture"].forEach(function (n) { grip.addEventListener(n, function () { dragging = false; }); });
  cv.addEventListener("pointerdown", function (e) {
    if (e.pointerType !== "mouse" || e.button) return;
    var n = nearest(e);
    if (n[1] < 500) { take(); move(n[0]); }
  });
  /* the blue words walk the path from its foot to its head; with less motion
     asked for, they go from one end to the other */
  go.addEventListener("click", function () {
    take();
    if (hand.still.matches) { state.k = state.k === nT - 1 ? 0 : nT - 1; tell(); draw(); return; }
    var from = state.c, t0 = 0;
    state.k = 0;
    raf = requestAnimationFrame(function step(now) {
      t0 = t0 || now;
      var u = Math.min(1, (now - t0) / 400);
      state.c = mix(from, 1, smooth(u * 2));
      state.k = u * (nT - 1);
      draw();
      if (u < 1) raf = requestAnimationFrame(step); else { raf = 0; tell(); }
    });
  });

  colours();
  size();
  new MutationObserver(function () { colours(); draw(); }).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
  if (window.ResizeObserver) new ResizeObserver(function () { if (size()) draw(); }).observe(stage);
  else addEventListener("resize", function () { if (size()) draw(); });
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { measure(); stop = -1; draw(); });

  /* one thing at a time: the eye comes down, the relief stands still for a
     moment, and the point climbs the path and rests at its head */
  h = hand.follow(stage, {
    whole: true, span: .65,
    set: function (p) {
      state.c = hand.part(p, .02, .43);
      state.k = hand.part(p, .48, .96) * (nT - 1);
      draw();
    }
  });
})();
