/* ---- the last scene: the globe the page opened with, unrolled into its Equal
   Earth map as the reader scrolls to the end. The marks, the works they belong
   to and the field its contours are drawn from are the ones the globe already
   holds; nothing is copied into the page for this.

   A sphere's parallels are circles. Unrolling bends each one straight: at
   curvature k a point at longitude l from the middle stands at
   sin(k l) / k across and cos(k l) deep, so at k = 1 it is the globe seen from
   far away, at k = 0 it is flat, and in between it is a sheet whose far side
   comes round the edge into view. A parallel's length eases from the sphere's
   to the one Equal Earth gives it, and so does its height. The projection is
   the published formula (Savric, Patterson and Jenny, 2018), written here
   because atlas.js, which has its own, is not loaded on this page. One canvas,
   drawn only when something changes. ---- */
(function () {
  "use strict";
  var sec = document.getElementById("flat"), host = document.getElementById("atlasmini");
  if (!sec || !host || !window.hand) return;
  var map = sec.querySelector(".fa-map"), cv = map.querySelector("canvas"), tip = map.querySelector(".fa-tip"), link = tip.querySelector("a");
  var g = cv.getContext && cv.getContext("2d"), names = [].slice.call(sec.querySelectorAll(".fa-b"));
  if (!g) return;
  function json(id) { try { return JSON.parse(document.getElementById(id).textContent); } catch (e) { return null; } }

  var A1 = 1.340264, A2 = -0.081106, A3 = 0.000893, A4 = 0.003796, MER = (+sec.getAttribute("data-meridian") || 0) * Math.PI / 180, D2R = Math.PI / 180;
  /* a point of the sphere, with everything about it that no frame changes:
     its longitude from the middle, and its parallel's half length for each
     radian and height, on the sphere and on the map */
  function at(lat, l) {
    var t = Math.asin(Math.sqrt(3) / 2 * Math.sin(lat)), t2 = t * t, t6 = t2 * t2 * t2;
    return { l: l, r0: Math.cos(lat), r1: 2 * Math.sqrt(3) * Math.cos(t) / (3 * (A1 + 3 * A2 * t2 + t6 * (7 * A3 + 9 * A4 * t2))),
      y0: Math.sin(lat), y1: t * (A1 + A2 * t2 + t6 * (A3 + A4 * t2)), x: 0, y: 0, z: 1 };
  }
  function of(x, y, z) {
    var m = Math.sqrt(x * x + y * y + z * z) || 1, l = Math.atan2(x, z) - MER;
    return at(Math.asin(Math.max(-1, Math.min(1, y / m))), l - 2 * Math.PI * Math.round(l / (2 * Math.PI)));
  }
  var TOP = at(Math.PI / 2, 0).y1, SIDE = Math.PI * at(0, 0).r1;

  var marks = (host.getAttribute("data-pts") || "").split(";").map(function (s) {
    var f = s.split(","), p = of(+f[0], +f[1], +f[2]); p.ring = f[3].charAt(0) === "c"; p.d = -1; return p;
  });
  var J = json("atlasmini-docs") || {}, docs = J.docs || [], n = 0;
  (J.own || "").split(",").forEach(function (s) { var t = s.split("*"); for (var i = 0; i < (+t[1] || 1) && n < marks.length; i++) marks[n++].d = +t[0]; });

  function run(list) { return list.map(function (q) { return at(q[0], q[1]); }); }
  function span(a, b, step, f) { var out = []; for (var v = a; v <= b + 1e-9; v += step) out.push(f(v * D2R)); return run(out); }
  var parallels = [-60, -30, 0, 30, 60].map(function (la) { return span(-180, 180, 4, function (l) { return [la * D2R, l]; }); });
  var meridians = [-150, -120, -90, -60, -30, 0, 30, 60, 90, 120, 150].map(function (lo) { return span(-90, 90, 4, function (la) { return [la, lo * D2R]; }); });
  var bounds = (host.getAttribute("data-zones") || "").split(",").map(function (y) { var la = Math.asin(+y); return span(-180, 180, 4, function (l) { return [la, l]; }); });
  var limb = span(-90, 90, 2, function (la) { return [la, 0]; });

  /* the globe's own density field, walked once for its contours. Each piece
     is two ends; the fourth, eighth, twelfth and sixteenth levels are heavier,
     as they are on the globe */
  var fine = [], main = [], jobs = [];
  /* in pieces, each a few thousandths of a second or less, since the reader is
     scrolling when this is wanted. A job is called until it says it is done */
  function work(ms) {
    var t0 = performance.now();
    while (jobs.length) { if (jobs[0]()) jobs.shift(); if (performance.now() - t0 > ms) break; }
    return !jobs.length;
  }
  function field() {
    var P = json("atlasmini-field"); if (!P || !P.d) return;
    var w = P.n, h = P.m, bin = atob(P.d), v = [], thin = [], thick = [], i, j, k;
    for (j = 0; j <= h; j++) { var sum = 0, row = []; for (i = 0; i < w; i++) { sum = sum + bin.charCodeAt(j * w + i) & 255; row.push(sum / P.scale); } row.push(row[0]); v.push(row); }
    j = 0;
    /* a row of the grid at a time */
    function cells() { for (i = 0; i < w; i++) {
      var c = [[i, j], [i, j + 1], [i + 1, j + 1], [i + 1, j]], u = c.map(function (q) { return v[q[1]][q[0]]; });
      var lo = Math.max(1, Math.ceil(Math.min.apply(null, u))), hi = Math.min(17, Math.floor(Math.max.apply(null, u)));
      for (var L = lo; L <= hi; L++) {
        var cut = [];
        for (k = 0; k < 4; k++) {
          var a = u[k], b = u[k + 1 & 3], p = c[k], q = c[k + 1 & 3];
          if (a < L === b < L) continue;
          var f = (L - a) / (b - a), lon = 2 * Math.PI * (p[0] + f * (q[0] - p[0])) / w - MER;
          cut.push([Math.PI * ((p[1] + f * (q[1] - p[1])) / h - 0.5), lon - 2 * Math.PI * Math.round(lon / (2 * Math.PI))]);
        }
        if (cut.length === 4 && u[0] >= L !== (u[0] + u[1] + u[2] + u[3]) / 4 >= L) cut.unshift(cut.pop());
        for (k = 0; k + 1 < cut.length; k += 2) if (Math.abs(cut[k][1] - cut[k + 1][1]) < 1) (L % 4 ? thin : thick).push(cut[k], cut[k + 1]);
      }
    }
    return ++j >= h; }
    jobs = [cells, whole(thin, function (l) { fine = l; }), whole(thick, function (l) { main = l; })];
  }
  /* the pieces, joined end to end into whole lines, so that no point is worked
     out twice in a frame. Two pieces that meet share the edge of the grid they
     cross, so their ends agree to the sixth place */
  function whole(ends, done) {
    var near = {}, used = [], lines = [], i = 0, n = 0;
    function name(q) { return q[0].toFixed(6) + " " + q[1].toFixed(6); }
    function on(line, end) {
      for (;;) {
        var next = near[name(end)].filter(function (j) { return !used[j >> 1]; })[0];
        if (next === undefined) return line;
        used[next >> 1] = 1; end = ends[next ^ 1]; line.push(end);
      }
    }
    return function () {
      var some = 0, l;
      for (; n < ends.length; n++) { if (some++ === 200) return false; l = name(ends[n]); (near[l] = near[l] || []).push(n); }
      if (some) return false;
      for (; i < ends.length; i += 2) if (!used[i >> 1]) {
        if (some > 200) return false;
        used[i >> 1] = 1;
        l = on([ends[i]], ends[i]).reverse().slice(0, -1).concat(on([ends[i], ends[i + 1]], ends[i + 1]));
        some += l.length; lines.push(l.map(function (q) { return at(q[0], q[1]); }));
      }
      done(packed(lines));
      return true;
    };
  }
  /* what a frame needs of each point, side by side in memory; f is 1 where a line begins */
  function packed(lines) {
    var n = lines.reduce(function (s, l) { return s + l.length; }, 0), i = 0, P = { n: n, f: new Uint8Array(n) };
    ["l", "r0", "r1", "y0", "y1"].forEach(function (c) { P[c] = new Float64Array(n); });
    lines.forEach(function (l) { l.forEach(function (q, j) { P.l[i] = q.l; P.r0[i] = q.r0; P.r1[i] = q.r1; P.y0[i] = q.y0; P.y1[i] = q.y1; P.f[i++] = j ? 0 : 1; }); });
    return P;
  }
  /* a line leaves off where it goes round the edge */
  function walk(P) {
    var on = false, flat = k < 1e-4, i, a, z, r;
    for (i = 0; i < P.n; i++) {
      a = k * P.l[i];
      if (P.f[i]) on = false;
      if (a > 1.5707963 || a < -1.5707963) { on = false; continue; }
      r = S * (P.r0[i] + (P.r1[i] - P.r0[i]) * e);
      z = cx + r * (flat ? P.l[i] : Math.sin(a) / k); a = cy - S * (P.y0[i] + (P.y1[i] - P.y0[i]) * e);
      if (on) g.lineTo(z, a); else g.moveTo(z, a);
      on = true;
    }
  }

  var p = 1, W = 0, H = 0, dpr = 1, S = 1, cx = 0, cy = 0, small = false, lit = -1, C = {};
  /* one place for the arithmetic of a frame */
  var k = 0, e = 1;
  function put(q) {
    var r = q.r0 + (q.r1 - q.r0) * e, a = k * q.l;
    q.x = cx + S * r * (k < 1e-4 ? q.l : Math.sin(a) / k); q.y = cy - S * (q.y0 + (q.y1 - q.y0) * e); q.z = Math.cos(a);
    return q;
  }
  function trace(list) {
    var on = false;
    for (var i = 0; i < list.length; i++) {
      var q = put(list[i]);
      if (q.z < 0) { on = false; continue; }
      if (on) g.lineTo(q.x, q.y); else g.moveTo(q.x, q.y);
      on = true;
    }
  }
  function ink(name, width, alpha) { g.strokeStyle = C[name]; g.lineWidth = width; g.globalAlpha = alpha; g.stroke(); g.globalAlpha = 1; }
  var near = false, level = [];
  function draw() {
    if (!W || !near) return;
    var i, half = Math.PI / 2;
    /* one value bends the parallels straight and sets their lengths */
    k = 1 - p; e = p;
    g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, W, H);
    g.lineCap = g.lineJoin = "round";
    /* the edge: the sphere's limb while the far side is still behind it, and
       the seam once the whole sheet faces us */
    var edge = k > 0.5 ? half / k : Math.PI, left = [], right = [];
    limb.forEach(function (m) { m.l = -edge; put(m); left.push([m.x, m.y]); m.l = edge; put(m); right.unshift([m.x, m.y]); });
    g.beginPath(); left.concat(right).forEach(function (m, j) { if (j) g.lineTo(m[0], m[1]); else g.moveTo(m[0], m[1]); }); g.closePath();
    g.fillStyle = C.accent; g.globalAlpha = C.night ? 0.045 : 0.035; g.fill(); g.globalAlpha = 1; ink("accent", 1.3, C.night ? 0.62 : 0.7);
    /* the divided circle of the globe goes as the globe does */
    if (p < 0.3) {
      g.beginPath();
      for (i = 0; i < 72; i++) { var t = i * Math.PI / 36, r = S + 9, l = i % 6 ? 5 : 9; g.moveTo(cx + Math.sin(t) * r, cy - Math.cos(t) * r); g.lineTo(cx + Math.sin(t) * (r + l), cy - Math.cos(t) * (r + l)); }
      ink("ink-3", 0.9, (1 - p / 0.3) * 0.8);
    }
    g.beginPath(); parallels.forEach(trace); meridians.forEach(trace); ink("ink", 0.6, C.night ? 0.13 : 0.14);
    [[fine, 0.65, C.night ? 0.34 : 0.4], [main, 0.95, C.night ? 0.58 : 0.62]].forEach(function (s) {
      g.beginPath(); if (s[0].n) walk(s[0]); ink("accent", s[1], s[2]);
    });
    g.beginPath(); bounds.forEach(trace); ink("ink", 1.1, C.night ? 0.62 : 0.6);
    var rad = small ? 0.95 : 1.55, sets = [[], [], []];
    marks.forEach(function (m) { put(m); if (m.z > 0.02) sets[m.d === lit && lit >= 0 ? 2 : m.ring ? 1 : 0].push(m); });
    sets.forEach(function (set, j) {
      if (!set.length) return;
      var rr = j === 2 ? rad + (small ? 1.2 : 1.6) : rad;
      g.beginPath(); set.forEach(function (m) { g.moveTo(m.x + rr, m.y); g.arc(m.x, m.y, rr, 0, 6.2832); });
      if (j === 1) ink("ink", 0.85, lit >= 0 ? 0.3 : 0.66);
      else { g.fillStyle = j ? C.accent : C.ink; g.globalAlpha = j ? 1 : lit >= 0 ? 0.36 : 0.82; g.fill(); g.globalAlpha = 1; }
    });
    /* each name keeps level with the middle of its band as the band moves */
    names.forEach(function (b, i) { b.style.setProperty("--dy", small ? "0px" : (level[i] * (1 - e)).toFixed(1) + "px"); });
  }

  function size() {
    var w = map.clientWidth, h = map.clientHeight, r = Math.min(2, window.devicePixelRatio || 1);
    if (!w || !h) return;
    W = w; H = h; dpr = r; small = w < 640; cv.width = Math.round(w * r); cv.height = Math.round(h * r);
    var gutter = small ? 0 : Math.max.apply(null, names.map(function (b) { return b.offsetWidth; })) + 28;
    S = Math.min((w - gutter - 4) / (2 * SIDE), (h - 8) / (2 * TOP)); cx = gutter + (w - gutter) / 2; cy = h / 2;
    /* each name stands level with the middle of its band's height on the map */
    var y = [Math.PI / 2].concat((host.getAttribute("data-zones") || "").split(",").map(function (v) { return Math.asin(+v); }), -Math.PI / 2).map(function (la) { return at(la, 0); });
    names.forEach(function (b, i) {
      var globe = cy - S * (y[i].y0 + y[i + 1].y0) / 2, flat = cy - S * (y[i].y1 + y[i + 1].y1) / 2;
      level[i] = globe - flat; b.style.top = small ? "" : flat.toFixed(1) + "px";
    });
  }
  function colours() {
    var st = getComputedStyle(sec);
    ["ink", "ink-3", "accent", "paper"].forEach(function (c) { C[c] = st.getPropertyValue("--" + c).trim(); });
    g.fillStyle = "#000"; g.fillStyle = C.paper; C.night = parseInt(g.fillStyle.slice(1, 3), 16) < 128;
  }

  /* a mark can be asked which piece it belongs to, and pressed to open it */
  function nearest(ev) {
    var r = cv.getBoundingClientRect(), x = ev.clientX - r.left, y = ev.clientY - r.top, best = null, d2 = ev.pointerType === "touch" ? 484 : 196;
    marks.forEach(function (m) { var a = m.x - x, b = m.y - y, d = a * a + b * b; if (m.z > 0.02 && d < d2 && docs[m.d]) { d2 = d; best = m; } });
    return best;
  }
  function light(m) {
    var to = m ? m.d : -1;
    if (to !== lit) { lit = to; draw(); }
    cv.style.cursor = m ? "pointer" : "";
    tip.hidden = !m;
    if (!m) return;
    link.textContent = docs[to].t; link.href = docs[to].u;
    tip.style.left = Math.max(0, Math.min(W - tip.offsetWidth, m.x + 12)) + "px";
    tip.style.top = (m.y - tip.offsetHeight - 10 < 0 ? m.y + 12 : m.y - tip.offsetHeight - 10) + "px";
  }
  map.addEventListener("pointermove", function (ev) { if (ev.pointerType !== "touch" && ev.target === cv) light(nearest(ev)); });
  map.addEventListener("pointerleave", function (ev) { if (ev.pointerType !== "touch") light(null); });
  /* a finger's first press names the piece, its name opens it */
  cv.addEventListener("click", function (ev) {
    var m = nearest(ev), named = m && m.d === lit;
    light(m);
    if (named) location.href = docs[m.d].u;
  });

  sec.classList.add("fa-live");
  colours(); size();
  /* it lingers at the middle, where the far side comes round the edge into view */
  var way = hand.pace([[0.02, 0, 0], [0.48, 0.5, 0.85], [0.94, 1, 0]]);
  hand.follow(map, { whole: true, span: 0.64, set: function (v) { p = way(v); if (lit >= 0) light(null); draw(); } });
  if (window.ResizeObserver) new ResizeObserver(function () { size(); draw(); }).observe(map);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { size(); draw(); });
  new MutationObserver(function () { colours(); draw(); }).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
  /* nothing is worked out or drawn until the reader is two windows away */
  function later(f) { if (window.requestIdleCallback) requestIdleCallback(f, { timeout: 60 }); else setTimeout(f, 16); }
  function piece() { if (!jobs.length) return; if (work(4)) draw(); else later(piece); }
  /* and it is all done at once for a reader who has jumped here, or prints */
  function come(now) {
    var first = !near;
    if (first) { near = true; field(); }
    if (now) { if (first || jobs.length) { work(Infinity); draw(); } }
    else if (first) { if (jobs.length) later(piece); else draw(); }
  }
  if (window.IntersectionObserver) new IntersectionObserver(function (es, io) {
    if (es.some(function (e) { return e.isIntersecting; })) { io.disconnect(); come(es.some(function (e) { return e.boundingClientRect.top < innerHeight; })); }
  }, { rootMargin: "200% 0px" }).observe(map); else come(true);
  addEventListener("beforeprint", function () { come(true); });
})();
