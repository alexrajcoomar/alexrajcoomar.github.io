/* ---- the audit readings can be chosen. A reading is a tree; choosing one
   puts its score, its verdict and its name beside the wood, and the wood
   lights that tree. The page already holds all four, so nothing is computed
   here. ---- */
(function () {
  var sec = document.getElementById("audit"), trees = sec ? [].slice.call(sec.querySelectorAll(".wd-t")) : [];
  if (!trees.length) return;
  var fig = sec.querySelector(".ex-fig b"), say = sec.querySelector(".ex-v");
  sec.querySelector(".wd-box").setAttribute("role", "group");
  trees.forEach(function (t, i) {
    var b = document.createElement("button"), words = [].slice.call(t.children);
    b.type = "button"; b.className = "wd-b";
    b.setAttribute("aria-label", words.map(function (e) { return e.textContent; }).reverse().join(": "));
    b.setAttribute("aria-pressed", String(t.classList.contains("on")));
    words.forEach(function (e) { e.setAttribute("aria-hidden", "true"); });
    t.appendChild(b);
    b.addEventListener("click", function () {
      if (t.classList.contains("on")) return;
      trees.forEach(function (o) { var on = o === t; o.classList.toggle("on", on); o.lastChild.setAttribute("aria-pressed", String(on)); });
      fig.textContent = words[0].textContent;
      say.textContent = t.dataset.say;
      sec.dispatchEvent(new CustomEvent("reading"));
    });
    b.addEventListener("keydown", function (e) {
      var to = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
      if (!to || !trees[i + to]) return;
      e.preventDefault(); trees[i + to].lastChild.focus(); trees[i + to].lastChild.click();
    });
  });
})();

/* ---- the forest behind the audit readings. One filing 256 ways, each of its
   eight ratios as filed or set to neutral, stands as one mountain: a version's
   place is its rank by score and the tip of its tree is its score, on the one
   scale the cut-off line shares. Two canvases hold the same trees, one dark and
   one lit; the lit one is clipped at the line, so moving the cut-off redraws
   nothing. The page already holds four readings and two lines; without this
   they stand on stems. ---- */
(function () {
  var sec = document.getElementById("audit"), box = sec && sec.querySelector(".wd-box"), src = document.getElementById("wd-data");
  if (!box || !src || !window.CanvasRenderingContext2D || !window.Path2D || !window.hand) return;
  var D = JSON.parse(src.textContent), STD = D.cuts[1], LOW = D.cuts[0], TOP = D.scale[0], FOOT = D.scale[1];
  var MIN = -2.9, MAX = -1.4, scene = sec.querySelector(".scene"), still = window.hand.still;
  function el(tag, cls, parent) { var e = document.createElement(tag); if (cls) e.className = cls; if (parent) parent.appendChild(e); return e; }
  var plate = el("div", "wood");
  plate.setAttribute("aria-hidden", "true"); sec.insertBefore(plate, sec.firstChild);
  var seed;
  function rnd() { seed = (seed * 16807) % 2147483647; return seed / 2147483647; }
  function rgb(h) { h = h.trim().replace("#", ""); if (h.length === 3) h = h.replace(/./g, "$&$&"); return [0, 2, 4].map(function (i) { return parseInt(h.substr(i, 2), 16); }); }
  function mix(a, b, t) { return a.map(function (v, i) { return v + (b[i] - v) * t; }); }
  function css(c, a) { return "rgba(" + c.map(Math.round).join(",") + "," + (a === undefined ? 1 : a) + ")"; }

  /* ---- the versions. R: [ratio, weight, as filed, neutral, name]; bit i of a
     version means ratio i is neutral. Version 0 is the filing as filed: it is
     the first great tree, and the other 255 are the mountain ---- */
  var R = D.ratios, BIT = {}, NAME = {};
  R.forEach(function (q, i) { BIT[q[0]] = 1 << i; NAME[q[0]] = q[4]; });
  function score(h) { return R.reduce(function (m, q, i) { return m + q[1] * (h >> i & 1 ? q[3] : q[2]); }, D["const"]); }
  function pop(h) { var n = 0; while (h) { n += h & 1; h >>= 1; } return n; }
  var ALL = [], h; for (h = 0; h < 1 << R.length; h++) ALL.push({ h: h, k: pop(h), s: score(h), f: h * 0.618034 % 1 });
  var MOUNT = ALL.slice(1).sort(function (a, b) { return b.s - a.s; });
  var held = {};
  function heldMask() { var m = 0; for (var k in held) if (held[k]) m |= BIT[k]; return m; }
  function kept(t, m) { return (t.h & m) === m; }
  function flagged(v, m) { var n = 0, of = 0; ALL.forEach(function (t) { if (kept(t, m)) { of++; if (t.s > v) n++; } }); return [n, of]; }

  /* a conifer as paths, so one shape serves the dark tree and the lit one:
     boughs at uneven heights, each a drooping curve feathered with needles.
     deep is how far under the tip the boughs run before the plain stem */
  function shape(t, deep) {
    var x = t.x, top = t.top, hh = t.foot - top, half = t.half, step = t.step, y = step * 0.8, lean, body = new Path2D(), lit = new Path2D(), shade = new Path2D();
    seed = 20270104 + t.h * 7919; lean = (rnd() - 0.5) * 0.02;
    while (y < Math.min(hh, deep)) {
      var reach = half * Math.min(1, Math.pow(y / (half * (t.fat || 4.6)), 0.78));
      for (var s = -1; s < 2; s += 2) {
        if (rnd() < 0.07) continue;
        var len = Math.max(1.2, reach * (0.52 + 0.62 * rnd())), drop = len * (0.3 + 0.32 * rnd()), by = top + y + (rnd() - 0.5) * step;
        var ex = x + s * len + lean * (by - top), ey = by + drop, th = Math.max(1.4, len * 0.34), xm = x + s * len * 0.5, ym = by + drop * 0.2, ndl = s > 0 ? lit : shade;
        body.moveTo(x, by - 1); body.quadraticCurveTo(x + s * len * 0.5, by + drop * 0.2, ex, ey);
        body.quadraticCurveTo(x + s * len * 0.55, by + drop * 0.75 + th, x, by + th * 1.25); body.closePath();
        ndl.moveTo(x, by); ndl.quadraticCurveTo(xm, ym, ex, ey);
        var many = Math.max(2, Math.round(len / 2.9));
        for (var n = 1; n <= many; n++) {
          var u = n / (many + 0.4), v = 1 - u, px = v * v * x + 2 * v * u * xm + u * u * ex, py = v * v * by + 2 * v * u * ym + u * u * ey;
          var nl = (0.1 + 0.16 * rnd()) * len * (1.15 - 0.6 * u) + 1.4;
          ndl.moveTo(px, py); ndl.lineTo(px + s * nl * (0.25 + 0.5 * rnd()), py + nl * (0.55 + 0.4 * rnd()));
        }
      }
      y += step * (0.62 + 0.8 * rnd()) * (0.9 + 0.25 * y / hh);
    }
    return { body: body, lit: lit, shade: shade };
  }
  /* the stem is drawn on the context itself: it opens with a short level stroke
     at the tip, which is how the audit reads each tree's score off the canvas */
  function paintTree(g, t, P, fill, ink, a, lw, tip) {
    var x = t.x, top = t.top, foot = t.foot, w = t.half * 0.2 + 1;
    g.fillStyle = fill; g.beginPath(); g.moveTo(x - 0.55, top); g.lineTo(x + 0.55, top); g.lineTo(x + w, foot); g.lineTo(x - w, foot); g.closePath(); g.fill();
    g.fill(P.body);
    if (a > 0) [[P.shade, 0.5], [P.lit, 1]].forEach(function (q) {
      var fade = g.createLinearGradient(0, top, 0, Math.min(foot, top + 300));
      fade.addColorStop(0, css(ink, a * q[1])); fade.addColorStop(0.5, css(ink, a * q[1] * 0.62)); fade.addColorStop(1, css(ink, 0));
      g.strokeStyle = fade; g.lineWidth = lw; g.stroke(q[0]);
    });
    var lead = Math.max(5, Math.min(13, (foot - top) * 0.05));
    g.strokeStyle = css(ink, tip); g.lineWidth = Math.max(0.8, lw); g.beginPath(); g.moveTo(x, top); g.lineTo(x, top + lead); g.stroke();
  }
  function column(g, t, c, fadeFrom) {
    var b = g.createLinearGradient(0, t.top, 0, t.foot), at = Math.max(0, Math.min(0.98, (fadeFrom - t.top) / (t.foot - t.top)));
    b.addColorStop(0, css(c)); b.addColorStop(at, css(c)); b.addColorStop(1, css(c, 0)); return b;
  }
  /* depth is only dress: the more ratios are neutral, the farther the tree */
  function version(g, t, P, C, mask, lit) {
    var d = Math.max(0, t.k - 1) / 7, n = 1 - d;
    if (!kept(t, mask)) { paintTree(g, t, P, css(mix(C.far, C.mist, 0.6), C.night ? 0.22 : 0.34), C.ink, C.night ? 0.03 : 0.06, 0.6, C.night ? 0.1 : 0.2); return; }
    if (!lit) {
      var dark = C.night ? mix(mix(C.far, C.ink, 0.14), C.near, 0.12 + 0.88 * Math.pow(n, 0.75)) : mix(mix(C.paper, C.far, 0.6), C.near, Math.pow(n, 1.2));
      paintTree(g, t, P, column(g, t, dark, G.floor - 70), C.night ? C.ink : mix(C.paper, C.ink, 0.8), C.night ? 0.12 + 0.2 * n : 0.1 + 0.14 * n, 0.65, C.night ? 0.42 - 0.24 * d : 0.7 - 0.34 * d);
      return;
    }
    var crown = C.night ? mix(C.ink, C.far, 0.1 * d) : mix(C.navy, C.paper, 0.02 + 0.2 * d);
    var f = g.createLinearGradient(0, t.top, 0, t.top + 260);
    f.addColorStop(0, css(C.night ? mix(crown, C.white, 0.5) : crown)); f.addColorStop(0.3, css(C.night ? mix(crown, C.far, 0.5) : mix(crown, C.paper, 0.1)));
    f.addColorStop(1, css(C.night ? mix(crown, C.far, 0.78) : mix(crown, C.paper, 0.32)));
    paintTree(g, t, P, f, C.night ? C.white : mix(C.navy, [0, 0, 0], 0.5), C.night ? 0.9 - 0.3 * d : 0.85 - 0.2 * d, 0.9, 1);
  }

  /* ---- soft noise for the low mist. Texture only. ---- */
  var MIST = null, misted = {};
  function mistOf(color) {
    var key = color.map(Math.round).join(",");
    if (misted[key]) return misted[key];
    if (!MIST) {
      var w = 512, ht = 64, cell = 64, row = 16, cols = w / cell, N = [];
      MIST = el("canvas"); MIST.width = w; MIST.height = ht;
      var mx = MIST.getContext("2d"), im = mx.createImageData(w, ht); seed = 97;
      for (var i = 0; i < cols * (ht / row + 2); i++) N.push(rnd());
      for (var y = 0; y < ht; y++) for (var x = 0; x < w; x++) {
        var fx = x / cell, fy = y / row, ix = fx | 0, iy = fy | 0, u = fx - ix, v = fy - iy; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v);
        var p = N[iy * cols + ix], q = N[iy * cols + (ix + 1) % cols], r = N[(iy + 1) * cols + ix], t = N[(iy + 1) * cols + (ix + 1) % cols];
        var o = (y * w + x) * 4; im.data[o] = im.data[o + 1] = im.data[o + 2] = 255;
        im.data[o + 3] = Math.max(0, Math.min(255, ((p + (q - p) * u + (r - p) * v + (p - q - r + t) * u * v) * 1.7 - 0.35) * Math.sin(Math.PI * y / ht) * 255));
      }
      mx.putImageData(im, 0, 0);
    }
    var c = el("canvas"); c.width = MIST.width; c.height = MIST.height;
    var g = c.getContext("2d"); g.drawImage(MIST, 0, 0); g.globalCompositeOperation = "source-in"; g.fillStyle = css(color); g.fillRect(0, 0, c.width, c.height);
    return (misted[key] = c);
  }

  function palette() {
    var st = getComputedStyle(sec), v = function (k) { return rgb(st.getPropertyValue(k)); };
    var c = { sky: v("--wood-sky"), far: v("--wood-far"), near: v("--wood-near"), ink: v("--wood-line"), ground: v("--wood-foot"), paper: v("--paper"), accent: v("--accent"), white: [238, 244, 255], navy: [20, 36, 70] };
    c.night = c.paper[0] < 128; c.mist = c.night ? mix(c.far, c.ink, 0.12) : mix(c.paper, c.far, 0.3);
    return c;
  }

  /* ---- where everything stands ---- */
  var G = null, pal = null, HALF = [30, 24, 20, 17, 14.5, 12.5, 11, 9.5, 8.5], STEP = [9, 8.6, 7.8, 7, 6.4, 5.8, 5.4, 5, 4.8];
  function Y(s) { return G.boxTop + (TOP - s) / (TOP - FOOT) * G.boxH; }
  function measure() {
    var sr = sec.getBoundingClientRect();
    plate.style.height = Math.round(scene.getBoundingClientRect().bottom - sr.top) + "px";
    var r = plate.getBoundingClientRect(), b = box.getBoundingClientRect(), o = box.querySelector(".wd").getBoundingClientRect();
    if (!r.width || !r.height) return false;
    G = { W: r.width, H: r.height, boxTop: b.top - r.top, boxH: b.height, boxLeft: b.left - r.left, floor: b.bottom - r.top, small: r.width < 760 };
    G.xs = o.left - r.left + o.width * 0.625;
    var srRight = scene.getBoundingClientRect().right;
    var hm = sec.closest(".home"), rail = hm && hm.querySelector(".descent-globe");
    var railEdge = rail && rail.getBoundingClientRect().left > b.left ? rail.getBoundingClientRect().left - 18 : srRight;
    var rightLim = Math.min(r.right, srRight, railEdge);
    box.style.setProperty("--out", Math.max(0, rightLim - b.right) + "px");
    return true;
  }
  /* the highest at the summit, each next one on the flank that has used less of
     its room; a third of a space sideways by its version, so it is no fence */
  function lay() {
    var sp = G.W / (MOUNT.length - 1), L = G.xs, Rt = G.W - G.xs, nl = 0, nr = 0, k = Math.max(0.34, Math.min(1.35, G.W / 1440));
    MOUNT.forEach(function (t, i) {
      var x = G.xs;
      if (i) x = (nl + 1) / L <= (nr + 1) / Rt ? G.xs - ++nl * sp : G.xs + ++nr * sp;
      t.x = x + (t.f * 2 - 1) * sp / 3; t.top = Y(t.s); t.foot = G.floor + 14; t.fat = 3;
      t.half = HALF[t.k] * Math.pow(k, 0.8) * (0.75 + 0.55 * t.f); t.step = STEP[t.k] * Math.max(0.62, Math.min(1.2, k));
    });
  }
  function sized(cls, x, y, w, hh, mark) {
    var c = el("canvas", cls), q = Math.min(2, window.devicePixelRatio || 1, Math.sqrt(7e6 / (w * hh)));
    c.width = Math.round(w * q); c.height = Math.round(hh * q);
    c.style.cssText = "left:" + x + "px;top:" + y + "px;width:" + w + "px;height:" + hh + "px";
    if (mark) c.setAttribute("data-wood", "");
    var g = c.getContext("2d"); g.setTransform(q, 0, 0, q, -x * q, -y * q);
    return [c, g];
  }

  /* ---- the four great trees, on their own two sheets above the mountain, so
     choosing a reading redraws these alone ---- */
  var near = [];
  function great() {
    var r = plate.getBoundingClientRect(), C = pal, mask = heldMask();
    var y0 = Math.max(0, G.boxTop - 60), a = sized("wd-near", 0, y0, G.W, G.floor + 76 - y0, true), b = sized("wd-near wd-lit", 0, y0, G.W, G.floor + 76 - y0, true);
    var trees = [].slice.call(box.querySelectorAll(".wd-t"));
    var w = box.querySelector(".wd").clientWidth;
    /* a number with the mountain behind it: there the trees leave off round its figures */
    trees.map(function (e) {
      var b = e.querySelector("b"), q = b.getBoundingClientRect(), x = q.left - r.left + q.width / 2, y = q.bottom - r.top;
      return [b, MOUNT.some(function (t) { return Math.abs(t.x - x) < q.width / 2 && t.top < y; })];
    }).forEach(function (n) { n[0].classList.toggle("in", n[1]); });
    trees.forEach(function (e, i) {
      var q = e.getBoundingClientRect(), on = e.classList.contains("on"), out = i === 0 && mask;
      var t = { h: -97 - i, x: q.left - r.left, top: q.top - r.top, foot: G.floor + 70, step: G.small ? 5 : 7 };
      t.half = Math.min(w / 9, 14 + (G.floor - t.top) * 0.085);
      var P = shape(t, 1e4);
      paintTree(a[1], t, P, column(a[1], t, out ? mix(C.near, C.far, 0.55) : C.near, G.floor), on ? C.accent : C.ink, out ? 0.35 : 1, G.small ? 0.7 : 0.8, 1);
      if (out) return;
      var f = b[1].createLinearGradient(0, t.top, 0, t.top + 300), crown = C.night ? mix(C.ink, C.white, 0.3) : C.navy;
      f.addColorStop(0, css(crown)); f.addColorStop(1, css(mix(crown, C.night ? C.far : C.paper, 0.6)));
      paintTree(b[1], t, P, f, on ? C.accent : C.night ? C.white : mix(C.navy, [0, 0, 0], 0.5), 1, 0.9, 1);
    });
    near.forEach(function (c) { c.remove(); });
    near = [a[0], b[0]]; near.forEach(function (c) { plate.appendChild(c); });
    place();
  }

  /* ---- the mountain, drawn in short pieces so no task is long ---- */
  var job = 0, far = [], last = "";
  function plateSize() { return plate.offsetWidth + "x" + scene.offsetHeight + "x" + box.offsetHeight; }
  function later(f) { if (window.requestIdleCallback) requestIdleCallback(f, { timeout: 60 }); else setTimeout(f, 16); }
  function draw() {
    /* a reader who comes with the wood from Home finds it there at once */
    var now = sec.hasAttribute("data-now"); sec.removeAttribute("data-now");
    var id = ++job, C = palette(); if (isNaN(C.paper[0])) return;   /* no style sheet: the readings keep their stems */
    /* the caption speaks of the mountain from here on: it is shorter, and must
       be in its place before the scene is measured, or the scene is drawn twice */
    sec.classList.add("worded");
    if (!measure()) return;
    last = plateSize();
    lay();
    var mask = heldMask(), a = sized("wd-far", 0, 0, G.W, G.H, true), b = sized("wd-far wd-lit", 0, 0, G.W, G.H, true), steps = [];
    function both(f) { f(a[1], false); f(b[1], true); }
    var rank = function (k) {
      MOUNT.forEach(function (t) {
        if (t.k !== k) return;
        steps.push(function () { var P = shape(t, 250); version(a[1], t, P, C, mask, false); version(b[1], t, P, C, mask, true); });
      });
      /* air between the ranks: it pales what is already drawn, and only that */
      steps.push(function () {
        both(function (g, lit) {
          g.globalCompositeOperation = "source-atop";
          var mt = Y(STD), mg = g.createLinearGradient(0, mt, 0, G.floor);
          mg.addColorStop(0, css(C.mist, 0.03)); mg.addColorStop(1, css(C.mist, (C.night ? 0.14 : 0.2) * (lit ? 0.5 : 1)));
          g.fillStyle = mg; g.fillRect(0, 0, G.W, G.H);
          g.globalAlpha = (C.night ? 0.16 : 0.3) * (lit ? 0.4 : 1);
          g.drawImage(mistOf(C.mist), -(k * 173 % 512), Y(-1.9 - (8 - k) * 0.11), G.W + 512, 70);
          g.globalAlpha = 1; g.globalCompositeOperation = "source-over";
        });
      });
    };
    for (var k = 8; k >= 1; k--) rank(k);
    var i = 0;
    (function piece() {
      if (id !== job) return;
      var t0 = performance.now(), n = 0;
      while (i < steps.length && (now || (n++ < 10 && performance.now() - t0 < 10))) steps[i++]();
      if (i < steps.length) { later(piece); return; }
      finish(a, b, C);
    })();
  }
  function finish(a, b, C) {
    var g = a[1], W = G.W, H = G.H, fl = G.floor;
    /* the ground closes the scene into the page's paper */
    var gr = g.createLinearGradient(0, fl - 40, 0, Math.max(fl + 90, H));
    gr.addColorStop(0, css(C.ground, 0)); gr.addColorStop(0.3, css(C.ground, 0.55)); gr.addColorStop(0.65, css(C.ground, 1)); gr.addColorStop(1, css(C.ground, 1));
    g.fillStyle = gr; g.fillRect(0, fl - 40, W, H - fl + 40);
    var bg = b[1], er = bg.createLinearGradient(0, fl - 40, 0, fl + 14);
    er.addColorStop(0, "rgba(0,0,0,0)"); er.addColorStop(1, "#000");
    bg.globalCompositeOperation = "destination-out"; bg.fillStyle = er; bg.fillRect(0, fl - 40, W, H - fl + 40);
    /* where the words stand over the flank, its lit trees are dimmed, so the
       words can be read wherever the cut-off is left */
    var words = sec.querySelector(".ex-say"), wr = words && !G.small ? words.getBoundingClientRect().right - plate.getBoundingClientRect().left : 0;
    if (wr > 0 && wr < G.boxLeft + 40) {
      var dim = bg.createLinearGradient(wr - 10, 0, wr + 60, 0);
      dim.addColorStop(0, "rgba(0,0,0,0.86)"); dim.addColorStop(1, "rgba(0,0,0,0)");
      bg.fillStyle = dim; bg.fillRect(0, 0, W, H);
    }
    bg.globalCompositeOperation = "source-over";
    /* the sky goes in behind */
    g.globalCompositeOperation = "destination-over";
    var up = g.createLinearGradient(0, 0, 0, 170); up.addColorStop(0, css(C.paper, 1)); up.addColorStop(1, css(C.paper, 0));
    g.fillStyle = up; g.fillRect(0, 0, W, 170);
    if (!G.small) {
      var r = plate.getBoundingClientRect(), hm = sec.closest(".home").getBoundingClientRect(), mx = hm.right - r.left - (hm.width - sec.offsetWidth) * 0.36;
      var moon = g.createRadialGradient(mx, 175, 40, mx, 175, W * 0.52);
      moon.addColorStop(0, css(C.night ? mix(C.far, C.ink, 0.14) : C.paper, C.night ? 0.24 : 0.72));
      moon.addColorStop(0.45, css(C.night ? C.far : C.paper, C.night ? 0.12 : 0.35));
      moon.addColorStop(1, css(C.night ? C.far : C.paper, 0));
      g.fillStyle = moon; g.fillRect(0, 0, W, fl);
    }
    var s = g.createLinearGradient(0, 0, 0, H);
    s.addColorStop(0, css(C.paper, 1)); var at = Math.min(1, fl / H);   /* 1 while the page is still being laid out: it is drawn again then */
    s.addColorStop(0.28 * at, css(C.sky, 1)); s.addColorStop(at, css(C.far, 1)); s.addColorStop(1, css(C.ground, 1));
    g.fillStyle = s; g.fillRect(0, 0, W, H);
    g.globalCompositeOperation = "source-over";
    far.forEach(function (c) { c.remove(); });
    far = [a[0], b[0]]; plate.insertBefore(b[0], plate.firstChild); plate.insertBefore(a[0], b[0]);
    pal = C; sec.classList.add("wooded");
    great(); show(picked);
  }

  /* ---- the cut-off. The line, its words and the lit sheets all read this one
     number ---- */
  /* line is the cut-off that is printed and counted, to two places; pos is
     where the line stands, which follows the scroll without steps */
  var line = STD, pos = STD, told = null, mine = false, anim = 0, wide = matchMedia("(min-width:64rem)");
  var markup = box.querySelector(".wd-line"), say = box.querySelector(".wd-say"), twin = say.cloneNode(true), stdMark = box.querySelector(".wd-cut:not(.loose)"), grip = el("button", "wd-grip grip y", markup);
  grip.type = "button"; grip.setAttribute("role", "slider"); grip.setAttribute("aria-label", "The cut-off"); grip.setAttribute("aria-orientation", "vertical");
  grip.setAttribute("aria-valuemin", MIN.toFixed(2)); grip.setAttribute("aria-valuemax", MAX.toFixed(2));
  var said = el("p", "vh", sec); said.setAttribute("aria-live", "polite");
  function num(s) { return s.toFixed(2).replace("-", "\u2212"); }
  var H = null;
  function rest(v) { return v === STD ? "the standard cut-off" : v === LOW ? "the lower cut-off" : ""; }
  /* say holds the words above the line, twin the same words under it */
  twin.classList.add("wd-twin", "under"); twin.setAttribute("aria-hidden", "true"); say.parentNode.insertBefore(twin, say.nextSibling);
  [say, twin, stdMark, say.querySelector("i"), twin.querySelector("i")].forEach(function (e) { if (e) e.classList.add("word"); });
  function shown(e, on) { if (e) e.classList.toggle("off", !on); }
  /* where the line would cross one of the four scores it leaves off on one side
     of the number and goes on at the other, as a line on a chart does */
  var scores = [].slice.call(box.querySelectorAll(".wd-t b")), spans = null, rode = false;
  function gap() {
    if (!spans) {
      var l = markup.getBoundingClientRect(), b = box.getBoundingClientRect();
      if (!b.height) return;
      spans = scores.map(function (m) {
        var q = document.createRange(); q.selectNodeContents(m);
        var n = q.getBoundingClientRect();
        return { top: (n.top - b.top) / b.height * 100, foot: (n.bottom - b.top) / b.height * 100, left: n.left - l.left - 9, right: n.right - l.left + 9, mark: m, px: b.height / 100 };
      });
    }
    var y = (TOP - pos) / (TOP - FOOT) * 100, met = spans.filter(function (n) { var h = (n.foot - n.top) / 10; return y > n.top + h && y < n.foot - h; })[0];
    /* the chosen score stands beside the handle, where a broken line would read
       as handle, score, line: the score rides on the line there instead, and the
       line runs whole, clear of the handle's ring on a phone. Once the line and
       its words are over it, it is back on its tree */
    rode = false;
    spans.forEach(function (n) {
      var on = n.mark.parentNode.classList.contains("on"), head = n.top + (n.foot - n.top) / 10, up = 0;
      if (on && y > head) up = wide.matches && above() ? (head - y) * n.px - 1 : Math.max(0, (n.foot - y) * n.px + (wide.matches ? 2 : 11));
      n.mark.style.setProperty("--up", up.toFixed(1) + "px");
      if (up && met === n) met = null;
      rode = rode || up > 0;
    });
    markup.classList.toggle("gap", !!met);
    if (met) { markup.style.setProperty("--g0", met.left.toFixed(1) + "px"); markup.style.setProperty("--g1", met.right.toFixed(1) + "px"); }
  }
  function above() { return !wide.matches || pos >= STD - 0.05; }
  function regap() { spans = null; scores.forEach(function (m) { m.style.setProperty("--up", "0px"); }); gap(); }
  addEventListener("resize", regap);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(regap);
  function place() {
    box.style.setProperty("--ly", ((TOP - pos) / (TOP - FOOT) * 100).toFixed(3) + "%");
    /* on a laptop the words ride above the line once the line is clear of the
       number -1.95, which stands on the tip of the first tree; lower than
       that they go under the line, right of that number. The standard mark
       stands above its own line, where the words come to stand: there it
       gives way to them. Narrower, the words have a row of their own */
    var over = above();
    /* near the ground there is room for one line of words over the names */
    twin.classList.toggle("low", pos < FOOT + 0.32);
    gap();
    shown(say, over); shown(twin, !over); shown(stdMark, !wide.matches || (!over && !rode) || pos >= STD + 0.135);
    if (!over && !box.style.getPropertyValue("--w1")) {
      var t1 = box.querySelector(".wd-t b");
      if (t1) { var q1 = document.createRange(); q1.selectNodeContents(t1); var gb = grip.getBoundingClientRect();
        box.style.setProperty("--w1", Math.max(0, q1.getBoundingClientRect().right - (gb.left + gb.right) / 2).toFixed(1) + "px"); }
    }
    /* what the line is called, at either of the two known cut-offs. Close to
       one its name keeps its place, so the words above it do not move */
    var near = Math.abs(pos - STD) < Math.abs(pos - LOW) ? STD : LOW, name = line === near || (!(H && H.held) && Math.abs(pos - near) < 0.06) ? rest(near) : "";
    [say, twin].forEach(function (e) {
      var i = e.querySelector("i");
      if (i.textContent !== name) i.textContent = name;
      shown(i, line === near);
    });
    if (!G) return;
    var y = Y(pos);
    [].forEach.call(plate.querySelectorAll(".wd-lit"), function (c) {
      c.style.clipPath = "inset(0 0 " + Math.max(0, parseFloat(c.style.top) + parseFloat(c.style.height) - y).toFixed(2) + "px 0)";
    });
  }
  function words() {
    var n = flagged(line, heldMask());
    told = line;
    [say, twin].forEach(function (e) {
      e.querySelector("b").textContent = num(line);
      e.querySelector("span").textContent = n[0] + " of " + n[1] + " flagged";
    });
    /* a screen reader has the answer until the reader takes the line */
    grip.setAttribute("aria-valuenow", line.toFixed(2));
    grip.setAttribute("aria-valuetext", "Cut-off " + num(line) + (rest(line) ? ", " + rest(line) : "") + ": " + n[0] + " of " + n[1] + " versions flagged.");
    [].forEach.call(box.querySelectorAll(".wd-cut"), function (c, i) { c.classList.toggle("at", line === (i ? LOW : STD)); });
  }
  function set(v, going) {
    v = Math.max(MIN, Math.min(MAX, v)); line = Math.round(v * 100) / 100; pos = going ? v : line;
    place();
    if (line !== told) words();
  }
  function glide(v) {
    cancelAnimationFrame(anim);
    if (still.matches) { set(v); return; }
    var from = line, t0 = 0;
    anim = requestAnimationFrame(function step(now) {
      t0 = t0 || now; var k = Math.min(1, (now - t0) / 300);
      set(from + (v - from) * k * k * (3 - 2 * k), k < 1);
      if (k < 1) anim = requestAnimationFrame(step);
    });
  }
  sec.classList.add("handy");
  /* the line waits at the lower cut-off until it and its words are on screen,
     and is slowest as it passes the tip of the first tree, the filing as filed:
     there the filing stops being flagged. Then it comes to rest at the
     standard cut-off and stays for the last of the way */
  var way = window.hand.pace([[0.18, 0, 0], [0.58, (ALL[0].s - LOW) / (STD - LOW), 0.9], [0.93, 1, 0]]);
  H = window.hand.follow(box, { whole: true, span: 0.65, set: function (p) { set(LOW + (STD - LOW) * way(p), true); } });
  function take() { if (H.held) return; H.hold(); set(line); }
  grip.addEventListener("keydown", function (e) {
    var step = { ArrowUp: 0.01, ArrowRight: 0.01, ArrowDown: -0.01, ArrowLeft: -0.01, PageUp: 0.1, PageDown: -0.1 }[e.key];
    var to = step ? line + step : e.key === "Home" ? MIN : e.key === "End" ? MAX : null;
    if (to === null) return;
    e.preventDefault(); take(); cancelAnimationFrame(anim); set(to);
  });
  function drag(e) {
    if (e.button) return;
    e.preventDefault(); take(); cancelAnimationFrame(anim);
    var on = e.currentTarget, off = e.clientY - (box.getBoundingClientRect().top + (TOP - line) / (TOP - FOOT) * box.clientHeight);
    on.setPointerCapture(e.pointerId);
    function move(q) { set(TOP - (q.clientY - off - box.getBoundingClientRect().top) / box.clientHeight * (TOP - FOOT)); }
    function up() { on.removeEventListener("pointermove", move); on.removeEventListener("pointerup", up); on.removeEventListener("pointercancel", up); }
    on.addEventListener("pointermove", move); on.addEventListener("pointerup", up); on.addEventListener("pointercancel", up);
  }
  grip.addEventListener("pointerdown", drag); say.addEventListener("pointerdown", drag);
  var cap = sec.querySelector(".invite b");
  if (cap) {
    var go = el("button", "wd-go"); go.type = "button"; go.textContent = cap.textContent; cap.textContent = ""; cap.appendChild(go);
    go.addEventListener("click", function () { take(); glide(line === LOW ? STD : LOW); });
  }
  addEventListener("beforeprint", function () { var v = line; set(STD); addEventListener("afterprint", function () { set(v); }, { once: true }); });

  /* ---- one tree can be asked what it is: pointer, tap or arrow keys ---- */
  var SAYS = ["TATA", "SGI", "DSRI", "LVGI", "DEPI", "AQI", "SGAI", "GMI"];
  function words_(list) { return list.length < 2 ? list.join("") : list.slice(0, -1).join(", ") + " and " + list[list.length - 1]; }
  function cap1(s) { return s.charAt(0).toUpperCase() + s.slice(1); }
  function neutral(k) { return k === "TATA" ? "no accruals" : NAME[k] + " at 1"; }
  function holds(h) {
    var on = SAYS.filter(function (k) { return h & BIT[k]; });
    return !on.length ? "The filing as filed" : on.length === 8 ? "Every index at 1 and no accruals" : cap1(words_(on.map(neutral)));
  }
  function where(s) { return s > STD ? "over both cut-offs" : s > LOW ? "over " + num(LOW) + ", under " + num(STD) : "under both cut-offs"; }
  var picked = null, tip = el("p", "wd-tip", sec), hi = null;
  tip.hidden = true; tip.setAttribute("aria-hidden", "true");
  function show(t) {
    picked = t;
    if (hi) { hi.remove(); hi = null; }
    if (!t || !pal) { tip.hidden = true; return; }
    var r = plate.getBoundingClientRect(), foot = Math.max(t.top + 12, G.floor - 6), c = sized("wd-hi", t.x - t.half - 12, t.top - 8, t.half * 2 + 24, foot - t.top + 16, false);
    var u = { h: t.h, x: t.x, top: t.top, foot: foot, half: t.half, step: Math.max(t.step, 4.4), fat: 3 };
    paintTree(c[1], u, shape(u, 1e4), css(pal.night ? [6, 12, 26] : [222, 232, 248], 0.94), pal.accent, 1, 1.1, 1);
    hi = c[0]; plate.appendChild(hi);
    tip.textContent = "";
    el("b", "", tip).textContent = num(t.s);
    tip.appendChild(document.createTextNode(holds(t.h)));
    el("span", "", tip).textContent = kept(t, heldMask()) ? where(t.s) : "set aside: it keeps a ratio you set to neutral";
    tip.hidden = false;
    var sr = sec.getBoundingClientRect(), px = t.x + r.left - sr.left, py = Math.min(t.top, G.floor - 60) + r.top - sr.top;
    var w = tip.offsetWidth, left = px + 14; if (left + w > r.right - sr.left - 8) left = px - 14 - w;
    tip.style.left = Math.max(r.left - sr.left + 8, left) + "px"; tip.style.top = Math.max(8, py - tip.offsetHeight - 6) + "px";
  }
  function hit(x, y) {
    var best = null, near = 1e9;
    MOUNT.forEach(function (t) {
      var dx = Math.abs(x - t.x);
      if (!G || dx > (G.small ? 10 : 9) || y < t.top - 9 || y > G.floor - 6) return;
      var s = dx + Math.abs(y - t.top) * 0.2 + t.k * 0.4;
      if (s < near) { near = s; best = t; }
    });
    return best;
  }
  var key = el("button", "wd-key"); key.type = "button"; key.textContent = "Trees: use left and right";
  function point(e) {
    if (e.target.closest("a,button,p,h2,li,figcaption,summary,.wd-ctl,.wd-line,.wd-say")) { if (picked && e.pointerType === "mouse" && document.activeElement !== key) show(null); return; }
    var r = plate.getBoundingClientRect(), t = hit(e.clientX - r.left, e.clientY - r.top);
    if (t !== picked) show(t);
  }
  sec.addEventListener("pointermove", function (e) { if (e.pointerType === "mouse") point(e); });
  sec.addEventListener("pointerdown", function (e) { if (e.pointerType !== "mouse") point(e); });
  sec.addEventListener("pointerleave", function (e) { if (e.pointerType === "mouse" && document.activeElement !== key) show(null); });
  /* the keyboard's way in: one stop, shown when it has focus, then left and right */
  function walk(t) { show(t); said.textContent = "Score " + num(t.s) + ", " + where(t.s) + ". " + holds(t.h) + "."; }
  function inOrder() { return MOUNT.slice().sort(function (a, b) { return a.x - b.x; }); }
  function open() { if (pal) walk(picked || inOrder().filter(function (t) { return t.s > STD; })[0]); }
  key.addEventListener("focus", open); key.addEventListener("click", open);
  key.addEventListener("blur", function () { show(null); });
  key.addEventListener("keydown", function (e) {
    if (e.key === "Escape") { show(null); said.textContent = "Cleared."; return; }
    var o = inOrder(), i = picked ? o.indexOf(picked) : -1, to = { ArrowRight: i + 1, ArrowLeft: i < 0 ? o.length - 1 : i - 1, Home: 0, End: o.length - 1 }[e.key];
    if (to === undefined) return;
    e.preventDefault(); walk(o[Math.max(0, Math.min(o.length - 1, to))]);
  });

  /* ---- the reader sets to neutral any of the three ratios that decide. The
     count is said once, on the line; the sentence here says what it means ---- */
  var wrap = el("div", "wd-ctl", scene), group = el("div", "wd-hold", wrap), mean = el("p", "wd-count"), B = [];
  group.setAttribute("role", "group"); group.setAttribute("aria-labelledby", "wd-hold-l");
  el("span", "", group).textContent = "What if one of these were neutral?"; group.firstChild.id = "wd-hold-l";
  function tell() {
    var m = heldMask(), on = SAYS.filter(function (k) { return held[k]; }), now = flagged(STD, m)[0], was = flagged(STD, 0)[0];
    mean.textContent = !on.length ? D.all : "With " + words_(on.map(neutral)) + ", " +
      (!now ? "not one version reaches " + num(STD) + "." : now === was ? "every version flagged at " + num(STD) + " is still there." : "fewer versions reach " + num(STD) + ".");
    B.forEach(function (b) { b.setAttribute("aria-pressed", String(!!held[b.value])); });
  }
  function changed() {
    /* a reader who has not set the line is answered at the standard cut-off */
    if (!mine) { take(); glide(STD); }
    tell(); words(); show(null); draw();
    var n = flagged(line, heldMask()); said.textContent = mean.textContent + " At " + num(line) + ", " + n[0] + " of " + n[1] + " flagged.";
  }
  function only(b) { B.forEach(function (q) { q.tabIndex = q === b ? 0 : -1; }); }
  ["TATA", "SGI", "DSRI"].forEach(function (k) {
    var b = el("button", "", group); b.type = "button"; b.value = k; b.textContent = cap1(NAME[k]); B.push(b);
    b.addEventListener("click", function () { held[k] = !held[k]; only(b); changed(); });
  });
  only(B[0]);
  group.addEventListener("keydown", function (e) {
    var i = B.indexOf(document.activeElement), to = e.key === "ArrowRight" ? i + 1 : e.key === "ArrowLeft" ? i - 1 : -1;
    if (B[to]) { e.preventDefault(); only(B[to]); B[to].focus(); }
    else if (e.key === "Escape") { held = {}; changed(); }
  });
  [grip, say].forEach(function (e) { e.addEventListener("pointerdown", function () { mine = true; }); e.addEventListener("keydown", function () { mine = true; }); });
  wrap.appendChild(mean); wrap.appendChild(key);
  tell();
  box.setAttribute("aria-label", box.getAttribute("aria-label") + " " + D.label);

  var wait;
  function again() {
    clearTimeout(wait);
    wait = setTimeout(function () {
      if (plateSize() !== last) { show(null); draw(); }
    }, 120);
  }
  /* in the piece it is the first thing there is, so it does not wait its turn */
  if (sec.classList.contains("op")) draw();
  else if ("requestIdleCallback" in window) requestIdleCallback(again, { timeout: 1200 }); else setTimeout(again, 200);
  if ("ResizeObserver" in window) new ResizeObserver(again).observe(scene);
  addEventListener("resize", again);
  new MutationObserver(function () { last = ""; misted = {}; again(); }).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
  sec.addEventListener("reading", function () { take(); regap(); if (pal) great(); });
  /* the wood as the reader has set it, for the piece it opens into
     (build/opened.py), and the same put back there */
  var four = [].slice.call(sec.querySelectorAll(".wd-b"));
  sec.marks = function () { var b = box.getBoundingClientRect(); return [b.left, b.bottom, b.right, b.top]; };
  sec.leave = function () {
    return { marks: sec.marks(), line: line, held: SAYS.filter(function (k) { return held[k]; }), reading: four.map(function (b) { return b.getAttribute("aria-pressed"); }).indexOf("true") };
  };
  sec.take = function (n) {
    SAYS.forEach(function (k) { held[k] = (n.held || []).indexOf(k) >= 0; });
    if (four[n.reading]) four[n.reading].click();
    if (typeof n.line === "number") set(n.line);
    tell(); words();
  };
})();
