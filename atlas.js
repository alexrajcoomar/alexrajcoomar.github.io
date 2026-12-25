/* ============================================================
   The Atlas.

   One camera, used twice. Six wall labels hold it and make an argument about
   the corpus; when they hand over, the reader drives the same camera to
   explore. There is no second renderer and no second state machine.

   Everything drawn comes from links already in this page: the index below the
   sphere is the data, not a fallback. Turn this file off and the page is still
   the complete, linked table of contents plus the whole argument as prose.

   No framework, no topology data, no WebGL. Two rotations, an orthographic
   projection and a zoom, done by hand.

   The loop is demand-driven. Nothing is drawn unless something moved, because
   a held wall label is a still picture and a still picture should not cost a
   frame.
   ============================================================ */
(function () {
  "use strict";

  var stage = document.getElementById("astage");
  var list = document.getElementById("atlaslist");
  var cv = document.getElementById("acanvas");
  if (!stage || !list || !cv || !cv.getContext) return;
  /* the address schema, inlined by the build ahead of this file from site.js */
  var URLS = window.__atlasUrl;

  var reduced = false;
  var mqr = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)");
  if (mqr) {
    reduced = mqr.matches;
    var onmo = function () { reduced = mqr.matches; };
    (mqr.addEventListener ? mqr.addEventListener.bind(mqr, "change")
      : mqr.addListener.bind(mqr))(onmo);
  }
  var mqn = window.matchMedia && window.matchMedia("(max-width: 63.99rem)");
  function narrow() { return !mqn || mqn.matches; }
  /* Every visual channel the sphere draws, by the id its key entry carries;
     check 27 holds this list and the key on the page to each other, so a
     channel drawn without a key entry, or a key entry nothing draws, fails
     the build. The label stages carry their own keys beside them. */
  var CHANNELS = ["ind", "per", "cou", "too", "shr", "vis", "lnk", "dsc", "zon", "aut", "lgt", "lns"];
  /* Narrow: the sphere leads and the index follows. Tiny: there is no clear
     ring around the sphere to put type in at all. A tablet is the first and
     not the second. */
  var mqt = window.matchMedia && window.matchMedia("(max-width: 40rem)");
  function tiny() { return !mqt || mqt.matches; }

  /* ------------------------------------------------- read the page ---- */
  var pts = [], regions = [], byUrl = {}, ownerByUrl = {}, bySlug = {};
  var TOTAL_WORDS = 527300;
  /* the two parallels that bound the origins' zones, as y, from the build */
  var ZONES = (list.getAttribute("data-zones") || "").split(",").map(Number)
    .filter(function (v) { return isFinite(v) && v > -1 && v < 1; });
  var TRAIL = {};
  try { TRAIL = JSON.parse(localStorage.getItem("atlas.trail") || "{}"); } catch (e) {}
  [].forEach.call(list.querySelectorAll(".areg"), function (sec, ri) {
    var c = (sec.getAttribute("data-c") || "0,0,1").split(",").map(Number);
    var reg = {
      i: ri,
      slug: sec.getAttribute("data-s"),
      title: sec.getAttribute("data-t") || "",
      url: sec.getAttribute("data-u") || "",
      kind: sec.getAttribute("data-k") || "",
      surface: sec.getAttribute("data-surface") || "course",
      meta: (sec.querySelector(".areg-m") || {}).textContent || "",
      el: sec,
      x: c[0], y: c[1], z: c[2],
      /* the disc the rule gives the document, as an angular radius */
      disc: parseFloat(sec.getAttribute("data-r")) || 0,
      n: 0, items: [], allOwners: []
    };
    regions.push(reg);
    bySlug[reg.slug] = reg;
    [].forEach.call(sec.querySelectorAll(".areg-l > li"), function (li) {
      var a = li.firstElementChild;
      if (!a || a.tagName !== "A") return;
      var p = (li.getAttribute("data-p") || "0,0,1").split(",").map(Number);
      var kAttr = +(li.getAttribute("data-k") || (reg.items.length + 1));
      var o = {
        x: p[0], y: p[1], z: p[2],
        t: a.textContent.trim(),
        lt: a.textContent.trim().toLowerCase(),
        href: a.getAttribute("href"),
        lvl: +(li.getAttribute("data-l") || 3),
        /* the document's measured words, apportioned to this heading by the
           share of the document's text under it: the size channel, and the
           key says it is an apportionment rather than a count of its own */
        w: +(li.getAttribute("data-w") || 0),
        shared: +(li.getAttribute("data-n") || 1),
        /* the documents that actually carry a shared heading, so pointing at
           one can draw the measured fan to its owners */
        own: (li.getAttribute("data-o") || "").split(",").filter(Boolean),
        owners: [],
        /* passages this browser has opened; recorded by site.js, read here,
           never sent anywhere */
        seen: !!TRAIL[a.getAttribute("href")],
        r: reg,
        on: true, sx: 0, sy: 0, sz: 0
      };
      var ownOl = li.querySelector("ol.aown");
      if (ownOl) {
        [].forEach.call(ownOl.children, function (oli) {
          var oa = oli.firstElementChild;
          if (!oa || oa.tagName !== "A") return;
          var ohref = oa.getAttribute("href");
          if (TRAIL[ohref]) o.seen = true;
          o.owners.push({
            s: oli.getAttribute("data-s") || reg.slug,
            r: null,
            w: +(oli.getAttribute("data-w") || 0),
            k: +(oli.getAttribute("data-k") || 1),
            href: ohref,
            title: oa.textContent.trim()
          });
        });
      }
      if (!o.owners.length) {
        o.owners.push({
          s: reg.slug, r: reg, w: o.w, k: kAttr, href: o.href, title: reg.title
        });
      }
      /* The six tools are the marks that are not headings: label 01 says so
         in prose, and the picture now says it too. They stand off the sphere
         on the channel the stems established, altitude for the marks whose
         position means something different. Their bearing is unchanged, so
         nothing about where they are is invented; only their kind is drawn. */
      if (reg.kind === "Tool") {
        o.tool = true;
        o.x *= 1.13; o.y *= 1.13; o.z *= 1.13;
      }
      /* its place in the document's own reading order, which is the order
         the index prints it in */
      o.k = kAttr;
      o.i = pts.length;
      pts.push(o);
      byUrl[o.href] = o;
      reg.items.push(o);
      reg.n++;
    });
  });
  if (pts.length < 8) return;
  /* Resolve owner region references in build order (listed owner first,
     never re-sorted), index all 1,982 destinations in byUrl / ownerByUrl,
     and attach shared owner rows to every contributing document. */
  pts.forEach(function (o) {
    for (var oi = 0; oi < o.owners.length; oi++) {
      var ow = o.owners[oi];
      ow.r = bySlug[ow.s] || o.r;
      if (!ow.title && ow.r) ow.title = ow.r.title;
      byUrl[ow.href] = o;
      ownerByUrl[ow.href] = { p: o, owner: ow };
      if (ow.r) ow.r.allOwners.push({ p: o, owner: ow });
    }
  });
  regions.forEach(function (g) {
    g.allOwners.sort(function (a, b) {
      return (a.owner.k - b.owner.k) || (a.p.i - b.p.i);
    });
  });
  function hasOwner(p, g) {
    if (!p || !g) return false;
    if (p.r === g) return true;
    if (p.owners && p.owners.length > 1) {
      for (var i = 0; i < p.owners.length; i++) {
        if (p.owners[i].s === g.slug) return true;
      }
    }
    return false;
  }
  function inLens(p, want) {
    if (!p || !want) return false;
    if (p.r && want[p.r.url]) return true;
    if (p.owners && p.owners.length > 1) {
      for (var i = 0; i < p.owners.length; i++) {
        if (p.owners[i].r && want[p.owners[i].r.url]) return true;
      }
    }
    return false;
  }
  /* Where each document sits in its origin: its place in the index, which
     prints the origins in turn and each origin's documents largest first.
     The light reads this back; nothing here is a new ranking. */
  var ORIGIN_N = {};
  regions.forEach(function (g) {
    ORIGIN_N[g.surface] = (ORIGIN_N[g.surface] || 0) + 1;
    g.oi = ORIGIN_N[g.surface];
  });
  /* the key's own words for the four origins */
  var ORIGIN_WORD = { independent: "Independent work", personal: "Personal interest",
                      course: "Coursework", author: "The author" };

  var FACTS = {};
  try {
    FACTS = JSON.parse(document.getElementById("afacts").textContent);
  } catch (e) { FACTS = {}; }

  /* The key row for the trail carries the count: the same marks the ring is
     drawn on, counted from the record this browser keeps and nothing else.
     With no record the row keeps its printed wording. */
  (function () {
    var el = document.getElementById("aseen");
    if (!el) return;
    var n = 0;
    for (var si = 0; si < pts.length; si++) if (pts[si].seen) n++;
    if (n) el.textContent = n.toLocaleString("en-CA") + (n === 1 ? " passage" : " passages");
  })();

  /* Links the corpus records between documents, harvested at build time from
     each document's own prose. One entry per linked pair, with the direction
     kept, built once here so drawing them later allocates nothing. */
  regions.forEach(function (g) { g.lk = []; });
  (FACTS.lk || []).forEach(function (e) {
    var a = bySlug[e[0]], b = bySlug[e[1]];
    if (!a || !b) return;
    var have = null;
    for (var li = 0; li < a.lk.length; li++) {
      if (a.lk[li].g === b) { have = a.lk[li]; break; }
    }
    if (have) { have.out = true; }
    else { a.lk.push({ g: b, out: true, into: false }); }
    var back = null;
    for (var lj = 0; lj < b.lk.length; lj++) {
      if (b.lk[lj].g === a) { back = b.lk[lj]; break; }
    }
    if (back) { back.into = true; }
    else { b.lk.push({ g: a, out: false, into: true }); }
  });

  /* ------------------------------------------------------- colours ---- */
  var C = {};
  function readColours() {
    var s = getComputedStyle(document.documentElement);
    function v(n, d) { return s.getPropertyValue(n).trim() || d; }
    C.ind = v("--accent", "#14509b");
    C.cou = v("--ink-3", "#6f6c63");
    C.too = v("--tool", "#0f6b58");
    C.ref = v("--ref", "#8a5410");
    C.act = v("--accent", "#14509b");
    C.metal = v("--ink-3", "#66635a");
    C.rule = v("--rule", "#ddd9cf");
    C.strong = v("--rule-strong", "#bfb9aa");
    /* --edge is the stylesheet's non-text-contrast token, 3.5:1 on paper.
       Every category a key names is drawn at least that strong. */
    C.edge = v("--edge", "#8a847c");
    C.ink = v("--ink", "#16150f");
    /* the second accent: a link the prose records */
    C.lnk = v("--link", C.ink);
    C.paper = v("--paper", "#faf9f6");
    _tc = {};
    invalidate();
  }
  readColours();
  new MutationObserver(readColours).observe(document.documentElement,
    { attributes: true, attributeFilter: ["data-theme"] });
  if (window.matchMedia) {
    var mqd = window.matchMedia("(prefers-color-scheme: dark)");
    (mqd.addEventListener ? mqd.addEventListener.bind(mqd, "change")
      : mqd.addListener.bind(mqd))(readColours);
  }
  /* The draw loop asks for the same few colours at nearly the same alphas
     1,373 times a frame. Building the string each time was one allocation
     per mark per frame; quantising alpha to 1/48ths (invisible at these
     sizes) makes the strings cacheable, and the cache empties whenever the
     theme swaps the palette under it. */
  var _tc = {};
  function tone2(hex, a) {
    var q = (a * 48 + 0.5) | 0;
    var k = hex + q;
    return _tc[k] || (_tc[k] = rgba(hex, q / 48));
  }
  function rgba(hex, a) {
    var h = hex.replace("#", "");
    if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
    var n = parseInt(h, 16);
    return "rgba(" + ((n >> 16) & 255) + "," + ((n >> 8) & 255) + "," +
      (n & 255) + "," + Math.max(0, Math.min(1, a)).toFixed(3) + ")";
  }

  /* ---------------------------------------------------------- maths --- */
  function nrm(v) {
    var m = Math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) || 1;
    return [v[0] / m, v[1] / m, v[2] / m];
  }
  /* the rotation that brings a unit vector to face the reader */
  function facing(v) {
    return { yaw: Math.atan2(-v[0], v[2]),
             pitch: Math.atan2(v[1], Math.sqrt(v[0] * v[0] + v[2] * v[2])) };
  }
  function shortest(a, b) {
    var d = (b - a) % (Math.PI * 2);
    if (d > Math.PI) d -= Math.PI * 2;
    if (d < -Math.PI) d += Math.PI * 2;
    return a + d;
  }

  /* ---------------------------------------------------------- state --- */
  var ctx = cv.getContext("2d");
  /* No 2D context, no globe: a blocked or failed canvas leaves the
     server-rendered page exactly as shipped, index visible, every link
     live, instead of a blank stage over a hidden index. */
  if (!ctx) return;
  var dpr = 1, W = 0, H = 0, cx = 0, cy = 0, R0 = 0;
  var cam = { yaw: 0.6, pitch: -0.34, zoom: 1 };
  var PITCH_MAX = Math.PI / 2 - 0.02;
  var ZOOM_MIN = 0.85, ZOOM_MAX = 4;
  var unfold = 0, unfoldTo = 0, unfoldV = 0, unfoldOn = false;
  var eqA = 0, eqTo = 0, eqV = 0, eqOn = false;
  var EQ_MERIDIAN = Number(FACTS.eqMeridian || 0) * Math.PI / 180;
  var EQ_A1 = 1.340264, EQ_A2 = -0.081106, EQ_A3 = 0.000893, EQ_A4 = 0.003796;
  var EQ_M = Math.sqrt(3) / 2, EQ_MAX_X = 2.712, EQ_MAX_Y = 1.318;
  var lensWant = null, lensRole = "all";
  var vYaw = 0, vPitch = 0, dragging = false, lastX = 0, lastY = 0, moved = 0;
  var pointers = {}, pinch0 = 0, zoom0 = 1, downLabel = null, pendingCapture = null;
  var hover = null, filter = "", shown = pts.length;
  var mode = "tour", step = 0, focus = null, staged = null, turned = false;
  var tween = null, booted = false;
  /* the drift says "this turns" and then gets out of the way */
  var DRIFT = 0.05, driftUntil = 0;

  var labelBox = document.getElementById("alabels");
  var card = document.getElementById("acard");
  var cardT = card.querySelector(".ac-t");
  var cardD = card.querySelector(".ac-d");
  var countEl = document.getElementById("acount");
  if (countEl) countEl.classList.add("sr");
  var hintEl = document.getElementById("ahint");
  var crumb = document.getElementById("acrumb");
  var crumbNow = document.getElementById("acrumbnow");
  var stageKey = document.getElementById("astagekey");
  var plates = [].slice.call(document.querySelectorAll(".plate"));
  var guide = document.getElementById("aguide");
  var freebar = document.getElementById("afree");
  var navbar = document.getElementById("anav");
  var docPanel = document.getElementById("adoc");
  var results = document.getElementById("ares");
  var restore = document.getElementById("arestore");
  var caption = document.getElementById("acap");
  var aunderEl = document.getElementById("aunder");
  var instr = document.getElementById("ainstr");
  var footEl = document.getElementById("afoot");
  var tourBar = document.getElementById("atourbar");
  var projEl = document.getElementById("aproj");
  var plateK = document.getElementById("aplatek");

  /* ------------------------------------------------------ the light ---
     The reader carries a light. It goes where they put it: the pointer
     carries it, a tap sets it down, the arrow keys walk it from section to
     section in the order the index prints them. What it touches gives up
     what the page already records about it: the document and section, where
     the document sits in its origin, and the documents its prose links to
     and that link to it. It is a lens, never a source: every word the
     readout prints is in the index below the sphere or in the documents
     themselves, and nothing is drawn under the light that the data does not
     hold.

     Its size is the corpus's own. Full light covers one median document's
     disc; in OBSIDIAN it falls off to nothing at the width of the largest,
     the way a torch's edge dissolves into the dark, and in ARCHIVAL LIGHT it
     stops hard at the median, the way a shaded desk lamp throws a sharp
     circle on paper and carries a bearing tick on its rim for every
     recorded link. Nothing moves unless the reader moves it. */
  var DISC_MED = 0, DISC_MAX = 0;
  (function () {
    var ds = regions.map(function (g) { return g.disc; })
      .filter(function (d) { return d > 0; })
      .sort(function (a, b) { return a - b; });
    if (!ds.length) return;
    var h = ds.length >> 1;
    DISC_MED = ds.length % 2 ? ds[h] : (ds[h - 1] + ds[h]) / 2;
    DISC_MAX = ds[ds.length - 1];
  })();
  /* on: lit at all. mode: "screen" follows the pointer's place on the
     glass; "world" is set down on the sphere and turns with it; "key" is
     the keyboard's, set on a mark. v is the lit point as a unit vector. */
  var T = { on: false, mode: "", sx: 0, sy: 0, v: null, from: null, to: null,
            t0: 0, reg: null, near: null, lk: {} };

  function R() { return R0 * cam.zoom; }
  function clampPitch(p) { return Math.max(-PITCH_MAX, Math.min(PITCH_MAX, p)); }
  function clampZoom(z) { return Math.max(ZOOM_MIN, Math.min(ZOOM_MAX, z)); }
  /* Lambert azimuthal equal-area, scaled so the whole sphere fills the same
     circular frame as the globe. a = 0 is orthographic; a = 1 is the
     planisphere. Radius is (1-a)*rhoCam + a*sqrt((1-z)/2) along the
     camera-plane direction, so the antipode lands on the rim. */
  function laeaRadius(z, rhoCam, a) {
    return (1 - a) * rhoCam + a * Math.sqrt(Math.max(0, (1 - z) / 2));
  }
  function laeaS(z, a) {
    var zz = z > 1 ? 1 : (z < -1 ? -1 : z);
    var rhoCam = Math.sqrt(Math.max(0, 1 - zz * zz));
    if (rhoCam < 1e-12) return zz >= 0 ? 0 : a;
    return laeaRadius(zz, rhoCam, a) / rhoCam;
  }
  function isFlat() { return unfold > 0.45 || eqA > 0.45; }
  function wrapLon(l) {
    while (l > Math.PI) l -= 2 * Math.PI;
    while (l < -Math.PI) l += 2 * Math.PI;
    return l;
  }
  function equalEarthFwd(lat, lon) {
    var dLon = wrapLon(lon - EQ_MERIDIAN);
    var sinTh = EQ_M * Math.sin(lat);
    if (sinTh > 1) sinTh = 1; else if (sinTh < -1) sinTh = -1;
    var th = Math.asin(sinTh), th2 = th * th, th6 = th2 * th2 * th2;
    var denom = 3 * (EQ_A1 + 3 * EQ_A2 * th2 + th6 * (7 * EQ_A3 + 9 * EQ_A4 * th2));
    var x = (2 * Math.sqrt(3) * dLon * Math.cos(th)) / denom;
    var y = th * (EQ_A1 + EQ_A2 * th2 + th6 * (EQ_A3 + EQ_A4 * th2));
    return [x, y];
  }
  function equalEarthInv(x, y) {
    if (Math.abs(y) > EQ_MAX_Y * 1.01) return null;
    var th = y / EQ_A1;
    for (var it = 0; it < 10; it++) {
      var th2 = th * th, th6 = th2 * th2 * th2;
      var f = th * (EQ_A1 + EQ_A2 * th2 + th6 * (EQ_A3 + EQ_A4 * th2)) - y;
      var df = EQ_A1 + 3 * EQ_A2 * th2 + th6 * (7 * EQ_A3 + 9 * EQ_A4 * th2);
      var d = f / df;
      th -= d;
      if (Math.abs(d) < 1e-9) break;
    }
    var sinLat = Math.sin(th) / EQ_M;
    if (Math.abs(sinLat) > 1.0001) return null;
    sinLat = Math.max(-1, Math.min(1, sinLat));
    var lat = Math.asin(sinLat);
    var th2f = th * th, th6f = th2f * th2f * th2f;
    var denom = 3 * (EQ_A1 + 3 * EQ_A2 * th2f + th6f * (7 * EQ_A3 + 9 * EQ_A4 * th2f));
    var cosTh = Math.cos(th);
    if (Math.abs(cosTh) < 1e-9) return null;
    var dLon = (x * denom) / (2 * Math.sqrt(3) * cosTh);
    if (Math.abs(dLon) > Math.PI * 1.001) return null;
    var lon = wrapLon(dLon + EQ_MERIDIAN);
    var cl = Math.cos(lat);
    return [cl * Math.sin(lon), Math.sin(lat), cl * Math.cos(lon)];
  }
  /* The map's own frame: a gutter on the left for the parallels' names, one
     along the top and bottom for the meridians', and on a screen wider than
     a phone a column on the right for the words by band of latitude. The
     map takes whatever width is left, so the stage is filled by its width
     and the stage itself is cut down to the map's height. */
  var EQ_GL = 40, EQ_GT = 22;
  /* at desktop widths the hint stands on the stage's lower edge, two lines
     tall, so the map keeps clear of it and the meridians named under it */
  function eqGB() { return narrow() ? 24 : 66; }
  function eqBand() { return tiny() ? 0 : Math.min(150, Math.max(104, W * 0.19)); }
  var eqCx = 0, eqCy = 0;
  function eqScale() {
    var band = eqBand();
    var base = Math.min((W - EQ_GL - band - 18) / (2 * EQ_MAX_X),
                        (H - EQ_GT - eqGB()) / (2 * EQ_MAX_Y));
    eqCx = EQ_GL + 6 + base * EQ_MAX_X;
    eqCy = EQ_GT + (H - EQ_GT - eqGB()) / 2;
    return base * cam.zoom;
  }
  function projectXYZ(x1, y2, z2, r, wx, wy, wz) {
    var mag = Math.sqrt(x1 * x1 + y2 * y2 + z2 * z2) || 1;
    x1 /= mag; y2 /= mag; z2 /= mag;
    var rhoCam = Math.sqrt(x1 * x1 + y2 * y2);
    var radius = laeaRadius(z2, rhoCam, unfold);
    var ux, uy;
    var gx, gy;
    if (rhoCam > 1e-12) { ux = x1 / rhoCam; uy = y2 / rhoCam; gx = cx + ux * radius * r; gy = cy - uy * radius * r; }
    else if (z2 >= 0) { gx = cx; gy = cy; }
    else { gx = cx + radius * r; gy = cy; }
    if (eqA > 0.001 && wx !== undefined) {
      var lat = Math.asin(Math.max(-1, Math.min(1, wy)));
      var lon = Math.atan2(wx, wz);
      var eq = equalEarthFwd(lat, lon);
      var s = eqScale();
      var ex = eqCx + eq[0] * s, ey = eqCy - eq[1] * s;
      return [gx + (ex - gx) * eqA, gy + (ey - gy) * eqA, z2 * (1 - eqA) + eqA];
    }
    return [gx, gy, z2];
  }

  function size() {
    var rect = stage.getBoundingClientRect();
    dpr = Math.min(2, window.devicePixelRatio || 1);
    W = Math.max(240, rect.width);
    H = Math.max(240, rect.height);
    cv.width = Math.round(W * dpr);
    cv.height = Math.round(H * dpr);
    cv.style.width = W + "px";
    cv.style.height = H + "px";
    cx = W / 2;
    cy = H / 2;
    /* the sphere leaves a ring of clear space for the labels around it */
    /* the tallest stem stands 24% of a radius off the surface, so the narrow
       layout leaves it room rather than letting it cross the hint below */
    R0 = narrow() ? Math.min(W * 0.395, H * 0.395) : Math.min(W * 0.29, H * 0.39);
    invalidate();
  }

  /* ---------------------------------------------------- the loop ------ */
  /* Demand driven: `kick` schedules one frame and the frame reschedules only
     while something is moving. A held stop costs nothing. */
  var raf = 0, dirty = true, last = 0, visible = true;
  function invalidate() { dirty = true; kick(); }
  /* On paper the plate scales with the sheet and the names over it do not, so
     the globe prints without them, and without the leaders that ran to them.
     The list under it names every document. */
  var printing = false;
  window.addEventListener("beforeprint", function () {
    if (stage.hidden || !W || !H) return;
    printing = true; draw();
  });
  window.addEventListener("afterprint", function () { printing = false; invalidate(); });
  function kick() {
    if (raf || !visible || stage.hidden) return;
    raf = requestAnimationFrame(frame);
  }
  function frame(now) {
    raf = 0;
    var dt = last ? Math.min(0.05, (now - last) / 1000) : 0.016;
    last = now;
    var moving = stepTween(now);
    var lighting = lightStep(now);
    var drifting = false;
    if (!moving && !dragging) {
      if (mode === "free" && !focus && !turned && !reduced && now < driftUntil) {
        /* eases out over its last second rather than stopping dead */
        var k = Math.min(1, (driftUntil - now) / 900);
        cam.yaw += DRIFT * k * dt;
        drifting = true;
      }
      cam.yaw += vYaw * dt;
      cam.pitch = clampPitch(cam.pitch + vPitch * dt);
      var fr = Math.exp(-4.2 * dt);
      vYaw *= fr; vPitch *= fr;
      if (Math.abs(vYaw) < 0.0006) vYaw = 0;
      if (Math.abs(vPitch) < 0.0006) vPitch = 0;
    }
    if (unfoldOn) {
      var ue = Math.exp(-24 * dt);
      var ux = unfold - unfoldTo, ub = unfoldV + 24 * ux;
      unfold = unfoldTo + (ux + ub * dt) * ue;
      unfoldV = (ub - 24 * (ux + ub * dt)) * ue;
      if (Math.abs(unfold - unfoldTo) < 0.002 && Math.abs(unfoldV) < 0.01) {
        unfold = unfoldTo; unfoldV = 0; unfoldOn = false;
      }
    }
    if (eqOn) {
      var qe = Math.exp(-24 * dt);
      var qx = eqA - eqTo, qb = eqV + 24 * qx;
      eqA = eqTo + (qx + qb * dt) * qe;
      eqV = (qb - 24 * (qx + qb * dt)) * qe;
      if (Math.abs(eqA - eqTo) < 0.002 && Math.abs(eqV) < 0.01) {
        eqA = eqTo; eqV = 0; eqOn = false;
      }
    }
    var busy = moving || lighting || dragging || drifting || vYaw !== 0 || vPitch !== 0 || unfoldOn || eqOn;
    /* the reference frame rises while the sphere is being turned and settles
       out of the way when it stops */
    var wantGrid = (dragging || vYaw !== 0 || vPitch !== 0) ? 1 : 0;
    if (gridA !== wantGrid) {
      var st = dt * (wantGrid ? 4.5 : 2.2);
      gridA = wantGrid ? Math.min(1, gridA + st) : Math.max(0, gridA - st);
      if (reduced) gridA = wantGrid;
      busy = true;
    }
    if (busy || dirty) {
      project();
      /* the sphere may have turned under a still pointer: what the light
         is on is read again from this frame's rotation */
      if (T.on) lightResolve();
      draw();
      syncLabels(false);
      syncRegions(false);
      if (hover || T.on) placeCard();
      syncFar();
      dirty = false;
    }
    if (busy) kick();
    else {
      syncLabels(true); syncRegions(true);
      syncProj();
      try {
        sessionStorage.setItem("sphere.yaw", cam.yaw.toFixed(3));
        sessionStorage.setItem("sphere.pitch", cam.pitch.toFixed(3));
        sessionStorage.setItem("sphere.zoom", cam.zoom.toFixed(3));
      } catch (e) {}
    }
  }
  if (window.IntersectionObserver) {
    new IntersectionObserver(function (es) {
      visible = es[0].isIntersecting;
      if (visible) { last = 0; invalidate(); }
    }, { rootMargin: "120px" }).observe(stage);
  }

  /* ------------------------------------------------------ projection -- */
  function project() {
    syncRot();
    var cyaw = _cy1, syaw = _sy1, cpit = _cp1, spit = _sp1, r = _r1;
    for (var i = 0; i < pts.length; i++) {
      var p = pts[i];
      var x1 = p.x * cyaw + p.z * syaw;
      var z1 = -p.x * syaw + p.z * cyaw;
      var y2 = p.y * cpit - z1 * spit;
      var z2 = p.y * spit + z1 * cpit;
      var ps = projectXYZ(x1, y2, z2, r, p.x, p.y, p.z);
      p.sx = ps[0]; p.sy = ps[1]; p.sz = ps[2];
    }
    for (var j = 0; j < regions.length; j++) {
      var g = regions[j];
      var rx = g.x * cyaw + g.z * syaw;
      var rz = -g.x * syaw + g.z * cyaw;
      var ry = g.y * cpit - rz * spit;
      var gz = g.y * spit + rz * cpit;
      var gs = projectXYZ(rx, ry, gz, r, g.x, g.y, g.z);
      g.sx = gs[0]; g.sy = gs[1]; g.sz = gs[2];
    }
  }
  /* The rotation terms are constant for a frame. screenOf used to work them
     out again for every vertex, which is four trig calls per point: with a
     graticule, three construction circles and a seven-line fan that is several
     thousand a frame, and it was the whole of the frame budget the grid cost. */
  var _cy1 = 1, _sy1 = 0, _cp1 = 1, _sp1 = 0, _r1 = 0;
  function syncRot() {
    _cy1 = Math.cos(cam.yaw); _sy1 = Math.sin(cam.yaw);
    _cp1 = Math.cos(cam.pitch); _sp1 = Math.sin(cam.pitch);
    _r1 = R();
  }
  var _t = [0, 0, 0];
  function screenOf(v) {
    var x1 = v[0] * _cy1 + v[2] * _sy1;
    var z1 = -v[0] * _sy1 + v[2] * _cy1;
    var y2 = v[1] * _cp1 - z1 * _sp1;
    var z2 = v[1] * _sp1 + z1 * _cp1;
    var ps = projectXYZ(x1, y2, z2, _r1, v[0], v[1], v[2]);
    _t[0] = ps[0]; _t[1] = ps[1]; _t[2] = ps[2];
    return _t;
  }

  /* ----------------------------------------------------------- fly ---- */
  function flyTo(to, ms) {
    if (reduced) {
      if (to.yaw !== undefined) cam.yaw = to.yaw;
      if (to.pitch !== undefined) cam.pitch = clampPitch(to.pitch);
      if (to.zoom !== undefined) cam.zoom = clampZoom(to.zoom);
      tween = null;
      project(); invalidate(); syncLabels(true); syncRegions(true);
      return;
    }
    tween = {
      from: { yaw: cam.yaw, pitch: cam.pitch, zoom: cam.zoom },
      to: {
        yaw: to.yaw === undefined ? cam.yaw : shortest(cam.yaw, to.yaw),
        pitch: to.pitch === undefined ? cam.pitch : clampPitch(to.pitch),
        zoom: to.zoom === undefined ? cam.zoom : clampZoom(to.zoom)
      },
      t0: performance.now(),
      dur: ms || 1050
    };
    vYaw = vPitch = 0;
    invalidate();
  }
  function ease(t) {
    /* slow out of the old view, quick through the middle, settle rather than
       stop: the reader is meant to be able to follow one mark the whole way */
    return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
  }
  function stepTween(now) {
    if (!tween) return false;
    var k = Math.min(1, (now - tween.t0) / tween.dur), e = ease(k);
    cam.yaw = tween.from.yaw + (tween.to.yaw - tween.from.yaw) * e;
    cam.pitch = clampPitch(tween.from.pitch + (tween.to.pitch - tween.from.pitch) * e);
    /* zoom interpolated in log space so the approach feels even */
    cam.zoom = Math.exp(Math.log(tween.from.zoom) +
      (Math.log(tween.to.zoom) - Math.log(tween.from.zoom)) * e);
    if (k >= 1) { tween = null; syncLabels(true); syncRegions(true); }
    return true;
  }

  /* --------------------------------------------------------- staging -- */
  /* Each label is a camera position plus a rule for what is lit and what
     construction geometry is drawn. The geometry is the point: a caption
     asserts, a drawn cap circle demonstrates. Every radius, parallel and arc
     comes from facts(), measured off the placement pass that put the marks
     where they are; none of it is a round number that looked right. */
  var STAGES = {
    flag: function () {
      var g = bySlug[FACTS.flag];
      var p = byUrl[FACTS.flagOne];
      if (!g) return STAGES.free();
      var f = facing([g.x, g.y, g.z]);
      return { cam: { yaw: f.yaw, pitch: f.pitch, zoom: 1.22 },
               lit: function (q) {
                 if (p && q === p) return 2.4;
                 /* the receded corpus is keyed on this stop, so it clears
                    3:1: 1.05 composites --edge to 3.2:1 where 0.92 gave 2.7 */
                 return q.r === g ? 1.7 : 1.05;
               },
               tone: function (q) { return q.r === g ? "ind" : "field"; },
               /* the whole heading: the label names it whole */
               name: p ? [p] : [], full: true,
               geom: [{ cap: g, deg: FACTS.flagCap }],
               regions: [g],
               key: [["ind", g.title + ", " + g.n + " sections"],
                     ["field", "the rest of the corpus"]] };
    },
    big: function () {
      var g = bySlug[FACTS.big];
      if (!g) return STAGES.free();
      var f = facing([g.x, g.y, g.z]);
      return { cam: { yaw: f.yaw, pitch: f.pitch, zoom: 1.22 },
               lit: function (q) {
                 if (q.r === g) return 1.6;
                 return inCap(q, g, FACTS.cap) ? 1.15 : 0.55;
               },
               tone: function (q) { return q.r === g ? "ind" : (inCap(q, g, FACTS.cap) ? "warn" : "field"); },
               geom: [{ cap: g, deg: FACTS.cap }],
               regions: [g],
               key: [["ind", g.title + ", " + g.n + " sections"],
                     ["warn", "marks from other documents inside the same circle"]] };
    },
    pair: function () {
      var a = bySlug[FACTS.pairA], b = bySlug[FACTS.pairB];
      if (!a || !b) return STAGES.free();
      var mid = FACTS.pairMid ? nrm(FACTS.pairMid) : nrm([a.x + b.x, a.y + b.y, a.z + b.z]);
      var f = facing(mid);
      var mids = {};
      (FACTS.mids || []).forEach(function (u) { if (byUrl[u]) mids[u] = 1; });
      return { cam: { yaw: f.yaw, pitch: f.pitch, zoom: 1.34 },
               lit: function (q) {
                 if (mids[q.href]) return 2.4;
                 if (q.r === a || q.r === b) return 1.15;
                 return 0.55;
               },
               tone: function (q) {
                 return mids[q.href] ? "warn" : (q.r === a || q.r === b ? "ind" : "field");
               },
               name: (FACTS.mids || []).map(function (u) { return byUrl[u]; })
                       .filter(Boolean),
               /* the caps as measured, and the arc the label calls a ruler */
               geom: [{ cap: a, deg: FACTS.pairCapA },
                      { cap: b, deg: FACTS.pairCapB },
                      { arc: [a.x, a.y, a.z], to: [b.x, b.y, b.z], tick: true }],
               regions: [a, b],
               key: [["warn", "headings these two documents share"],
                     ["ind", "everything else in the two documents"]] };
    },
    knot: function () {
      var kc = FACTS.knotC || [0, 0, 1];
      var f = facing(kc);
      /* Held dead centre, a radial stem points at the reader and projects to
         nothing: the one stop whose argument is elevation would show none of
         it. The camera sits off to three-quarters so the pile-up is read in
         profile, which is the only angle at which height is a length. */
      f = { yaw: f.yaw + 0.34, pitch: f.pitch - 0.62 };
      var kn = {};
      (FACTS.knot || []).forEach(function (u) { if (byUrl[u]) kn[u] = 1; });
      var owners = (FACTS.knotOwners || []).map(function (s) { return bySlug[s]; })
        .filter(Boolean);
      return { cam: { yaw: f.yaw, pitch: f.pitch, zoom: 1.15 },
               lit: function (q) { return kn[q.href] ? 2.4 : 0.55; },
               tone: function (q) { return kn[q.href] ? "warn" : "field"; },
               name: (FACTS.knot || []).map(function (u) { return byUrl[u]; })
                       .filter(Boolean).slice(0, 5),
               geom: [{ fan: kc, to: owners }],
               /* named destinations: a line to an unlabelled place measures nothing */
               regions: owners, regionAll: true,
               key: [["warn", "the shared template, averaged to one place"]] };
    },
    north: function () {
      var exc = {};
      (FACTS.exc || []).forEach(function (u) { if (byUrl[u]) exc[u] = 1; });
      return { cam: { yaw: cam.yaw, pitch: 0, zoom: 1.05 },
               lit: function (q) {
                 if (exc[q.href]) return 2.2;
                 /* the label counts below the line too, so it stays legible */
                 return q.r.surface === "independent"
                   ? (q.y >= FACTS.parY ? 1.9 : 1.6) : 1.25;
               },
               tone: function (q) {
                 if (exc[q.href]) return "ring";
                 return q.r.surface === "independent" ? "ind" : "field";
               },
               geom: [{ parallel: FACTS.parY }],
               key: [["ind", "independent work"],
                     ["ring", "above the line but not independent"],
                     ["field", "everything else"]] };
    },
    free: function () {
      return { cam: { yaw: cam.yaw, pitch: -0.28, zoom: 1 },
               lit: null, geom: [] };
    }
  };

  function inCap(q, g, deg) {
    var d = q.x * g.x + q.y * g.y + q.z * g.z;
    return Math.acos(Math.max(-1, Math.min(1, d))) * 180 / Math.PI <= deg;
  }

  /* ----------------------------------------------------------- draw --- */
  function drawSilhouette() {
    /* The one line that says "sphere". In --rule at 60% it measured 1.05:1 on
       paper: in the code and not on the screen.

       The shading around it is deliberately all OUTSIDE the disc. A gradient
       laid over the marks would darken the background every mark is measured
       against, and at the alpha that reads as a lit sphere it pushes the
       receded field under the 3:1 floor. Put the same light outside the limb
       and the object gains its edge for nothing. */
    var r = R(), dk = dark();
    ctx.save();
    var g = ctx.createRadialGradient(cx, cy, r, cx, cy, r * 1.13);
    g.addColorStop(0, rgba(C.ind, dk ? 0.15 : 0.12));
    g.addColorStop(0.4, rgba(C.ind, dk ? 0.05 : 0.04));
    g.addColorStop(1, rgba(C.ind, 0));
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(cx, cy, r * 1.13, 0, Math.PI * 2);
    ctx.arc(cx, cy, r, 0, Math.PI * 2, true);
    ctx.fill();
    /* the body, one flat tone a step off the page: the marks keep their
       contrast on it, and the disc reads as the globe of the first page */
    ctx.fillStyle = dk ? "#111827" : "#f1f4f8";
    ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2); ctx.fill();
    ctx.restore();

    ctx.beginPath();
    ctx.arc(cx, cy, r, 0, Math.PI * 2);
    ctx.strokeStyle = tone2(C.ind, dk ? 0.75 : 0.7);
    ctx.lineWidth = 1.1;
    ctx.stroke();
  }

  function dark() {
    var p = C.paper.replace("#", "");
    return parseInt(p.slice(0, 2), 16) < 128;
  }

  /* The sparse frame stays visible at rest. Twelve six-pixel registrations
     establish bearing, the equator establishes attitude, and each real pole
     receives a five-pixel crosshair when it faces the reader. */
  function drawReferenceFrame() {
    var r = R();
    smallCircle([0, 1, 0], Math.PI / 2, tone2(C.edge, dark() ? 0.42 : 0.5), 1, null);
    ctx.save();
    ctx.strokeStyle = C.edge;
    ctx.lineWidth = 1;
    for (var i = 0; i < 12; i++) {
      var a = i * Math.PI / 6, ca = Math.cos(a), sa = Math.sin(a);
      ctx.beginPath();
      ctx.moveTo(cx + ca * (r - 6), cy + sa * (r - 6));
      ctx.lineTo(cx + ca * r, cy + sa * r);
      ctx.stroke();
    }
    for (var pole = -1; pole <= 1; pole += 2) {
      var s = screenOf([0, pole, 0]);
      if (s[2] < 0.02) continue;
      ctx.beginPath();
      ctx.moveTo(s[0] - 5, s[1]); ctx.lineTo(s[0] + 5, s[1]);
      ctx.moveTo(s[0], s[1] - 5); ctx.lineTo(s[0], s[1] + 5);
      ctx.stroke();
    }
    ctx.restore();
  }

  /* The dense thirty-degree graticule appears only while the sphere turns.
     The resting frame above keeps orientation without filling the field. */
  var gridA = 0, _grid = null;
  function gridLines() {
    if (_grid) return _grid;
    var out = [], i, k, th, n = 72, D = Math.PI / 180;
    for (k = -60; k <= 60; k += 30) {
      var y = Math.sin(k * D), rr = Math.sqrt(Math.max(0, 1 - y * y)), line = [];
      for (i = 0; i <= n; i++) {
        th = i / n * Math.PI * 2;
        line.push([Math.cos(th) * rr, y, Math.sin(th) * rr]);
      }
      out.push(line);
    }
    for (k = 0; k < 180; k += 30) {
      var ca = Math.cos(k * D), sa = Math.sin(k * D), l2 = [];
      for (i = 0; i <= n; i++) {
        th = i / n * Math.PI * 2;
        l2.push([Math.cos(th) * ca, Math.sin(th), Math.cos(th) * sa]);
      }
      out.push(l2);
    }
    return (_grid = out);
  }
  function drawGraticule(a) {
    if (a < 0.01) return;
    var lines = gridLines();
    ctx.save();
    ctx.strokeStyle = tone2(C.edge, 0.5 * a);
    ctx.lineWidth = 1;
    ctx.setLineDash([1, 3]);
    for (var g = 0; g < lines.length; g++) {
      /* the equator belongs to the resting frame and is not repeated here */
      if (g === 2) continue;
      var line = lines[g], started = false;
      ctx.beginPath();
      for (var i = 0; i < line.length; i++) {
        var v = line[i];
        var s = screenOf(v);
        if (unfold < 0.45 && s[2] < 0.02) { started = false; continue; }
        if (s[2] < -0.9999 && unfold < 0.98) { started = false; continue; }
        if (!started) { ctx.moveTo(s[0], s[1]); started = true; }
        else ctx.lineTo(s[0], s[1]);
      }
      ctx.stroke();
    }
    ctx.restore();
  }

  /* A hovered mark reports its screen coordinates to the limb. The four
     six-pixel endpoint ticks belong to those two axes, and disappear in the
     same single paint as the reticle when the pointer leaves. */
  function drawTargetAxes(p) {
    if (!p || peeked || p.sz <= 0) return;
    var r = R(), dx = p.sx - cx, dy = p.sy - cy;
    if (dx * dx + dy * dy >= r * r) return;
    var xSpan = Math.sqrt(Math.max(0, r * r - dy * dy));
    var ySpan = Math.sqrt(Math.max(0, r * r - dx * dx));
    var depth = (p.sz + 1) / 2;
    var rad = (0.55 + 0.028 * Math.sqrt(p.w)) + 2.0 * depth;
    if (focus && hasOwner(p, focus)) rad += 1.1;
    if (filter && p.on) rad += 1.5;
    rad += 6.9;
    var left = cx - xSpan, right = cx + xSpan;
    var top = cy - ySpan, bottom = cy + ySpan;
    ctx.save();
    ctx.strokeStyle = rgba(C.ink, dark() ? 0.34 : 0.28);
    ctx.lineWidth = 1;
    ctx.setLineDash([2, 4]);
    ctx.beginPath();
    if (p.sx - rad > left) { ctx.moveTo(left, p.sy); ctx.lineTo(p.sx - rad, p.sy); }
    if (p.sx + rad < right) { ctx.moveTo(p.sx + rad, p.sy); ctx.lineTo(right, p.sy); }
    if (p.sy - rad > top) { ctx.moveTo(p.sx, top); ctx.lineTo(p.sx, p.sy - rad); }
    if (p.sy + rad < bottom) { ctx.moveTo(p.sx, p.sy + rad); ctx.lineTo(p.sx, bottom); }
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.strokeStyle = C.edge;
    ctx.beginPath();
    ctx.moveTo(left, p.sy - 3); ctx.lineTo(left, p.sy + 3);
    ctx.moveTo(right, p.sy - 3); ctx.lineTo(right, p.sy + 3);
    ctx.moveTo(p.sx - 3, top); ctx.lineTo(p.sx + 3, top);
    ctx.moveTo(p.sx - 3, bottom); ctx.lineTo(p.sx + 3, bottom);
    ctx.stroke();
    ctx.restore();
  }

  /* The 37 headings that more than one document carries are the only marks
     whose position is a compromise: they sit at the mean of their documents
     rather than inside any one of them. They are now the only marks that
     leave the surface, by an amount that is their share count. Stop 04's
     argument, that averaging strands a heading between everything that owns
     it, stops being a sentence and becomes a shape. */
  function stemLen(n) { return 0.045 + 0.032 * (n - 1); }
  function drawStems(back) {
    var i, p, h, base, tip;
    ctx.save();
    ctx.lineWidth = 1.1;
    for (i = 0; i < pts.length; i++) {
      p = pts[i];
      if (p.tool && p.on) {
        /* the tether from the surface to the standing mark, in the tool
           colour, so altitude reads as construction rather than error */
        if ((p.sz < 0) !== back) continue;
        var tl = staged && staged.lit ? staged.lit(p) : (focus ? (hasOwner(p, focus) ? 2.1 : 0.34) : 1);
        if (tl < 0.5) continue;
        base = screenOf([p.x / 1.13, p.y / 1.13, p.z / 1.13]);
        var tb = (p.sz / 1.13 + 1) / 2;
        ctx.strokeStyle = rgba(C.too, (0.25 + 0.45 * tb) * (back ? 0.45 : 1));
        ctx.beginPath();
        ctx.moveTo(base[0], base[1]);
        ctx.lineTo(p.sx, p.sy);
        ctx.stroke();
        ctx.beginPath();
        ctx.arc(base[0], base[1], 1.4, 0, Math.PI * 2);
        ctx.fillStyle = rgba(C.too, 0.7);
        ctx.fill();
        continue;
      }
      if (p.shared < 2 || !p.on) continue;
      if ((p.sz < 0) !== back) continue;
      var lit = staged && staged.lit ? staged.lit(p) : (focus ? (hasOwner(p, focus) ? 2.1 : 0.34) : 1);
      if (lit < 0.5) continue;
      h = 1 + stemLen(p.shared);
      base = screenOf([p.x, p.y, p.z]);
      var bx = base[0], by = base[1];
      tip = screenOf([p.x * h, p.y * h, p.z * h]);
      var t = (p.sz + 1) / 2;
      var a = (0.30 + 0.55 * t) * (back ? 0.45 : 1);
      ctx.strokeStyle = rgba(C.ref, a);
      ctx.beginPath();
      ctx.moveTo(bx, by);
      ctx.lineTo(tip[0], tip[1]);
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(bx, by, 1.3, 0, Math.PI * 2);
      ctx.fillStyle = rgba(C.ref, 0.65);
      ctx.fill();
      ctx.beginPath();
      ctx.arc(tip[0], tip[1], 1.5 + 0.6 * t, 0, Math.PI * 2);
      ctx.fillStyle = rgba(C.ref, Math.min(1, a + 0.15));
      ctx.fill();
    }
    ctx.restore();
  }

  /* a small circle of angular radius deg about a centre, drawn as the polygon
     it projects to. This is the construction line that turns "a document is an
     area" from a claim into something the reader can measure by eye. */
  function drawCap(g, deg, dash) {
    smallCircle([g.x, g.y, g.z], deg * Math.PI / 180, rgba(C.ink, 0.55), 1, dash ? [3, 4] : null);
  }

  /* a small circle on the sphere, the part of it facing the reader */
  function smallCircle(c, rad, style, width, dash) {
    var up = Math.abs(c[1]) > 0.9 ? [1, 0, 0] : [0, 1, 0];
    var e1 = nrm([up[1] * c[2] - up[2] * c[1],
                  up[2] * c[0] - up[0] * c[2],
                  up[0] * c[1] - up[1] * c[0]]);
    var e2 = nrm([c[1] * e1[2] - c[2] * e1[1],
                  c[2] * e1[0] - c[0] * e1[2],
                  c[0] * e1[1] - c[1] * e1[0]]);
    var ca = Math.cos(rad), sa = Math.sin(rad), n = rad > 0.5 ? 96 : 48;
    ctx.save();
    if (dash) ctx.setLineDash(dash);
    ctx.strokeStyle = style;
    ctx.lineWidth = width;
    var started = false;
    seamReset();
    ctx.beginPath();
    for (var i = 0; i <= n; i++) {
      var th = i / n * Math.PI * 2;
      var v = [c[0] * ca + (e1[0] * Math.cos(th) + e2[0] * Math.sin(th)) * sa,
               c[1] * ca + (e1[1] * Math.cos(th) + e2[1] * Math.sin(th)) * sa,
               c[2] * ca + (e1[2] * Math.cos(th) + e2[2] * Math.sin(th)) * sa];
      if (seamCut(v)) started = false;
      var s = screenOf(v);
      if ((unfold < 0.45 && s[2] < -0.02) || (s[2] < -0.9999 && unfold < 0.98)) { started = false; continue; }
      if (!started) { ctx.moveTo(s[0], s[1]); started = true; }
      else ctx.lineTo(s[0], s[1]);
    }
    ctx.stroke();
    ctx.restore();
  }

  /* the rule, drawn: every document's disc as a hairline and the two zone
     parallels dashed; the document under the pointer, or named in the word
     list, has its disc in the chord colour. Not drawn inside a flown-in
     document, whose own boundary is drawn as the cap. */
  function drawDiscs() {
    if (focus) return;
    var dk = dark();
    for (var zi = 0; zi < ZONES.length; zi++) {
      smallCircle([0, 1, 0], Math.acos(ZONES[zi]), rgba(C.ink, dk ? 0.2 : 0.16), 1, [3, 5]);
    }
    var lit = (T.on && T.reg) || (hover && hover.r) || wlR;
    for (var i = 0; i < regions.length; i++) {
      var g = regions[i];
      if (!(g.disc > 0) || g === lit) continue;
      /* the far end of a string the light is on: its disc in the chord
         colour, a hairline, so the documents it reaches are found */
      if (T.on && T.lk[g.slug]) {
        smallCircle([g.x, g.y, g.z], g.disc, tone2(C.lnk, dk ? 0.62 : 0.55), 1, null);
        continue;
      }
      smallCircle([g.x, g.y, g.z], g.disc, rgba(C.ink, dk ? 0.18 : 0.14), 1, null);
    }
    if (lit && lit.disc > 0 && !(T.on && lit === T.reg)) {
      smallCircle([lit.x, lit.y, lit.z], lit.disc, tone2(C.lnk, dk ? 0.28 : 0.22), 5, null);
      smallCircle([lit.x, lit.y, lit.z], lit.disc, tone2(C.lnk, 0.85), 1.2, null);
    }
  }

  function drawParallel(y) {
    var r = Math.sqrt(Math.max(0, 1 - y * y));
    ctx.save();
    ctx.strokeStyle = rgba(C.ink, 0.6);
    ctx.lineWidth = 1.1;
    var started = false, v = [0, y, 0];
    seamReset();
    ctx.beginPath();
    for (var i = 0; i <= 128; i++) {
      var th = i / 128 * Math.PI * 2;
      v[0] = Math.cos(th) * r; v[2] = Math.sin(th) * r;
      if (seamCut(v)) started = false;
      var s = screenOf(v);
      if ((unfold < 0.45 && s[2] < -0.02) || (s[2] < -0.9999 && unfold < 0.98)) { started = false; continue; }
      if (!started) { ctx.moveTo(s[0], s[1]); started = true; }
      else ctx.lineTo(s[0], s[1]);
    }
    ctx.stroke();
    ctx.restore();
  }

  /* a great-circle arc between two places, with a tick at its midpoint. Stop
     three calls it a ruler: it measures where the shared headings were put. */
  function drawArc(a, b, tick) {
    var A = nrm(a), B = nrm(b);
    var dot = Math.max(-1, Math.min(1, A[0] * B[0] + A[1] * B[1] + A[2] * B[2]));
    var om = Math.acos(dot), so = Math.sin(om) || 1e-6;
    ctx.save();
    ctx.strokeStyle = rgba(C.ink, 0.5);
    ctx.lineWidth = 1;
    var started = false, v = [0, 0, 0];
    seamReset();
    ctx.beginPath();
    for (var i = 0; i <= 64; i++) {
      var t = i / 64;
      var k1 = Math.sin((1 - t) * om) / so, k2 = Math.sin(t * om) / so;
      v[0] = A[0] * k1 + B[0] * k2; v[1] = A[1] * k1 + B[1] * k2; v[2] = A[2] * k1 + B[2] * k2;
      if (seamCut(v)) started = false;
      var s = screenOf(v);
      if ((unfold < 0.45 && s[2] < -0.02) || (s[2] < -0.9999 && unfold < 0.98)) { started = false; continue; }
      if (!started) { ctx.moveTo(s[0], s[1]); started = true; }
      else ctx.lineTo(s[0], s[1]);
    }
    ctx.stroke();
    if (tick) {
      var m = nrm([A[0] + B[0], A[1] + B[1], A[2] + B[2]]);
      var s2 = screenOf(m);
      if (s2[2] >= -0.02) {
        var mx = s2[0], my = s2[1];
        ctx.beginPath();
        ctx.moveTo(mx, my - 6); ctx.lineTo(mx, my + 6);
        ctx.strokeStyle = rgba(C.ink, 0.75);
        ctx.lineWidth = 1.2;
        ctx.stroke();
      }
    }
    ctx.restore();
  }

  /* Equal Earth is cut at the meridian opposite its centre: a line on the
     sphere that crosses there leaves one edge of the map and comes back at
     the other. A path is broken where two consecutive samples straddle that
     meridian, which is a jump of more than half a turn in longitude about
     the centre; nowhere else does a densely sampled path jump that far. */
  var _sl = null;
  function seamReset() { _sl = null; }
  function seamCut(v) {
    if (eqA <= 0.45) return false;
    var l = wrapLon(Math.atan2(v[0], v[2]) - EQ_MERIDIAN);
    var cut = _sl !== null && Math.abs(l - _sl) > Math.PI;
    _sl = l;
    return cut;
  }
  function eqXY(latDeg, dLonDeg, s) {
    var d = dLonDeg >= 180 ? Math.PI - 1e-6 : (dLonDeg <= -180 ? -Math.PI + 1e-6 : dLonDeg * Math.PI / 180);
    var e = equalEarthFwd(latDeg * Math.PI / 180, EQ_MERIDIAN + d);
    return [eqCx + e[0] * s, eqCy - e[1] * s];
  }
  function degLabel(v, pos, neg) {
    var a = Math.round(Math.abs(v));
    return a === 0 ? "0\u00b0" : a + "\u00b0" + (v > 0 ? pos : neg);
  }
  /* Apportioned words by thirty-degree band of latitude, counted once from
     the marks. The map is equal-area, so a band's share of the surface is
     fixed by its parallels and a band's share of the words can be read
     against it: that is the one comparison a flat equal-area map makes
     honest. */
  var BANDS = (function () {
    var b = [], tot = 0, i;
    for (i = 0; i < 6; i++) b.push({ lo: -90 + 30 * i, hi: -60 + 30 * i, w: 0, n: 0 });
    for (i = 0; i < pts.length; i++) {
      var p = pts[i], m = Math.sqrt(p.x * p.x + p.y * p.y + p.z * p.z) || 1;
      var lat = Math.asin(Math.max(-1, Math.min(1, p.y / m))) * 180 / Math.PI;
      var k = Math.min(5, Math.max(0, Math.floor((lat + 90) / 30)));
      b[k].w += p.w; b[k].n++; tot += p.w;
    }
    b.forEach(function (x) {
      x.share = tot ? x.w / tot : 0;
      x.area = (Math.sin(x.hi * Math.PI / 180) - Math.sin(x.lo * Math.PI / 180)) / 2;
    });
    b.total = tot;
    return b;
  })();
  function drawEqualEarthOutline() {
    var s = eqScale(), i, xy;
    ctx.save();
    ctx.beginPath();
    for (i = -90; i <= 90; i += 3) {
      xy = eqXY(i, -180, s);
      if (i === -90) ctx.moveTo(xy[0], xy[1]); else ctx.lineTo(xy[0], xy[1]);
    }
    for (i = 90; i >= -90; i -= 3) {
      xy = eqXY(i, 180, s);
      ctx.lineTo(xy[0], xy[1]);
    }
    ctx.closePath();
    ctx.fillStyle = dark() ? "rgba(255,255,255,0.018)" : "rgba(0,0,0,0.018)";
    ctx.fill();
    ctx.strokeStyle = C.edge;
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.restore();
  }
  function drawEqualEarthGraticule(alpha) {
    var s = eqScale(), dk = dark();
    var a = Math.max(dk ? 0.5 : 0.58, alpha || 0);
    var d, xy, li, m;
    ctx.save();
    ctx.strokeStyle = tone2(C.edge, a);
    ctx.lineWidth = 0.8;
    ctx.setLineDash([2, 3]);
    var lats = [-60, -30, 0, 30, 60];
    for (li = 0; li < lats.length; li++) {
      ctx.beginPath();
      for (d = -180; d <= 180; d += 6) {
        xy = eqXY(lats[li], d, s);
        if (d === -180) ctx.moveTo(xy[0], xy[1]); else ctx.lineTo(xy[0], xy[1]);
      }
      ctx.stroke();
    }
    for (m = -150; m <= 150; m += 30) {
      ctx.beginPath();
      for (d = -90; d <= 90; d += 5) {
        xy = eqXY(d, m, s);
        if (d === -90) ctx.moveTo(xy[0], xy[1]); else ctx.lineTo(xy[0], xy[1]);
      }
      ctx.stroke();
    }
    ctx.setLineDash([]);
    /* the centre meridian, solid: the line the map is built about */
    ctx.strokeStyle = tone2(C.edge, dk ? 0.75 : 0.8);
    ctx.beginPath();
    for (d = -90; d <= 90; d += 5) {
      xy = eqXY(d, 0, s);
      if (d === -90) ctx.moveTo(xy[0], xy[1]); else ctx.lineTo(xy[0], xy[1]);
    }
    ctx.stroke();
    if (cam.zoom > 1.02) { ctx.restore(); return; }
    /* the parallels named in the left gutter, the meridians under the map,
       in the third ink, which holds 4.5:1 on both papers */
    ctx.fillStyle = C.cou;
    ctx.font = "500 10.5px InterVar, sans-serif";
    ctx.textBaseline = "middle";
    ctx.textAlign = "right";
    for (li = -90; li <= 90; li += 30) {
      xy = eqXY(li, -180, s);
      ctx.fillText(degLabel(li, "N", "S"), Math.min(xy[0], eqXY(0, -180, s)[0]) - 6, xy[1]);
    }
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    var base = eqXY(-90, 0, s)[1] + 6;
    for (m = -120; m <= 120; m += 60) {
      xy = eqXY(-90, m, s);
      var abs = Math.round(wrapLon(EQ_MERIDIAN + m * Math.PI / 180) * 180 / Math.PI);
      ctx.fillText(degLabel(abs, "E", "W"), xy[0], base);
    }
    ctx.restore();
  }
  /* The three origins' names inside the map, each in the band of latitude
     its zone holds; the two dashed parallels that bound them are the ones
     drawDiscs already draws. */
  function drawEqualEarthZones() {
    if (tiny() || ZONES.length < 2 || cam.zoom > 1.02) return;
    var s = eqScale();
    var bands = [["Independent", 1, ZONES[0]], ["Coursework", ZONES[0], ZONES[1]], ["Personal", ZONES[1], -1]];
    ctx.save();
    ctx.font = "650 9.5px InterVar, sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.lineJoin = "round";
    bands.forEach(function (z) {
      var lat = Math.asin((z[1] + z[2]) / 2) * 180 / Math.PI;
      var xy = eqXY(lat, -180, s);
      var t = z[0].toUpperCase().split("").join("\u200a");
      ctx.strokeStyle = C.paper; ctx.lineWidth = 3.5;
      ctx.strokeText(t, xy[0] + 8, xy[1]);
      ctx.fillStyle = C.cou;
      ctx.fillText(t, xy[0] + 8, xy[1]);
    });
    ctx.restore();
  }
  function drawLatitudeBands() {
    var colW = eqBand();
    if (!colW || cam.zoom > 1.02) return;
    var s = eqScale();
    var x0 = eqXY(0, 180, s)[0] + 14, barMax = colW - 50;
    if (barMax < 30) return;
    var top = 0;
    for (var i = 0; i < BANDS.length; i++) top = Math.max(top, BANDS[i].share, BANDS[i].area);
    var k = barMax / (top || 1);
    ctx.save();
    ctx.strokeStyle = tone2(C.edge, 0.9);
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(x0 + 0.5, eqXY(90, 0, s)[1]);
    ctx.lineTo(x0 + 0.5, eqXY(-90, 0, s)[1]);
    ctx.stroke();
    ctx.font = "500 10.5px InterVar, sans-serif";
    ctx.textBaseline = "middle";
    for (i = 0; i < BANDS.length; i++) {
      var b = BANDS[i];
      var yTop = eqXY(b.hi, 0, s)[1], yBot = eqXY(b.lo, 0, s)[1];
      var h = Math.max(2, yBot - yTop - 5), y = yTop + (yBot - yTop - h) / 2;
      ctx.fillStyle = C.ind;
      ctx.fillRect(x0 + 1, y, Math.max(1, b.share * k), h);
      var tx = x0 + 1 + b.area * k;
      ctx.beginPath();
      ctx.moveTo(tx, y - 3); ctx.lineTo(tx, y + h + 3);
      ctx.strokeStyle = C.paper;
      ctx.lineWidth = 3.6;
      ctx.stroke();
      ctx.strokeStyle = C.ink;
      ctx.lineWidth = 1.4;
      ctx.stroke();
      ctx.fillStyle = C.cou;
      ctx.textAlign = "left";
      ctx.fillText((b.share * 100).toFixed(1) + "%", x0 + 6 + Math.max(b.share, b.area) * k, y + h / 2);
    }
    ctx.textAlign = "left";
    ctx.textBaseline = "alphabetic";
    ctx.font = "650 9.5px InterVar, sans-serif";
    ctx.fillStyle = C.cou;
    ctx.fillText("WORDS BY BAND", x0, eqXY(90, 0, s)[1] - 8);
    ctx.textBaseline = "top";
    ctx.font = "500 9.5px InterVar, sans-serif";
    ctx.fillText("| = band\u2019s area", x0, eqXY(-90, 0, s)[1] + 6);
    ctx.restore();
  }

  function chordDepth(a, b) {
    var mx = a.x + b.x, my = a.y + b.y, mz = a.z + b.z;
    var mm = Math.sqrt(mx * mx + my * my + mz * mz) || 1;
    var s = screenOf([mx / mm, my / mm, mz / mm]);
    return s[2];
  }

  function drawChord(a, b, tickAB, tickBA) {
    var A = nrm([a.x, a.y, a.z]), B = nrm([b.x, b.y, b.z]);
    var dot = Math.max(-1, Math.min(1, A[0] * B[0] + A[1] * B[1] + A[2] * B[2]));
    var om = Math.acos(dot), so = Math.sin(om) || 1e-6;
    var flat = isFlat();
    var depth = chordDepth(a, b);
    var frontAlpha = flat ? 0.78 : (0.52 + 0.38 * Math.max(0, Math.min(1, (depth + 0.25) / 1.25)));
    var frontWidth = flat ? 1.05 : (0.85 + 0.45 * Math.max(0, Math.min(1, (depth + 0.2) / 1.2)));
    ctx.save();
    ctx.strokeStyle = tone2(C.lnk, frontAlpha);
    ctx.lineWidth = frontWidth;
    var started = false, v = [0, 0, 0], midX = 0, midY = 0, midOk = false;
    seamReset();
    ctx.beginPath();
    for (var i = 0; i <= 48; i++) {
      var t = i / 48;
      var k1 = Math.sin((1 - t) * om) / so, k2 = Math.sin(t * om) / so;
      v[0] = A[0] * k1 + B[0] * k2; v[1] = A[1] * k1 + B[1] * k2; v[2] = A[2] * k1 + B[2] * k2;
      var cut = seamCut(v);
      var s = screenOf(v);
      if (i === 24) { midX = s[0]; midY = s[1]; midOk = flat || s[2] >= 0.05; }
      if (s[2] < -0.9999 && unfold < 0.98 && eqA < 0.5) { started = false; continue; }
      if (!flat && s[2] < -0.02) { started = false; continue; }
      if (cut) started = false;
      if (!started) { ctx.moveTo(s[0], s[1]); started = true; }
      else { ctx.lineTo(s[0], s[1]); }
    }
    ctx.stroke();
    if (chordDeg && midOk) degChip(om, midX, midY, C.lnk);
    /* globe: the far-side remainder of the same recorded chord, dashed */
    if (!flat) {
      ctx.save();
      ctx.setLineDash([2, 4]);
      ctx.strokeStyle = tone2(C.lnk, dark() ? 0.2 : 0.18);
      ctx.lineWidth = 0.85;
      started = false;
      ctx.beginPath();
      for (i = 0; i <= 48; i++) {
        t = i / 48;
        k1 = Math.sin((1 - t) * om) / so; k2 = Math.sin(t * om) / so;
        s = screenOf([A[0] * k1 + B[0] * k2, A[1] * k1 + B[1] * k2,
                      A[2] * k1 + B[2] * k2]);
        if (s[2] >= -0.02) { started = false; continue; }
        if (!started) { ctx.moveTo(s[0], s[1]); started = true; }
        else ctx.lineTo(s[0], s[1]);
      }
      ctx.stroke();
      ctx.restore();
    }
    if (tickAB) chordTick(A, B, om, so, 0.72);
    if (tickBA) chordTick(A, B, om, so, 0.28);
    ctx.restore();
  }
  /* The angle a great-circle arc subtends at the centre, printed on a small
     plate at the arc's midpoint: the separation the sphere encodes, read off
     rather than guessed from a projected length that every view distorts. */
  var chordDeg = false;
  function degChip(om, x, y, col) {
    if (tiny()) return;
    var txt = (om * 180 / Math.PI).toFixed(1) + "\u00b0";
    ctx.save();
    ctx.setLineDash([]);
    ctx.font = "600 10px InterVar, sans-serif";
    var tw = ctx.measureText(txt).width + 8;
    ctx.fillStyle = C.paper;
    ctx.fillRect(x - tw / 2, y - 8, tw, 16);
    ctx.strokeStyle = tone2(col, 0.8);
    ctx.lineWidth = 1;
    ctx.strokeRect(x - tw / 2 + 0.5, y - 7.5, tw - 1, 15);
    ctx.fillStyle = C.ink;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(txt, x, y + 0.5);
    ctx.restore();
  }
  function chordTick(A, B, om, so, t) {
    var k1 = Math.sin((1 - t) * om) / so, k2 = Math.sin(t * om) / so;
    var k3 = Math.sin((1 - t - 0.02) * om) / so, k4 = Math.sin((t + 0.02) * om) / so;
    var s = screenOf([A[0] * k1 + B[0] * k2, A[1] * k1 + B[1] * k2,
                      A[2] * k1 + B[2] * k2]);
    if (s[2] < -0.02) return;
    var s2 = screenOf([A[0] * k3 + B[0] * k4, A[1] * k3 + B[1] * k4,
                       A[2] * k3 + B[2] * k4]);
    var dx = s2[0] - s[0], dy = s2[1] - s[1];
    var dl = Math.sqrt(dx * dx + dy * dy) || 1;
    var px = -dy / dl * 4, py = dx / dl * 4;
    ctx.beginPath();
    ctx.moveTo(s[0] - px, s[1] - py); ctx.lineTo(s[0] + px, s[1] + py);
    ctx.strokeStyle = tone2(C.lnk, 0.95);
    ctx.lineWidth = 1.2;
    ctx.stroke();
  }

  /* great-circle arcs from one place to several, drawn dotted; when an owner
     is active in the Owner Ledger, its arc is drawn solid in --ref without
     moving the mark, camera, or view */
  /* The owner a reader is pointing at in the ledger or the comparison: its
     arc comes forward on the sphere while the pointer is on its row. */
  var hoverOwner = null;
  function drawFan(from, targets, activeSlug, chips) {
    ctx.save();
    targets.forEach(function (g) {
      var isAct = activeSlug && g.slug === activeSlug;
      var isHov = hoverOwner && g.slug === hoverOwner;
      ctx.setLineDash(isAct || isHov ? [] : [2, 5]);
      ctx.strokeStyle = isAct ? C.act : (isHov ? C.ink : rgba(C.ink, 0.46));
      ctx.lineWidth = isAct ? 1.8 : (isHov ? 1.6 : 1);
      var a = nrm(from), b = nrm([g.x, g.y, g.z]);
      var dot = Math.max(-1, Math.min(1, a[0] * b[0] + a[1] * b[1] + a[2] * b[2]));
      var om = Math.acos(dot), so = Math.sin(om) || 1e-6;
      var started = false, v = [0, 0, 0], mx = 0, my = 0, mok = false;
      seamReset();
      ctx.beginPath();
      for (var i = 0; i <= 48; i++) {
        var t = i / 48;
        var k1 = Math.sin((1 - t) * om) / so, k2 = Math.sin(t * om) / so;
        v[0] = a[0] * k1 + b[0] * k2; v[1] = a[1] * k1 + b[1] * k2; v[2] = a[2] * k1 + b[2] * k2;
        var cut = seamCut(v);
        var s = screenOf(v);
        if (i === 24) { mx = s[0]; my = s[1]; mok = unfold > 0.45 || eqA > 0.45 || s[2] >= 0.05; }
        if ((unfold < 0.45 && s[2] < -0.02) || (s[2] < -0.9999 && unfold < 0.98)) { started = false; continue; }
        if (cut) started = false;
        if (!started) { ctx.moveTo(s[0], s[1]); started = true; }
        else ctx.lineTo(s[0], s[1]);
      }
      ctx.stroke();
      if (mok && (isAct || isHov || (chips && targets.length <= 4))) {
        degChip(om, mx, my, isAct ? C.act : C.ink);
      }
    });
    ctx.restore();
  }

  function drawPlanRings() {
    var r = R(), dk = dark();
    ctx.save();
    ctx.strokeStyle = tone2(C.edge, (dk ? 0.5 : 0.58) * Math.min(1, unfold));
    ctx.lineWidth = 1;
    [30, 60, 90, 120, 150].forEach(function (deg) {
      var c = deg * Math.PI / 180;
      /* 90 degrees lands at R/sqrt(2) under the scaled LAEA */
      ctx.beginPath();
      ctx.arc(cx, cy, r * Math.sin(c / 2), 0, Math.PI * 2);
      ctx.stroke();
    });
    /* each ring named on one ray, as degrees from the centre of the disc;
       the rim is the point opposite the centre, 180 degrees away */
    if (unfold > 0.9 && cam.zoom <= 1.02 && !tiny()) {
      var ang = -Math.PI / 2 + 0.42, ca = Math.cos(ang), sa = Math.sin(ang);
      ctx.font = "500 10px InterVar, sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.lineJoin = "round";
      [30, 60, 90, 120, 150].forEach(function (deg) {
        var rr = r * Math.sin(deg * Math.PI / 360);
        var t = deg + "\u00b0";
        ctx.strokeStyle = C.paper; ctx.lineWidth = 3.5;
        ctx.strokeText(t, cx + ca * rr, cy + sa * rr);
        ctx.fillStyle = C.cou;
        ctx.fillText(t, cx + ca * rr, cy + sa * rr);
      });
    }
    ctx.restore();
  }
  /* The home plate's divided circle, on this sphere: one-degree ticks graded
     at five, ten, thirty and ninety, numerals every thirty turned upright on
     the lower half, diamonds at the cardinals, a double outer rule and an
     inner hairline. The degrees are screen bearings about the centre, the
     same position angle the home plate prints. The metal is --ink-3 and the fine
     ticks are --accent, so both themes take it from the stylesheet. */
  function drawBezel() {
    var r = R(), dk = dark(), small = narrow();
    var Rs = r * 1.112, Ro = r * 1.132, Ri = r * 1.036;
    var thin = small ? 0.72 : 1, deg = Math.PI / 180;
    ctx.save();
    ctx.translate(cx, cy);
    ctx.strokeStyle = tone2(C.metal, dk ? 0.3 : 0.36);
    ctx.lineWidth = 0.6;
    ctx.beginPath(); ctx.arc(0, 0, Ro, 0, Math.PI * 2); ctx.stroke();
    ctx.strokeStyle = tone2(C.metal, dk ? 0.62 : 0.66);
    ctx.lineWidth = 0.85;
    ctx.beginPath(); ctx.arc(0, 0, Rs, 0, Math.PI * 2); ctx.stroke();
    ctx.strokeStyle = tone2(C.ind, dk ? 0.38 : 0.36);
    ctx.lineWidth = 0.55;
    ctx.beginPath(); ctx.arc(0, 0, Ri, 0, Math.PI * 2); ctx.stroke();
    ctx.font = "600 10px InterVar, sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    for (var i = 0; i < 360; i++) {
      var card = i % 90 === 0, maj10 = i % 10 === 0, maj5 = i % 5 === 0;
      if (small && !maj5) { ctx.rotate(deg); continue; }
      var len = (card ? 15 : i % 30 === 0 ? 13 : maj10 ? 10 : maj5 ? 6.5 : 3.5) * thin;
      ctx.strokeStyle = tone2(maj10 ? C.metal : C.ind, card ? 0.96 : maj5 ? 0.8 : (dk ? 0.42 : 0.55));
      ctx.lineWidth = card ? 1.25 : maj10 ? 0.95 : 0.55;
      ctx.beginPath();
      ctx.moveTo(0, -Rs + 0.5);
      ctx.lineTo(0, -Rs + len);
      ctx.stroke();
      if (card && !small) {
        ctx.fillStyle = tone2(C.metal, 0.92);
        ctx.beginPath();
        ctx.moveTo(0, -Ro - 2.4); ctx.lineTo(2.4, -Ro);
        ctx.lineTo(0, -Ro + 2.4); ctx.lineTo(-2.4, -Ro);
        ctx.closePath();
        ctx.fill();
      }
      if (i % 30 === 0 && !small) {
        ctx.save();
        ctx.fillStyle = C.metal;
        if (i > 90 && i < 270) {
          ctx.translate(0, -Ro - 10.5);
          ctx.rotate(Math.PI);
          ctx.fillText(i + "\u00b0", 0, 0);
        } else {
          ctx.fillText(i + "\u00b0", 0, -Ro - 10.5);
        }
        ctx.restore();
      }
      ctx.rotate(deg);
    }
    ctx.restore();
  }
  function drawReticle() {
    if (R() <= Math.min(W, H) / 2) return;
    var s = 44, x = W - s - 8, y = 8;
    ctx.save();
    ctx.strokeStyle = C.edge;
    ctx.lineWidth = 1;
    ctx.strokeRect(x, y, s, s);
    var front = Math.cos(cam.pitch) >= 0;
    ctx.beginPath();
    ctx.arc(x + s / 2, y + s / 2, 14, 0, Math.PI * 2);
    if (front) { ctx.fillStyle = tone2(C.ink, 0.18); ctx.fill(); }
    ctx.stroke();
    var fy = Math.sin(cam.pitch), fx = Math.cos(cam.pitch);
    ctx.beginPath();
    ctx.moveTo(x + s / 2, y + s / 2);
    ctx.lineTo(x + s / 2 + 12 * Math.sin(cam.yaw) * fx, y + s / 2 - 12 * fy);
    ctx.stroke();
    ctx.fillStyle = C.ink;
    ctx.font = "600 8px InterVar, sans-serif";
    ctx.fillText(front ? "front" : "back", x + 6, y + s - 5);
    ctx.restore();
  }
  function drawSpiral() {
    if (!(focus || cam.zoom > 2.2)) return;
    var g = focus || (hover && hover.r);
    if (!g || !g.items || g.items.length < 2) return;
    var radPx = R() * Math.sin(g.disc || 0.08);
    if (radPx < 90 && !focus) return;
    ctx.save();
    ctx.strokeStyle = tone2(C.lnk, 0.35);
    ctx.lineWidth = 1;
    ctx.beginPath();
    var started = false;
    g.items.forEach(function (p) {
      if (unfold < 0.45 && p.sz < 0) { started = false; return; }
      if (!started) { ctx.moveTo(p.sx, p.sy); started = true; }
      else ctx.lineTo(p.sx, p.sy);
    });
    ctx.stroke();
    ctx.restore();
  }

  var order = [];
  function draw() {
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    cv.setAttribute("data-yaw", cam.yaw.toFixed(3));
    cv.setAttribute("data-pitch", cam.pitch.toFixed(3));
    cv.setAttribute("data-zoom", cam.zoom.toFixed(3));
    cv.setAttribute("data-unfold", unfold.toFixed(3));
    cv.setAttribute("data-equal", eqA.toFixed(3));
    if (eqA > 0.5) {
      drawEqualEarthOutline();
      drawEqualEarthGraticule(gridA);
    } else {
      drawSilhouette();
      drawReferenceFrame();
      drawBezel();
      drawGraticule(unfold > 0.2 ? Math.max(gridA, 0.55) : gridA);
      if (unfold > 0.2) drawPlanRings();
    }
    drawDiscs();
    drawTargetAxes(hover);
    drawStems(true);
    /* Flown in, the silhouette runs off the frame, so the document's own cap
       is drawn as the boundary the reader is inside. */
    if (focus) drawCap(focus, focusCapDeg(focus), true);

    (staged && staged.geom || []).forEach(function (g) {
      if (g.cap) drawCap(g.cap, g.deg, true);
      if (g.parallel !== undefined) drawParallel(g.parallel);
      if (g.fan) drawFan(g.fan, g.to);
      if (g.arc) drawArc(g.arc, g.to, g.tick);
    });
    /* pointing at or selecting a shared heading draws the measured fan to
       the documents that carry it; an active owner in the Owner Ledger gets
       the solid highlighted arc without moving coordinates, camera, or view */
    var fanMark = (hover && hover.owners && hover.owners.length > 1) ? hover
      : (selMark && selMark.owners && selMark.owners.length > 1 ? selMark : null);
    if (fanMark && !staged) {
      var htg = [];
      for (var ho = 0; ho < fanMark.owners.length; ho++) {
        var hg = fanMark.owners[ho].r || bySlug[fanMark.owners[ho].s];
        if (hg) htg.push(hg);
      }
      var actSlug = (selMark === fanMark && selOwner) ? selOwner.s : null;
      if (htg.length) drawFan([fanMark.x, fanMark.y, fanMark.z], htg, actSlug, selMark === fanMark);
    }

    /* Depth-sorted geodesic constellations: sort indices by midpoint depth
       while preserving the exact FACTS.lk drawChord call forms checked by 50. */
    var att = (T.on && T.reg) || (hover && hover.r) || wlR;
    if (att && att.lk && att.lk.length && (!staged || T.on) && !focus) {
      var attIdx = [];
      for (var ai = 0; ai < att.lk.length; ai++) attIdx.push(ai);
      attIdx.sort(function (u, v) { return chordDepth(att, att.lk[u].g) - chordDepth(att, att.lk[v].g); });
      chordDeg = att.lk.length <= 3;
      for (var ac = 0; ac < attIdx.length; ac++) {
        var lc = attIdx[ac];
        var lke = att.lk[lc];
        drawChord(att, lke.g, lke.out, lke.into);
      }
      chordDeg = false;
    }
    if (lensWant && !att && !staged && !focus) {
      var rolePairs = [];
      for (var ri = 0; ri < regions.length; ri++) {
        var rg = regions[ri];
        if (!rg.lens || !rg.lk) continue;
        for (var rj = 0; rj < rg.lk.length; rj++) {
          if (!rg.lk[rj].g.lens || rg.lk[rj].g.slug < rg.slug) continue;
          rolePairs.push({ g: rg, j: rj, z: chordDepth(rg, rg.lk[rj].g) });
        }
      }
      rolePairs.sort(function (u, v) { return u.z - v.z; });
      for (var rp = 0; rp < rolePairs.length; rp++) {
        var g = rolePairs[rp].g, lj = rolePairs[rp].j;
        var lke = g.lk[lj];
        drawChord(g, lke.g, lke.out, lke.into);
      }
    }

    /* leaders under the marks. A leader breaks where the bezel prints 120
       degrees and goes on past it, so the numeral stays readable */
    ctx.save();
    if (eqA <= 0.5 && !narrow()) {
      var rn = R() * 1.132 + 10.5, a120 = 2 * Math.PI / 3;
      ctx.beginPath();
      ctx.rect(0, 0, W, H);
      ctx.rect(cx + Math.sin(a120) * rn - 15, cy - Math.cos(a120) * rn - 8, 30, 16);
      ctx.clip("evenodd");
    }
    ctx.strokeStyle = rgba(C.strong, 0.9);
    ctx.lineWidth = 1;
    for (var q = 0; q < labels.length; q++) {
      var L = labels[q];
      if (L.hidden || !L.lead || printing) continue;
      var lp = L.p;
      ctx.beginPath();
      ctx.moveTo(lp.sx, lp.sy);
      ctx.lineTo(L.ax, L.ay);
      ctx.stroke();
    }
    ctx.restore();

    if (order.length !== pts.length) order = pts.slice();
    order.sort(function (a, b) { return a.sz - b.sz; });

    var litFn = staged && staged.lit, toneFn = staged && staged.tone;
    var L = lightTerms();
    var lod = cam.zoom;
    for (var passM = 0; passM < 2; passM++) {
    for (var i = 0; i < order.length; i++) {
      var p = order[i];
      if ((passM === 0) !== (p.sz < 0 && !isFlat())) continue;
      var t = isFlat() ? 1 : (p.sz + 1) / 2;
      var boost = litFn ? litFn(p) : (p.on ? 1 : 0.14);
      if (!litFn && !p.on) boost = 0.14;
      if (filter && !litFn) boost = p.on ? 2.1 : 0.22;
      if (focus) boost = hasOwner(p, focus) ? 2.1 : 0.34;
      /* the survey: while it holds a document, that territory carries the
         emphasis and the rest recedes a step, never below legibility */
      if (svy.on && svy.r && !litFn && !filter && !focus) {
        boost = hasOwner(p, svy.r) ? 1.5 : 0.82;
      }
      /* a document name under the pointer lights its territory; relative,
         so an authored stop keeps its structure while the named cap comes
         forward. The connection drawn is the one the data records. */
      if (wlR && !focus) {
        boost = hasOwner(p, wlR) ? Math.max(boost, 1.7) : boost * 0.55;
      }
      /* a role carried from home lights that role's documents and lets
         the rest recede, the same claim the home sphere makes */
      if (lensWant && !litFn && !filter && !focus) {
        boost = inLens(p, lensWant) ? Math.max(boost, 1.35) : boost * 0.38;
      }
      var lf = 0;
      if (L) {
        lf = lightOf(p, L);
        /* what the light does not reach steps back; the lit territory and
           the far ends of its strings step back less; what it reaches comes
           to full strength */
        var rec = L.rec;
        if (L.g && p.r === L.g) rec = Math.min(1, rec * 1.25);
        else if (T.lk[p.r.slug]) rec = Math.min(1, rec * 1.15);
        var out = boost * rec, full = Math.max(boost, 2);
        boost = out + (full - out) * lf;
      }
      var a = (0.10 + 0.80 * t) * Math.min(2.4, boost);
      if (p.sz < 0 && unfold < 0.45) a = Math.min(a, dark() ? 0.15 : 0.19);
      if (a < 0.02) continue;
      /* area follows the apportioned word weight, which is what the first
         label and the key say; heading level is kept in the index, not drawn */
      var rad = ((0.55 + 0.028 * Math.sqrt(p.w)) + 2.0 * t) * Math.max(0.52, Math.min(1.12, R() / 260));
      if (unfold > 0.02) {
        var rhoCam = Math.sqrt(Math.max(0, 1 - p.sz * p.sz));
        var radP = laeaRadius(p.sz, rhoCam, unfold);
        var local = rhoCam > 1e-6 ? radP / Math.max(rhoCam, 1e-6) : 1;
        /* Planisphere compresses the rim; marks follow that local scale so
           they do not blob together on a 390px or 1440px stage. */
        rad *= Math.max(0.42, Math.min(1.05, (1 - unfold) + unfold * Math.min(1, local)));
      }
      var isHover = hover === p && !peeked;
      var isSel = selMark === p;
      var kin = hover && hover.r === p.r && !focus;
      var tone = toneFn ? toneFn(p) : null;
      if (focus) {
        /* the document keeps its encoding; the neighbours recede */
        if (!hasOwner(p, focus)) tone = "field";
        else rad += 1.1;
      }
      if (filter && p.on && !litFn) { rad += 1.5; tone = "hit"; }
      if (isSel) { rad += 2.0; a = 1; }
      if (isHover) { rad += 2.4; a = 1; }
      else if (kin) { a = Math.min(1, a + 0.2); }

      var foreshort = unfold > 0.45 ? 1 : Math.max(0.22, Math.abs(p.sz));
      var rot = Math.atan2(p.sy - cy, p.sx - cx);
      ctx.beginPath();
      ctx.ellipse(p.sx, p.sy, rad, rad * foreshort, rot, 0, Math.PI * 2);
      if (tone === "warn" || tone === "hit") {
        ctx.fillStyle = tone2(tone === "hit" ? C.ind : C.ref, a); ctx.fill();
      } else if (tone === "ring") {
        /* counted by the label, so drawn as a ring a reader can point at */
        ctx.strokeStyle = tone2(C.ref, Math.min(1, a));
        ctx.lineWidth = 1.4; ctx.stroke();
      } else if (tone === "field") {
        /* the receded corpus, at the non-text-contrast token */
        ctx.fillStyle = tone2(C.edge, a); ctx.fill();
      } else if (tone === "ind") {
        ctx.fillStyle = tone2(C.ind, a); ctx.fill();
      } else if (p.r.surface === "course") {
        ctx.strokeStyle = tone2(C.cou, Math.min(1, a * 1.25));
        /* an outline already drawn at full alpha can only come forward under
           the light by weight; its radius, which is data, does not move */
        ctx.lineWidth = 1.15 + (L && L.dk ? 0.6 : 0.45) * lf; ctx.stroke();
      } else if (p.r.surface === "author") {
        /* the author's anchor: ink, ringed in the chord colour */
        ctx.fillStyle = tone2(C.ink, Math.min(1, a + 0.2)); ctx.fill();
        ctx.beginPath();
        ctx.ellipse(p.sx, p.sy, rad + 2.4, (rad + 2.4) * foreshort, rot, 0, Math.PI * 2);
        ctx.strokeStyle = tone2(C.lnk, Math.min(1, a)); ctx.lineWidth = 1; ctx.stroke();
      } else if (p.r.kind === "Tool") {
        ctx.fillStyle = tone2(C.too, a); ctx.fill();
      } else {
        /* lighter accent, but not under the 3:1 floor for a keyed
           category: measured at the pixel, 4.4:1 on paper */
        ctx.fillStyle = tone2(C.ind, p.r.surface === "personal" ? a * 0.85 : a);
        ctx.fill();
      }
      if (!staged && p.seen) {
        /* a passage this browser has opened, ringed: the reader's own
           trail through the corpus, kept in this browser alone */
        ctx.beginPath();
        ctx.ellipse(p.sx, p.sy, rad + 2.6, (rad + 2.6) * foreshort, rot, 0, Math.PI * 2);
        ctx.strokeStyle = tone2(C.ink, Math.min(0.55, 0.2 + 0.35 * t));
        ctx.lineWidth = 1;
        ctx.stroke();
      }
      if (isSel) {
        ctx.beginPath();
        ctx.ellipse(p.sx, p.sy, rad + 5.2, (rad + 5.2) * foreshort, rot, 0, Math.PI * 2);
        ctx.strokeStyle = C.act; ctx.lineWidth = 1.6; ctx.stroke();
      }
      if (isHover) {
        ctx.beginPath();
        ctx.ellipse(p.sx, p.sy, rad + 4.5, (rad + 4.5) * foreshort, rot, 0, Math.PI * 2);
        ctx.strokeStyle = C.ink; ctx.lineWidth = 1; ctx.stroke();
      } else if (staged && staged.name && staged.name.length <= 2 &&
                 staged.name.indexOf(p) > -1) {
        /* one mark, named: findable in a field of 1,246 others */
        ctx.beginPath();
        ctx.ellipse(p.sx, p.sy, rad + 5.5, (rad + 5.5) * foreshort, rot, 0, Math.PI * 2);
        ctx.strokeStyle = rgba(C.ink, 0.7); ctx.lineWidth = 1; ctx.stroke();
      }
      if (lod > 3.8 && p.lvl >= 3 && p.r === (focus || (hover && hover.r))) {
        ctx.fillStyle = tone2(C.ink, 0.7);
        ctx.font = "600 9px InterVar, sans-serif";
        ctx.fillText((p.k < 10 ? "0" : "") + p.k, p.sx + rad + 3, p.sy + 3);
      }
    }
    }
    drawStems(false);
    if (eqA > 0.5) { drawEqualEarthZones(); drawLatitudeBands(); }
    drawLight(L);
    drawReticle();
    drawSpiral();
  }

  /* ------------------------------------------------- light: drawing ---
     Two parts, and they answer to different things. The rim is the
     document's own disc, the edge the placement rule already gives it, so
     the light never draws a second circle beside the one that is there.
     The pool inside it follows the reader: full across one median
     document's disc about where they point, falling away (cos squared) to
     nothing at the width of the largest disc. Inside the rim the territory
     is half lit, so moving across it feels like a light moving rather than
     a selection held.

     The faces differ in what the edge does. In OBSIDIAN the pool spills
     past the rim, as a torch's beam does in the dark, and the receded
     field goes deeper, because saturated blue on near-black otherwise
     competes with the pool. In ARCHIVAL LIGHT a shaded desk lamp on paper
     stops at its edge: the pool is clipped to the rim and the rim is inked
     hard. Between documents there is no rim, only a crosshair where the
     light is and the pool. */
  function lightTerms() {
    if (!T.on || !T.v || !(DISC_MED > 0)) return null;
    var dk = dark();
    return { dk: dk, v: T.v, g: T.reg,
             cIn: Math.cos(DISC_MED), cOut: Math.cos(Math.max(DISC_MED, DISC_MAX)),
             gIn: T.reg ? Math.cos(T.reg.disc) : 2,
             rec: (focus || (staged && staged.lit)) ? 1 : (dk ? 0.45 : 0.62) };
  }
  function lightOf(p, L) {
    if ((unfold < 0.45 && p.sz <= 0) || !p.on) return 0;
    var u = p.tool ? 1 / 1.13 : 1, v = L.v;
    var d = (p.x * v[0] + p.y * v[1] + p.z * v[2]) * u;
    var pool = 0;
    if (d >= L.cIn) pool = 1;
    else if (d > L.cOut) {
      var f = (Math.acos(d) - DISC_MED) / (Math.acos(L.cOut) - DISC_MED);
      pool = Math.cos(f * Math.PI / 2); pool *= pool;
    }
    if (!L.g) return pool;
    var g = L.g, inG = p.r === g ||
      (p.x * g.x + p.y * g.y + p.z * g.z) * u >= L.gIn;
    if (inG) return Math.max(0.5, pool);
    return L.dk ? pool : 0;
  }
  function drawLight(L) {
    if (!L) return;
    if (L.g && L.g.disc > 0 && !focus) {
      smallCircle([L.g.x, L.g.y, L.g.z], L.g.disc, tone2(C.ink, L.dk ? 0.62 : 0.88), 1.2, null);
    } else if (!L.g) {
      var s = screenOf(L.v);
      if (s[2] <= 0) return;
      var x = s[0], y = s[1];
      ctx.save();
      ctx.strokeStyle = tone2(C.ink, L.dk ? 0.62 : 0.75);
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(x - 7, y); ctx.lineTo(x - 2, y);
      ctx.moveTo(x + 2, y); ctx.lineTo(x + 7, y);
      ctx.moveTo(x, y - 7); ctx.lineTo(x, y - 2);
      ctx.moveTo(x, y + 2); ctx.lineTo(x, y + 7);
      ctx.stroke();
      ctx.restore();
    }
  }

  /* --------------------------------------------------------- labels --- */
  function labelMax() { return focus ? 136 : 190; }
  var labels = [], labelAt = 0, labelBoxes = [], namedNote = false;
  var COL = 132;
  /* the steepest a leader may run, as a rise over its horizontal reach */
  var SLOPE = 0.85;

  /* Room for the backing plate a name stands on, plus clear air above and
     below it, so two names never read as one block. */
  function gap() { return focus ? 16 : 25; }
  /* the crumb and the hint own the top and bottom bands */
  function padTop() { return focus || (staged && staged.name) ? 30 : 12; }
  function padBot() { return narrow() ? 12 : 34; }
  function ringX() {
    /* Clear of the thing being named, not of the whole sphere: flown in, the
       cap is smaller than the frame even when the sphere is not. */
    if (focus) {
      var capR = R() * Math.sin(focusCapDeg(focus) * Math.PI / 180);
      return Math.max(70, Math.min(capR + 18, cx - 108));
    }
    var base = tiny() ? cx - 8 : Math.min(R() + 24, Math.max(120, cx - 92));
    if (eqA <= 0.5 && !focus && !narrow()) {
      var Ro = R() * 1.132;
      /* Numerals sit 10.5px outside the outer ring, so the ladder starts
         past the numeral rather than on the ring itself. */
      base = Math.max(base, Ro + 10.5 + 18);
    }
    return base;
  }

  function boxHits(box, obstacles, px, py) {
    for (var i = 0; i < obstacles.length; i++) {
      var o = obstacles[i];
      if (!(box[2] < o[0] - px || box[0] > o[2] + px ||
            box[3] < o[1] - py || box[1] > o[3] + py)) return true;
    }
    return false;
  }

  /* Canvas-drawn type the DOM names must not cover: Equal Earth parallels,
     zone names, the meridian strip and the band histogram; Globe 30 degree
     numerals, which sit outside the outer bezel ring. */
  function canvasObstacles() {
    var boxes = [];
    if (eqA > 0.5 && cam.zoom <= 1.02) {
      var es = eqScale();
      var leftG = eqXY(0, -180, es)[0] + 2;
      boxes.push([0, 0, leftG, H]);
      var botM = eqXY(-90, 0, es)[1];
      boxes.push([leftG, botM - 6, W, H]);
      if (ZONES.length >= 2) {
        var zbands = [["Independent", 1, ZONES[0]], ["Coursework", ZONES[0], ZONES[1]], ["Personal", ZONES[1], -1]];
        zbands.forEach(function (z) {
          var lat = Math.asin((z[1] + z[2]) / 2) * 180 / Math.PI;
          var zxy = eqXY(lat, -180, es);
          var zw = 8 + z[0].length * 9;
          boxes.push([zxy[0] + 4, zxy[1] - 14, zxy[0] + zw, zxy[1] + 14]);
        });
      }
      var xR = eqXY(0, 180, es)[0] + 6;
      boxes.push([xR, 0, W, H]);
    } else if (eqA <= 0.5 && !narrow()) {
      /* drawBezel prints the 30 degree numerals whenever the stage is not
         narrow, including the default zoom of 1.22 after Skip. */
      var RoB = R() * 1.132, Rn = RoB + 10.5, dB = Math.PI / 180;
      for (var ob = 0; ob < 360; ob += 30) {
        var nx = cx + Math.sin(ob * dB) * Rn, ny = cy - Math.cos(ob * dB) * Rn;
        var hw = (ob % 90 === 0) ? 18 : 22;
        boxes.push([nx - hw, ny - 11, nx + hw, ny + 11]);
      }
    }
    return boxes;
  }

  function fitClearBox(lx, ly, w, h, obstacles, kept) {
    var tries = [[lx, ly]];
    var outward = (lx + w / 2 < cx) ? -1 : 1;
    tries.push([lx + outward * 14, ly], [lx + outward * 28, ly]);
    tries.push([lx, ly - 18], [lx, ly + 18], [lx, ly - 32], [lx, ly + 32]);
    tries.push([lx + outward * 14, ly - 18], [lx + outward * 14, ly + 18]);
    tries.push([outward < 0 ? 2 : W - w - 2, ly]);
    tries.push([outward < 0 ? 2 : W - w - 2, ly - 22], [outward < 0 ? 2 : W - w - 2, ly + 22]);
    for (var i = 0; i < tries.length; i++) {
      var x = Math.max(2, Math.min(W - w - 2, tries[i][0]));
      var y = Math.max(2, Math.min(H - h - 2, tries[i][1]));
      var box = [x, y, x + w, y + h];
      if (!boxHits(box, obstacles, 3, 2) && !boxHits(box, kept, 6, 4)) return box;
    }
    return null;
  }

  function labelText(p, full) {
    if (full) return p.t;
    /* Flown in, the panel carries every heading in full, so a name on the
       sphere only has to identify a dot, and a short one fits beside it. */
    var lim = focus ? (tiny() ? 20 : 24) : tiny() ? 30 : 44;
    return p.t.length > lim
      ? p.t.slice(0, lim - 2).replace(/[ ,:;\u2014-]+$/, "") + "\u2026" : p.t;
  }
  var _mc = {}, _mcn = 0;
  function measure(text, font) {
    var k = font + "|" + text;
    if (_mc[k] !== undefined) return _mc[k];
    if (_mcn > 900) { _mc = {}; _mcn = 0; }
    ctx.save(); ctx.font = font;
    var w = ctx.measureText(text).width;
    ctx.restore();
    _mcn++;
    return (_mc[k] = w);
  }
  var _font = null;
  function labelFont() {
    if (_font) return _font;
    var probe = document.createElement("a");
    probe.className = "alab";
    probe.style.visibility = "hidden";
    labelBox.appendChild(probe);
    var s = getComputedStyle(probe);
    var f = s.fontWeight + " " + s.fontSize + " " + s.fontFamily;
    labelBox.removeChild(probe);
    _font = f.indexOf("px") > -1 ? f : "400 12px InterVar, sans-serif";
    return _font;
  }

  /* Which marks earn a name. Occlusion first: a mark on the far side is not a
     candidate at all. Then relevance: a mark the current label is about, or
     one the search matched, or a shallower heading, outranks a fourth-level
     heading nobody asked about. */
  function priority(p) {
    /* A staged view names only what its label is talking about. Ten unrelated
       headings scattered over a claim about something else is noise dressed as
       richness. */
    if (staged && staged.lit) {
      if (!staged.name || staged.name.indexOf(p) < 0) return -1;
      return 10 + p.sz;
    }
    if (unfold < 0.45 && p.sz < 0.18) return -1;
    if (!p.on) return -1;
    var s = unfold > 0.45 ? 0.55 + 0.2 * Math.max(0, p.sz) : p.sz;
    if (lensWant && inLens(p, lensWant)) s += 1.4;
    if (p.k === 1) s += 0.35;
    if (focus && hasOwner(p, focus)) s += 2;
    if (filter && p.on) s += 1.5;
    if (!filter && !focus) s += (4 - Math.min(4, p.lvl)) * 0.12;
    if (p.shared > 1) s += 0.25;
    return s;
  }

  /* ------------------------------------------------- the plate's names ---
     The whole sphere at rest, or with a role chosen, names documents in the
     margin beside the ring. A name is the document's own title, it is
     never cut short, and it stands clear of the ring and its numerals; one
     that no place in the margin can hold whole is left to the index. */
  function plateMode() {
    return !focus && !filter && !(staged && staged.lit) && !tiny() &&
      unfold < 0.45 && eqA <= 0.5 && cam.zoom < 1.6;
  }
  /* one line, or the split into two that makes the narrower block */
  function nameBlock(text) {
    var font = labelFont(), one = measure(text, font) + 12, words = text.split(" "), two = one;
    for (var i = 1; i < words.length; i++) {
      two = Math.min(two, 12 + Math.max(measure(words.slice(0, i).join(" "), font),
                                        measure(words.slice(i).join(" "), font)));
    }
    /* the sheet stops one line at 12.5rem, so a longer name takes two or stays off */
    return { one: one > 196 ? Infinity : Math.ceil(one), two: Math.ceil(two) + 1 };
  }
  function pickPlate() {
    var cand = pts.filter(function (p) {
      return p.k === 1 && p.r && p.sz > 0.12 && (!lensWant || inLens(p, lensWant));
    });
    cand.sort(function (a, b) { return (b.r.n - a.r.n) || (b.sz - a.sz); });
    cand.forEach(function (p) {
      p.ltxt = p.r.title;
      p.block = nameBlock(p.ltxt);
    });
    return cand;
  }
  function placePlate(take) {
    var out = [], boxes = [], runs = [], rim = ringX();
    var top = padTop(), bot = H - padBot() - 14, most = lensWant ? 14 : 10;
    function crosses(a, b, c, d) {
      function o(p, q, r) { return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]); }
      return o(a, b, c) * o(a, b, d) < 0 && o(c, d, a) * o(c, d, b) < 0;
    }
    take.forEach(function (p) {
      p.lx = undefined;
      if (out.length >= most || p.sz < 0.12) return;
      var left = p.sx < cx;
      for (var step = 0; step <= 16; step++) {
        for (var sgn = step ? -1 : 1; sgn <= 1; sgn += 2) {
          for (var rows = 1; rows <= 2; rows++) {
            var w = rows === 1 ? p.block.one : p.block.two, h = rows * 15 + 3;
            var y = p.sy + sgn * step * 7, y0 = y - h / 2, y1 = y + h / 2;
            if (y0 < top || y1 > bot) continue;
            var dy = y0 <= cy && y1 >= cy ? 0 : Math.min(Math.abs(y0 - cy), Math.abs(y1 - cy));
            var half = Math.sqrt(Math.max(0, rim * rim - dy * dy)) + 6;
            var x0 = left ? cx - half - w : cx + half;
            if (x0 < 2 || x0 + w > W - 2) continue;
            var box = [x0, y0, x0 + w, y1], lx = left ? x0 + w : x0;
            if (Math.abs(y - p.sy) > SLOPE * Math.abs(lx - p.sx) + 6) continue;
            if (boxHits(box, boxes, 8, 7)) continue;
            var a = [p.sx, p.sy], b = [lx, y], bad = false;
            for (var r = 0; r < runs.length && !bad; r++) bad = crosses(a, b, runs[r][0], runs[r][1]);
            if (bad) continue;
            boxes.push(box); runs.push([a, b]);
            p.lft = left; p.lx = lx; p.ly = y; p.rows = rows; p.lw = w;
            out.push(p);
            return;
          }
        }
      }
    });
    return out;
  }

  function pickLabels() {
    if (plateMode()) return pickPlate();
    /* At phone width there is no clear ring to put type in, so the names go
       to the index: one caption a reader can read beats eight they cannot. */
    /* the tour's own prose names what steps two to six point at, and on a phone
       those names had nowhere to stand but on the globe */
    if (tiny() && !(staged && staged.full) && unfold <= 0.45) return [];

    var cand = [];
    for (var i = 0; i < pts.length; i++) {
      var pr = priority(pts[i]);
      if (pr < 0) continue;
      cand.push({ p: pts[i], score: pr });
    }
    if (!cand.length) return [];
    cand.sort(function (a, b) { return b.score - a.score; });

    var g = gap();
    var top = padTop(), bot = H - padBot();
    var perCol = Math.max(3, Math.floor((bot - top) / g));
    var side = Math.max(60, cx - ringX());
    var maxBands = Math.max(1, Math.min(3, Math.floor(side / COL)));
    var want = focus ? focus.n
      : tiny() ? 3 : (staged && staged.name) ? staged.name.length
      : cam.zoom > 3.8 ? 18
      : W > 1180 ? 16 : narrow() ? 8 : 12;
    var cap = Math.min(cand.length, perCol * 2 * maxBands, want);

    var take = cand.slice(0, cap).map(function (c) { return c.p; });
    var font = labelFont(), full = !!(staged && staged.full);
    take.forEach(function (p) {
      p.ltxt = labelText(p, full);
      p.lw = Math.min(full && tiny() ? W - 6 : labelMax(), measure(p.ltxt, font) + 12);
    });
    return take;
  }

  /* Pool-adjacent-violators: the ladder keeps the marks' vertical order,
     never overlaps, and spreads leftover space symmetrically. */
  function pavaGap(ys, g, top, bot) {
    var n = ys.length;
    if (!n) return [];
    var z = ys.map(function (y, i) { return y - i * g; });
    var blocks = z.map(function (zi, i) { return { s: zi, w: 1, a: i, b: i }; });
    var i = 0;
    while (i < blocks.length - 1) {
      if (blocks[i].s / blocks[i].w <= blocks[i + 1].s / blocks[i + 1].w + 1e-9) { i++; continue; }
      blocks[i].s += blocks[i + 1].s;
      blocks[i].w += blocks[i + 1].w;
      blocks[i].b = blocks[i + 1].b;
      blocks.splice(i + 1, 1);
      if (i) i--;
    }
    var out = new Array(n), k;
    for (i = 0; i < blocks.length; i++) {
      var mean = blocks[i].s / blocks[i].w;
      for (k = blocks[i].a; k <= blocks[i].b; k++) out[k] = mean + k * g;
    }
    for (k = 0; k < n; k++) {
      var loK = top + k * g, hiK = bot - (n - 1 - k) * g;
      if (out[k] < loK) out[k] = loK;
      if (out[k] > hiK) out[k] = hiK;
    }
    return out;
  }

  /* Two jobs on two clocks. Selection is throttled: a name that appears and
     vanishes twice a second is worse than no name. Placement runs every frame,
     because the marks do, and a pinned ladder sweeps its leaders across each
     other as they travel. */
  function placeLadder(take) {
    if (!take || !take.length) return [];
    if (take[0].block && plateMode()) return placePlate(take);
    /* on a phone the tour's one name stands in the clear strip over the ring,
       never across the marks it is naming */
    if (tiny() && staged && staged.full && !focus) {
      var one = take[0], strip = Math.max(9, cy - ringX() - 9);
      one.rows = 1; one.lft = false; one.ly = strip;
      one.lw = Math.min(W - 6, one.lw);
      one.lx = Math.max(3, cx - one.lw / 2);
      take.slice(1).forEach(function (p) { p.lx = undefined; });
      return [one];
    }
    take.forEach(function (p) { p.rows = 1; });
    var g = gap();
    var top = padTop(), bot = H - padBot();
    var perCol = Math.max(3, Math.floor((bot - top) / g));
    var side = Math.max(60, cx - ringX());
    var maxBands = Math.max(1, Math.min(3, Math.floor(side / COL)));
    var out = [];
    /* First, name marks where they stand: a heading beside its own dot needs
       no leader, so it cannot cross one. Only what will not fit goes to the
       ladder. */
    var placedBoxes = canvasObstacles(), rest = [];
    var mapLeft = 0, mapRight = W;
    if (eqA > 0.5 && cam.zoom <= 1.02) {
      var es2 = eqScale();
      mapLeft = eqXY(0, -180, es2)[0] + 2;
      mapRight = eqXY(0, 180, es2)[0] + 6;
    }
    var inPlaceOk = focus || (staged && staged.name) || !tiny();
    for (var ip = 0; ip < take.length && inPlaceOk; ip++) {
      var q0 = take[ip];
      var w0 = q0.lw || 120, h0 = g - 2;
      var opts = q0.sx < cx
        ? [[q0.sx - 10 - w0, true], [q0.sx + 10, false]]
        : [[q0.sx + 10, false], [q0.sx - 10 - w0, true]];
      var set = false;
      for (var oi = 0; oi < opts.length && !set; oi++) {
        var bx0 = opts[oi][0], by0 = q0.sy - h0 / 2;
        if (bx0 < 3 || bx0 + w0 > W - 3 || by0 < top || by0 + h0 > bot) continue;
        /* Inside a document, a name lying across the cap is the point. Outside
           one, it is a name lying across nine hundred other marks, so the
           whole corpus keeps its names in the clear ring and the ladder takes
           anything that will not fit there. */
        if (!focus) {
          var mx0 = bx0 + w0 / 2, dxr = mx0 - cx, dyr = q0.sy - cy;
          if (Math.sqrt(dxr * dxr + dyr * dyr) < R() * 0.92) continue;
        }
        var bad0 = false;
        for (var pb = 0; pb < placedBoxes.length; pb++) {
          var o0 = placedBoxes[pb];
          if (!(bx0 + w0 < o0[0] - 6 || bx0 > o0[2] + 6 ||
                by0 + h0 < o0[1] - 3 || by0 > o0[3] + 3)) { bad0 = true; break; }
        }
        if (bad0) continue;
        placedBoxes.push([bx0, by0, bx0 + w0, by0 + h0]);
        q0.lft = opts[oi][1];
        q0.lx = opts[oi][1] ? bx0 + w0 : bx0;
        q0.ly = q0.sy;
        out.push(q0);
        set = true;
      }
      if (!set) rest.push(q0);
    }
    if (!inPlaceOk) rest = take.slice();

    [true, false].forEach(function (isLeft) {
      var col = rest.filter(function (p) { return (p.sx < cx) === isLeft; });
      if (!col.length) return;
      var nb = Math.max(1, Math.min(maxBands, Math.ceil(col.length / perCol)));
      /* Bands fill by how far out the mark already is, so a leader that
         reaches further starts further out. */
      col.sort(function (a, b) { return isLeft ? a.sx - b.sx : b.sx - a.sx; });
      var per = Math.ceil(col.length / nb);
      for (var b = 0; b < nb; b++) {
        /* inside a band, names keep their marks' vertical order */
        var slice = col.slice(b * per, (b + 1) * per)
          .sort(function (a, b2) { return a.sy - b2.sy; });
        var band = nb - 1 - b;
        var lx = isLeft ? cx - ringX() - band * COL : cx + ringX() + band * COL;
        var ys = pavaGap(slice.map(function (q) { return q.sy; }), g, top, bot);
        for (var k = 0; k < slice.length; k++) {
          var q = slice[k];
          var y = ys[k];
          if (y == null || y > bot) { q.lx = undefined; continue; }
          /* Vertical order alone does not stop a hairball: one near-vertical
             leader slices across every shallow one beside it. Capping the
             slope is what makes crossing rare rather than unlikely. */
          var run = Math.abs(lx - q.sx);
          if (Math.abs(y - q.sy) > SLOPE * run + 6) { q.lx = undefined; continue; }
          var qw = q.lw || 120, qbx = isLeft ? lx - qw : lx, qby = y - (g - 2) / 2;
          if (eqA > 0.5 && cam.zoom <= 1.02) {
            if (qbx < mapLeft - 2 || qbx + qw > mapRight + 2 || qby < top - 2 || qby + g > bot + 2) {
              q.lx = undefined; continue;
            }
          }
          var hitp = false;
          for (var pb2 = 0; pb2 < placedBoxes.length; pb2++) {
            var o2 = placedBoxes[pb2];
            if (!(qbx + qw < o2[0] - 6 || qbx > o2[2] + 6 ||
                  qby + g - 2 < o2[1] - 3 || qby > o2[3] + 3)) { hitp = true; break; }
          }
          if (hitp) { q.lx = undefined; continue; }
          placedBoxes.push([qbx, qby, qbx + qw, qby + g - 2]);
          q.lft = isLeft;
          q.lx = lx;
          q.ly = y;
          out.push(q);
        }
      }
    });
    return out;
  }

  var chosen = [];
  function syncLabels(force) {
    var now = performance.now();
    if (force || now - labelAt > 900) {
      labelAt = now;
      chosen = pickLabels();
      var want = placeLadder(chosen), have = {};
      for (var i = 0; i < labels.length; i++) have[labels[i].p.href] = labels[i];
      var keep = [];
      for (var j = 0; j < want.length; j++) {
        var p = want[j], ex = have[p.href];
        if (ex) {
          if (ex.txt !== p.ltxt) { ex.el.textContent = p.ltxt; ex.txt = p.ltxt; ex.w = 0; }
          keep.push(ex); delete have[p.href]; continue;
        }
        var el = document.createElement("a");
        el.className = "alab" + (focus ? " tight" : "") +
          ((staged && staged.full) ? " full" : "");
        el.href = p.href;
        el.textContent = p.ltxt;
        el.setAttribute("tabindex", "-1");
        el.setAttribute("aria-hidden", "true");
        el.draggable = false;
        labelBox.appendChild(el);
        (function (n) {
          requestAnimationFrame(function () { n.classList.add("on"); });
        })(el);
        keep.push({ p: p, el: el, txt: p.ltxt, w: 0, h: 0 });
      }
      for (var t in have) {
        if (!Object.prototype.hasOwnProperty.call(have, t)) continue;
        (function (l) {
          /* retired at once rather than faded: a label on its way out still
             occupies its box, and the one arriving there cannot see it */
          l.el.style.transition = "none";
          l.el.style.opacity = "0";
          l.el.classList.remove("on");
          setTimeout(function () {
            if (l.el.parentNode) l.el.parentNode.removeChild(l.el);
          }, 40);
        })(have[t]);
      }
      labels = keep;
      for (var z = 0; z < labels.length; z++) labels[z].latch = false;
    } else {
      /* same names, current positions */
      placeLadder(chosen);
    }
    var kept = [];
    labelBoxes = [];
    var obstacles = canvasObstacles();
    for (var m = 0; m < labels.length; m++) {
      var L = labels[m];
      if (L.p.lx === undefined) {
        L.hidden = true; L.el.classList.add("off"); L.el.style.opacity = 0; continue;
      }
      L.el.classList.toggle("lft", !!L.p.lft);
      /* a name in the margin may take two lines, at the width it was placed */
      if (L.rows !== (L.p.rows || 1)) {
        L.rows = L.p.rows || 1;
        L.el.classList.toggle("two", L.rows === 2);
        L.el.style.width = L.rows === 2 ? L.p.lw + "px" : "";
        L.w = 0;
      }
      /* Measured once, not once a frame: offsetWidth in the draw loop forced
         a synchronous layout sixty times a second. */
      if (!L.w) { L.w = L.el.offsetWidth || L.p.lw || 120; L.h = L.el.offsetHeight || 17; }
      var w = L.w, h = L.h;
      var lx = L.p.lft ? L.p.lx - w : L.p.lx;
      var ly = L.p.ly - h / 2;
      /* Latched, and hidden without a fade: fading leaves the overlap on
         screen for the length of the fade, and an unlatched test would blink
         as the sphere turned. A name that loses its place waits. */
      var clash = L.latch;
      var box = clash ? null : fitClearBox(lx, ly, w, h, obstacles, kept);
      if (!box) clash = true;
      else { lx = box[0]; ly = box[1]; }
      if (clash) L.latch = true;
      L.el.classList.toggle("off", clash);
      L.el.style.transform = "translate(" + Math.round(lx) + "px," + Math.round(ly) + "px)";
      L.hidden = clash;
      /* Unfolded, nothing is on a far side, so no name is faded for depth. */
      L.el.style.opacity = clash ? 0 : unfold > 0.45 || L.p.block && plateMode() ? 1 : Math.max(0, Math.min(1, (L.p.sz - 0.02) * 4.4));
      /* a name sitting on its own mark needs no line to it */
      if (!clash) {
        L.ax = L.p.lft ? box[2] + 3 : box[0] - 3;
        L.ay = ly + h / 2;
        L.lead = Math.abs(L.ax - L.p.sx) + Math.abs(L.ay - L.p.sy) > 14;
        kept.push(box); labelBoxes.push(box);
      }
    }
    /* Reported from what actually survived the overlap pass, not from what was
       created: a claim about how much is named has to count what is legible. */
    if (namedNote && focus) {
      var where = narrow() ? "below" : "beside the sphere";
      hintEl.textContent = kept.length >= focus.n
        ? "All " + focus.n + " sections named. Click any mark to open it."
        : kept.length === 0
          ? "All " + focus.n + " sections of this document are listed " + where + "."
          : kept.length + " of " + focus.n + " named here. Every one of them is listed " +
            where + ".";
    }
  }

  /* ---------------------------------------------------- region names -- */
  var rlabels = [], rlabelAt = 0;
  /* A document's name on the sphere is never cut. A long one may stop at its
     own colon, unless what is left is the name of another document: the
     withdrawn first edition of Predictive History is not Predictive History. */
  function shortName(r) {
    var at = r.title.indexOf(":");
    if (r.title.length <= 30 || at < 1) return r.title;
    var head = r.title.slice(0, at);
    for (var i = 0; i < regions.length; i++) {
      if (regions[i] !== r && regions[i].title.split(":")[0] === head) return r.title;
    }
    return head;
  }

  function syncRegions(force) {
    var now = performance.now();
    if (force || now - rlabelAt > 900) {
      rlabelAt = now;
      var cand = regions.filter(function (r) {
        if (tiny() || plateMode()) return false;
        if (focus) return r === focus;
        if (staged && staged.lit) {
          return !!(staged.regions && staged.regions.indexOf(r) > -1);
        }
        /* no caption over a territory with nothing in it */
        if (filter) return r.sz > 0.5 && r.items.some(function (p) { return p.on; });
        if (labels.some(function (L) { return L.p && L.p.r === r; })) return false;
        return r.sz > 0.5 && r.n > 2;
      }).sort(function (a, b) {
        /* the document the survey is holding is named first, always */
        if (svy.on && svy.r) {
          if (a === svy.r) return -1;
          if (b === svy.r) return 1;
        }
        /* captions are the only words on the sphere: the independent work
           outranks a bigger course reference for them */
        var ai = a.surface === "independent" ? 1 : 0;
        var bi = b.surface === "independent" ? 1 : 0;
        if (ai !== bi) return bi - ai;
        return b.sz - a.sz;
      });
      var font = "660 11px " + (labelFont().split(" ").slice(2).join(" ") || "InterVar, sans-serif");
      var want = [], boxes = labelBoxes.slice();
      var max = (staged && staged.regionAll) ? 7
        : (focus || (staged && staged.regions)) ? 3 : (W > 1180 ? 3 : 2);
      for (var i = 0; i < cand.length && want.length < max; i++) {
        var r = cand[i];
        if (r.sz < 0.1) continue;
        /* a long name in tracked capitals runs clear across the sphere */
        var ttl = shortName(r);
        r.cap = ttl;
        var w = measure(ttl.toUpperCase(), font) + ttl.length * 1.5 + 10;
        var capY = r.sy;
        var box = [r.sx - w / 2, capY - 11, r.sx + w / 2, capY + 11];
        if (box[1] < 6) capY += 6 - box[1];
        if (box[3] > H - 6) capY -= box[3] - (H - 6);
        box = [r.sx - w / 2, capY - 11, r.sx + w / 2, capY + 11];
        if (box[0] < 6) { var dx = 6 - box[0]; box[0] += dx; box[2] += dx; r.capX = r.sx + dx; }
        else if (box[2] > W - 6) { var dx2 = box[2] - (W - 6); box[0] -= dx2; box[2] -= dx2; r.capX = r.sx - dx2; }
        else r.capX = r.sx;
        r.capY = capY;
        if (box[0] < 6 || box[2] > W - 6 || box[1] < 6 || box[3] > H - 6) continue;
        boxes.push(box);
        want.push(r);
      }
      var have = {};
      for (var j = 0; j < rlabels.length; j++) have[rlabels[j].r.slug] = rlabels[j];
      var keep = [];
      for (var m = 0; m < want.length; m++) {
        var rr = want[m], ex = have[rr.slug];
        if (ex) { keep.push(ex); delete have[rr.slug]; continue; }
        var el = document.createElement("a");
        el.className = "arlab";
        el.href = rr.url;
        el.textContent = rr.cap || rr.title;
        el.setAttribute("tabindex", "-1");
        el.setAttribute("aria-hidden", "true");
        el.draggable = false;
        labelBox.appendChild(el);
        (function (n) {
          requestAnimationFrame(function () { n.classList.add("on"); });
        })(el);
        keep.push({ r: rr, el: el, w: 0 });
      }
      for (var t in have) {
        if (!Object.prototype.hasOwnProperty.call(have, t)) continue;
        (function (l) {
          l.el.style.transition = "none";
          l.el.style.opacity = "0";
          l.el.classList.remove("on");
          setTimeout(function () {
            if (l.el.parentNode) l.el.parentNode.removeChild(l.el);
          }, 40);
        })(have[t]);
      }
      rlabels = keep;
    }
    /* A caption chosen when it was clear drifts into type as the sphere
       turns, so the test is part of the frame and the caption stands down. */
    var rboxes = labelBoxes.slice();
    /* The readout card is placed off every caption that stands (capBoxes),
       and a caption the card still covers stands down; the card's place is
       read from captions alone, so the two never chase each other. */
    var onCard = cardBox && !card.hidden && card.parentNode === stage ? cardBox : null;
    capBoxes = [];
    for (var n2 = 0; n2 < rlabels.length; n2++) {
      var L = rlabels[n2];
      if (!L.w) L.w = L.el.offsetWidth || 120;
      if (!L.h) L.h = L.el.offsetHeight || 18;
      var capX = L.r.capX != null ? L.r.capX : L.r.sx;
      var capY = L.r.capY != null ? L.r.capY : L.r.sy;
      var bx = Math.round(capX - L.w / 2), byy = Math.round(capY - L.h / 2);
      if (byy < 4) byy = 4;
      if (byy + L.h > H - 4) byy = Math.max(4, H - 4 - L.h);
      if (bx < 4) bx = 4;
      if (bx + L.w > W - 4) bx = Math.max(4, W - 4 - L.w);
      var rb = [bx, byy, bx + L.w, byy + L.h];
      var bad = rb[0] < 2 || rb[2] > W - 2 || rb[1] < 2 || rb[3] > H - 2;
      if (!bad && boxHits(rb, canvasObstacles(), 4, 3)) bad = true;
      for (var kk = 0; !bad && kk < rboxes.length; kk++) {
        var ob = rboxes[kk];
        if (!(rb[2] < ob[0] - 12 || rb[0] > ob[2] + 12 ||
              rb[3] < ob[1] - 10 || rb[1] > ob[3] + 10)) bad = true;
      }
      if (!bad) { rboxes.push(rb); capBoxes.push(rb); }
      var under = !bad && onCard && !(rb[2] < onCard[0] - 4 || rb[0] > onCard[2] + 4 ||
                                      rb[3] < onCard[1] - 3 || rb[1] > onCard[3] + 3);
      L.el.style.transform = "translate(" + bx + "px," + byy + "px)";
      /* under the card it goes at once, not over the caption's fade */
      L.el.style.transition = under ? "none" : "";
      L.el.style.opacity = (bad || under) ? 0
        : unfold > 0.45 ? 1 : Math.max(0, Math.min(1, (L.r.sz - 0.3) * 2.8));
      L.el.classList.toggle("cur", !!(hover && hover.r === L.r));
    }
  }
  var capBoxes = [];

  /* --------------------------------------------------------- hover ---- */
  function hit(mx, my) {
    var best = null, bd = (tiny() ? 26 : 16); bd *= bd;
    for (var i = 0; i < pts.length; i++) {
      var p = pts[i];
      if ((!isFlat() && p.sz <= 0) || !p.on) continue;
      if (focus && !hasOwner(p, focus)) continue;
      var dx = p.sx - mx, dy = p.sy - my, d = dx * dx + dy * dy;
      if (d < bd) { bd = d; best = p; }
    }
    return best;
  }
  /* The readout stands beside what the light touches. On a narrow screen
     there is no clear air beside anything, so it moves under the sphere,
     into the band the hint already owns, and the sphere stays whole. */
  function placeCard() {
    if (card.hidden) return;
    if (narrow() && aunderEl) {
      if (card.parentNode !== aunderEl) {
        aunderEl.insertBefore(card, aunderEl.firstChild);
        card.style.position = "static";
        card.style.maxWidth = "none";
        card.style.margin = ".1rem 0 .45rem";
      }
      card.style.transform = "none";
      return;
    }
    if (card.parentNode !== stage) {
      stage.appendChild(card);
      card.style.position = card.style.maxWidth = card.style.margin = "";
    }
    var ax, ay;
    if (hover) { ax = hover.sx; ay = hover.sy; }
    else if (T.mode === "screen") { ax = T.sx; ay = T.sy; }
    else if (T.v) { var s = screenOf(T.v); ax = s[0]; ay = s[1]; }
    else return;
    var w = card.offsetWidth || 260, h = card.offsetHeight || 60;
    /* Beside the lit area rather than on it, and off the documents its
       strings reach: four places around the lit territory (or the pool,
       between documents), each scored by how much of those it would cover,
       the least covered taken; right of it first when nothing is in the
       way, as before. */
    var g0 = T.on ? T.reg : null, r = R();
    var rx = g0 && g0.disc > 0 ? r * Math.sin(g0.disc) * Math.max(0.35, g0.sz) : 0;
    if (T.on && !g0) rx = r * Math.sin(DISC_MED || 0);
    var cx0 = g0 ? g0.sx : ax, cy0 = g0 ? g0.sy : ay, gap = Math.max(18, rx + 12);
    var avoid = [];
    if (g0 && g0.lk) for (var i = 0; i < g0.lk.length; i++) {
      var o = g0.lk[i].g;
      if (o.sz <= 0.1) continue;
      var orad = r * Math.sin(o.disc || 0.05) + 40;
      avoid.push([o.sx - orad, o.sy - 12, o.sx + orad, o.sy + 12]);
    }
    avoid.push([cx0 - rx, cy0 - rx, cx0 + rx, cy0 + rx]);
    /* a region caption weighs far more than the area it shares: the card
       goes where no caption stands if any of the four places allows it */
    var nAvoid = avoid.length;
    for (var cb = 0; cb < capBoxes.length; cb++) {
      var B = capBoxes[cb];
      avoid.push([B[0] - 4, B[1] - 3, B[2] + 4, B[3] + 3]);
    }
    /* at desktop widths the hint, caption and stage key sit on paper over
       the stage's foot, so the card weighs each as it weighs a caption */
    if (aunderEl) {
      var sr = stage.getBoundingClientRect();
      for (var fi = 0; fi < aunderEl.children.length; fi++) {
        var fe = aunderEl.children[fi];
        if (fe === card || fe.hidden || !fe.offsetHeight) continue;
        var fr = fe.getBoundingClientRect();
        avoid.push([fr.left - sr.left - 4, fr.top - sr.top - 4, fr.right - sr.left + 4, fr.bottom - sr.top + 4]);
      }
    }
    /* and, when all four are taken, the stage's two upper corners */
    var cands = [[cx0 + gap, ay - h / 2], [cx0 - gap - w, ay - h / 2],
                 [ax - w / 2, cy0 + gap], [ax - w / 2, cy0 - gap - h],
                 [W - w - 6, 6], [6, 6]];
    var best = null, bs = Infinity;
    for (var c = 0; c < cands.length; c++) {
      var x = cands[c][0], y = cands[c][1], sc = 0;
      var cxl = Math.max(6, Math.min(W - w - 6, x)), cyl = Math.max(6, Math.min(H - h - 6, y));
      sc += (Math.abs(cxl - x) + Math.abs(cyl - y)) * h;
      for (var k = 0; k < avoid.length; k++) {
        var A = avoid[k];
        var ox = Math.min(cxl + w, A[2]) - Math.max(cxl, A[0]);
        var oy = Math.min(cyl + h, A[3]) - Math.max(cyl, A[1]);
        if (ox > 0 && oy > 0) sc += ox * oy * (k >= nAvoid ? 60 : 1);
      }
      sc += c < 4 ? c * 40 : 4000 + c * 40;
      if (sc < bs) { bs = sc; best = [cxl, cyl]; }
    }
    var x1 = best[0], y1 = best[1];
    card.style.transform = "translate(" + Math.round(x1) + "px," + Math.round(y1) + "px)";
    cardBox = [x1, y1, x1 + w, y1 + h];
  }
  var cardBox = null;
  function setHover(p) {
    if (hover === p) return;
    hover = p;
    stage.classList.toggle("hot", !!p);
    readout();
    invalidate();
  }

  /* ------------------------------------------------- light: control -- */
  /* A point on the glass, back onto the sphere: project() run backwards,
     with the rotation terms of the frame just drawn. Off the disc there is
     no surface for the light to land on. */
  function unproject(mx, my) {
    if (eqA > 0.5) {
      var es = eqScale();
      if (!(es > 0)) return null;
      return equalEarthInv((mx - eqCx) / es, (eqCy - my) / es);
    }
    var r = _r1 || R();
    if (!(r > 0)) return null;
    var X = (mx - cx) / r, Y = (cy - my) / r, q = X * X + Y * Y;
    if (q > 1) return null;
    var x1, y2, z2;
    if (unfold < 0.02) {
      z2 = Math.sqrt(1 - q);
      x1 = X; y2 = Y;
    } else if (unfold > 0.98) {
      /* inverse LAEA: rho = sqrt((1-z)/2), so z = 1 - 2 rho^2 */
      z2 = 1 - 2 * q;
      var rhoCam = Math.sqrt(Math.max(0, 1 - z2 * z2));
      var rhoS = Math.sqrt(q);
      if (rhoS < 1e-12) { x1 = 0; y2 = 0; }
      else { x1 = rhoCam * X / rhoS; y2 = rhoCam * Y / rhoS; }
    } else {
      /* invert the homotopy by bisection on z */
      var rhoS2 = Math.sqrt(q), lo = -1, hi = 1, mid = 0, k;
      for (k = 0; k < 18; k++) {
        mid = (lo + hi) / 2;
        var rhoC = Math.sqrt(Math.max(0, 1 - mid * mid));
        var pred = laeaRadius(mid, rhoC, unfold);
        if (pred > rhoS2) lo = mid; else hi = mid;
      }
      z2 = (lo + hi) / 2;
      var rhoC2 = Math.sqrt(Math.max(0, 1 - z2 * z2));
      if (rhoS2 < 1e-12) { x1 = 0; y2 = 0; }
      else { x1 = rhoC2 * X / rhoS2; y2 = rhoC2 * Y / rhoS2; }
    }
    var y = _cp1 * y2 + _sp1 * z2, z1 = -_sp1 * y2 + _cp1 * z2;
    return [x1 * _cy1 - z1 * _sy1, y, x1 * _sy1 + z1 * _cy1];
  }
  function unit(p) {
    return p.tool ? [p.x / 1.13, p.y / 1.13, p.z / 1.13] : [p.x, p.y, p.z];
  }
  /* The document whose disc holds a point, if any; and in the third of the
     sphere no disc holds, the one whose edge is nearest. */
  function regionAt(v) {
    var best = null, bq = 1, near = null, bn = 9;
    for (var i = 0; i < regions.length; i++) {
      var g = regions[i];
      if (!(g.disc > 0)) continue;
      var d = Math.acos(Math.max(-1, Math.min(1, v[0] * g.x + v[1] * g.y + v[2] * g.z)));
      if (d / g.disc <= bq) { bq = d / g.disc; best = g; }
      if (d - g.disc < bn) { bn = d - g.disc; near = g; }
    }
    return { g: best, near: best ? null : near };
  }
  function lightScreen(mx, my) {
    T.on = true; T.mode = "screen"; T.sx = mx; T.sy = my; T.from = null;
    T.v = unproject(mx, my);
    lightResolve();
    invalidate();
  }
  /* set down on the sphere: it turns with the sphere from here */
  function lightWorld(v, mode, ease) {
    var was = T.on && T.v && T.mode !== "screen" ? T.v.slice() : null;
    T.on = true; T.mode = mode || "world";
    T.to = v.slice();
    if (ease && was && !reduced) { T.from = was; T.t0 = performance.now(); }
    else { T.from = null; T.v = v.slice(); }
    lightResolve();
    invalidate();
  }
  function lightMark(p, mode, ease) {
    T.mode = mode || "world";
    setHover(p);
    lightWorld(unit(p), mode, ease);
  }
  function lightOut() {
    if (!T.on) return;
    T.on = false; T.mode = ""; T.v = T.from = T.to = null;
    lightResolve();
    invalidate();
  }
  /* the keyboard's glide between two marks, along the great circle; under
     reduced motion it is never started and the light snaps */
  function lightStep(now) {
    if (!T.from) return false;
    var k = Math.min(1, (now - T.t0) / 180), e = 1 - (1 - k) * (1 - k);
    var A = T.from, B = T.to;
    var dot = Math.max(-1, Math.min(1, A[0] * B[0] + A[1] * B[1] + A[2] * B[2]));
    var om = Math.acos(dot), so = Math.sin(om);
    if (k >= 1 || so < 1e-6) { T.v = B.slice(); T.from = null; return k < 1; }
    var k1 = Math.sin((1 - e) * om) / so, k2 = Math.sin(e * om) / so;
    T.v = [A[0] * k1 + B[0] * k2, A[1] * k1 + B[1] * k2, A[2] * k1 + B[2] * k2];
    return true;
  }
  /* which document the light is on, and the documents at the far ends of
     its recorded links; the readout is rewritten only when that changes */
  function lightResolve() {
    var g = null, near = null;
    if (T.on) {
      if (T.mode === "screen" && !T.from) T.v = unproject(T.sx, T.sy);
      if (hover) g = hover.r;
      else if (T.v) {
        var ra = regionAt(T.to && T.mode !== "screen" ? T.to : T.v);
        g = ra.g; near = ra.near;
      }
    }
    if (g === T.reg && near === T.near) return;
    T.reg = g; T.near = near; T.lk = {};
    if (g && g.lk) for (var i = 0; i < g.lk.length; i++) T.lk[g.lk[i].g.slug] = g.lk[i];
    readout();
  }

  /* ------------------------------------------- light: the far ends ---
     When the lit document has few strings, each one ends in its name: the
     chord runs on past the far document's disc into its title, set as the
     sphere already sets a territory's caption and linking to it. A hub's
     ten names would bury the sphere, and the readout already lists them,
     so past three links the chords carry the strings alone; on a phone
     there is no clear air for a caption at all, as the region captions
     already concede. */
  var FAR_MAX = 3, far = [];
  function syncFar() {
    var want = [], g0 = T.on ? T.reg : null;
    if (g0 && g0.lk && g0.lk.length <= FAR_MAX && !tiny() && !focus &&
        !(staged && staged.lit)) {
      for (var i = 0; i < g0.lk.length; i++) {
        var g = g0.lk[i].g;
        if (g.sz > 0.2) want.push(g);
      }
    }
    var keep = [];
    for (var j = 0; j < far.length; j++) {
      if (want.indexOf(far[j].g) < 0) {
        if (far[j].el.parentNode) far[j].el.parentNode.removeChild(far[j].el);
      } else keep.push(far[j]);
    }
    far = keep;
    var taken = labelBoxes.slice();
    if (cardBox && !card.hidden && card.parentNode === stage) taken.push(cardBox);
    for (var k = 0; k < want.length; k++) {
      var gg = want[k], F = null;
      for (var m = 0; m < far.length; m++) if (far[m].g === gg) F = far[m];
      if (!F) {
        var el = document.createElement("a");
        el.className = "arlab on";
        el.href = gg.url;
        el.textContent = shortName(gg);
        el.setAttribute("tabindex", "-1");
        el.setAttribute("aria-hidden", "true");
        el.draggable = false;
        labelBox.appendChild(el);
        F = { g: gg, el: el, w: 0 };
        far.push(F);
      }
      if (!F.w) F.w = F.el.offsetWidth || 120;
      var dx = gg.sx - g0.sx, dy = gg.sy - g0.sy, dl = Math.sqrt(dx * dx + dy * dy) || 1;
      dx /= dl; dy /= dl;
      var rp = R() * Math.sin(gg.disc || 0) * Math.max(0.3, gg.sz) + 6;
      var x0 = gg.sx + dx * rp, y0 = gg.sy + dy * rp;
      var bx = dx >= 0 ? x0 : x0 - F.w, by = y0 - 8;
      var box = [bx, by, bx + F.w, by + 16];
      var bad = box[0] < 4 || box[2] > W - 4 || box[1] < 2 || box[3] > H - 2;
      for (var n = 0; !bad && n < taken.length; n++) {
        var o = taken[n];
        if (!(box[2] < o[0] - 6 || box[0] > o[2] + 6 || box[3] < o[1] - 3 || box[1] > o[3] + 3)) bad = true;
      }
      F.el.style.transform = "translate(" + Math.round(bx) + "px," + Math.round(by) + "px)";
      F.el.style.opacity = bad ? 0 : 0.95;
      if (!bad) taken.push(box);
    }
  }

  /* ------------------------------------------------- light: readout -- */
  /* The card keeps its two lines and gains a kicker above and the links
     below. Every word is the page's own: the index prints each document's
     sections in order and its documents origin by origin, and the links
     are the ones harvested from the documents' prose at build time. */
  var cardK = document.createElement("p");
  cardK.className = "ac-d";
  cardK.style.margin = "0 0 .25rem";
  card.insertBefore(cardK, cardT);
  var cardX = document.createElement("div");
  card.appendChild(cardX);
  var sayEl = document.createElement("p");
  sayEl.className = "sr";
  sayEl.setAttribute("role", "status");
  (aunderEl || stage.parentNode).appendChild(sayEl);

  function names(list) {
    var shown = list.slice(0, 3).map(function (e) { return e.g.title; }).join(", ");
    return list.length > 3
      ? shown + " and " + (list.length - 3) + " more" : shown;
  }
  function linkRow(word, arrow, list) {
    var row = document.createElement("p");
    row.className = "ac-d";
    row.appendChild(document.createTextNode(word + " " + list.length + " " + arrow + " "));
    var nm = document.createElement("span");
    nm.textContent = names(list);
    nm.style.color = "var(--link)";
    nm.style.textTransform = "none";
    nm.style.letterSpacing = "0";
    nm.style.fontWeight = "560";
    row.appendChild(nm);
    cardX.appendChild(row);
  }
  var _said = "";
  function readout() {
    var p = hover, g = p ? p.r : (T.on ? T.reg : null);
    cardX.textContent = "";
    if (!p && !g && !(T.on && T.near)) {
      card.hidden = true;
      return;
    }
    var spoken = [];
    if (!g) {
      /* the third of the sphere no disc holds, said as what it is */
      cardK.textContent = "Between documents";
      cardT.textContent = "No document\u2019s disc holds this place";
      cardD.textContent = "Nearest: " + T.near.title;
      spoken.push("Between documents. Nearest: " + T.near.title + ".");
    } else {
      var org = (ORIGIN_WORD[g.surface] || g.surface) + "  \u00b7  document " +
        g.oi + " of " + ORIGIN_N[g.surface];
      cardK.textContent = p ? org + "  \u00b7  section " + p.k + " of " + g.n
        : org + "  \u00b7  " + g.n + (g.n === 1 ? " section" : " sections");
      cardT.textContent = p ? p.t : g.title;
      cardD.textContent = p
        ? g.title + "  \u00b7  " + g.kind + (p.owners && p.owners.length > 1
            ? "  \u00b7  " + p.w.toLocaleString("en-CA") + " words pooled across " + p.owners.length + " documents"
            : (p.w ? "  \u00b7  " + p.w.toLocaleString("en-CA") + " words" : ""))
        : g.meta;
      if (p && p.owners && p.owners.length > 1) {
        var ownHint = document.createElement("p");
        ownHint.className = "ac-d";
        ownHint.textContent = "Click to inspect all " + p.owners.length + " owners in the ledger";
        cardX.appendChild(ownHint);
      }
      spoken.push((p ? p.t + ". Section " + p.k + " of " + g.n + " of " : "") + g.title + ".");
      var out = [], into = [];
      for (var i = 0; i < (g.lk || []).length; i++) {
        if (g.lk[i].out) out.push(g.lk[i]);
        if (g.lk[i].into) into.push(g.lk[i]);
      }
      if (out.length) { linkRow("Cites", "\u2192", out); spoken.push("Cites " + out.length + ": " + names(out) + "."); }
      if (into.length) { linkRow("Cited by", "\u2190", into); spoken.push("Cited by " + into.length + ": " + names(into) + "."); }
      if (!out.length && !into.length) {
        var none = document.createElement("p");
        none.className = "ac-d";
        none.textContent = "No links recorded to or from this document";
        cardX.appendChild(none);
        spoken.push("No links recorded.");
      }
      if (p && p.seen) {
        var sn = document.createElement("p");
        sn.className = "ac-d";
        sn.textContent = "Opened in this browser";
        cardX.appendChild(sn);
      }
    }
    card.hidden = false;
    placeCard();
    /* spoken only for the keyboard's light: a pointer sweeping the sphere
       would make the status line a stutter */
    var line = spoken.join(" ");
    if (T.mode === "key" && line !== _said) { _said = line; sayEl.textContent = line; }
  }

  /* ------------------------------------------------------- pointer ---- */
  /* The staged view is live. Refusing the pointer made the first wall label a
     liar: it says the passage opens on a click. Turning it by hand steps out
     of the authored framing and offers it back. */
  function local(e) {
    var r = cv.getBoundingClientRect();
    return [e.clientX - r.left, e.clientY - r.top];
  }
  function ptrCount() { return Object.keys(pointers).length; }
  function pinchDist() {
    var ids = Object.keys(pointers);
    if (ids.length < 2) return 0;
    var a = pointers[ids[0]], b = pointers[ids[1]];
    var dx = a[0] - b[0], dy = a[1] - b[1];
    return Math.sqrt(dx * dx + dy * dy);
  }
  function stageControl(e) {
    var t = e.target;
    if (!t || !t.closest) return false;
    if (t.closest(".alab, .arlab, canvas")) return false;
    return !!t.closest("button, input, select, textarea, a");
  }
  /* Labels sit above the canvas, so a drag that starts on a name never
     reached the old canvas handlers. The stage hears every pointer on the
     sphere, including a name, a pinch, and a cancelled gesture. */
  stage.addEventListener("pointerdown", function (e) {
    if (stageControl(e)) return;
    var l = local(e);
    pointers[e.pointerId] = l;
    dragging = true; moved = 0; tween = null;
    downLabel = e.target && e.target.closest ? e.target.closest(".alab, .arlab") : null;
    driftUntil = 0;
    lastX = l[0]; lastY = l[1];
    if (ptrCount() === 2) { pinch0 = pinchDist(); zoom0 = cam.zoom; }
    /* Capture after the gesture is a drag, so a tap on a name still reaches
       the link. A pinch captures at once. */
    pendingCapture = e.pointerId;
    if (ptrCount() === 2) {
      try { stage.setPointerCapture(e.pointerId); } catch (x) {}
      pendingCapture = null;
      Object.keys(pointers).forEach(function (id) {
        try { stage.setPointerCapture(Number(id)); } catch (x) {}
      });
    }
    stage.classList.add("drag");
    kick();
  });
  stage.addEventListener("pointermove", function (e) {
    var l = local(e);
    if (pointers[e.pointerId]) pointers[e.pointerId] = l;
    if (dragging && pendingCapture != null && (moved > 6 || ptrCount() >= 2)) {
      try { stage.setPointerCapture(pendingCapture); } catch (x) {}
      pendingCapture = null;
    }
    if (dragging && ptrCount() >= 2) {
      if (e.cancelable) e.preventDefault();
      var d = pinchDist();
      if (pinch0 > 8) cam.zoom = clampZoom(zoom0 * d / pinch0);
      moved += 10;
      invalidate();
      return;
    }
    if (dragging) {
      var dx = l[0] - lastX, dy = l[1] - lastY;
      moved += Math.abs(dx) + Math.abs(dy);
      var rEff = Math.max(80, R());
      var lat = Math.sqrt(Math.cos(cam.pitch) * Math.cos(cam.pitch) + 0.12);
      cam.yaw += dx / rEff * lat;
      cam.pitch = clampPitch(cam.pitch + dy / rEff);
      vYaw = dx / rEff * lat * 12; vPitch = dy / rEff * 10;
      lastX = l[0]; lastY = l[1];
      if (moved > 8 && mode === "tour" && !turned) markTurned();
      /* a light the pointer carries is lowered while the sphere is turned;
         one set down on the sphere turns with it and stays lit */
      if (T.mode === "screen" || !T.on) { setHover(null); lightOut(); }
      invalidate();
    } else if (e.pointerType !== "touch") {
      setHover(hit(l[0], l[1]));
      lightScreen(l[0], l[1]);
    }
  }, { passive: false });
  function endDrag(e) {
    if (e && e.pointerId != null) delete pointers[e.pointerId];
    if (ptrCount() >= 1) {
      pinch0 = 0;
      var left = null, pid;
      for (pid in pointers) {
        if (!Object.prototype.hasOwnProperty.call(pointers, pid)) continue;
        left = pointers[pid];
        break;
      }
      if (left) { lastX = left[0]; lastY = left[1]; }
      vYaw = 0; vPitch = 0;
      return;
    }
    if (!dragging) return;
    dragging = false;
    pinch0 = 0;
    pendingCapture = null;
    stage.classList.remove("drag");
    try { if (e) stage.releasePointerCapture(e.pointerId); } catch (x) {}
    kick();
  }
  /* -------------------------------------------- owner ledger (Meridian) -- */
  var ownPanel = document.getElementById("aown-panel");
  var selMark = null, selOwner = null;
  function writeSelState(push) {
    try {
      if (selMark) {
        sessionStorage.setItem("atlas.sel", selMark.href);
        if (selOwner && selMark.owners.length > 1) sessionStorage.setItem("atlas.own", selOwner.s);
        else sessionStorage.removeItem("atlas.own");
      } else {
        sessionStorage.removeItem("atlas.sel");
        sessionStorage.removeItem("atlas.own");
      }
    } catch (e) {}
    URLS.write({
      sel: selMark ? selMark.href : null,
      own: selMark && selOwner && selMark.owners.length > 1 ? selOwner.s : null
    }, push);
  }
  function renderOwnerPanel() {
    if (!ownPanel) return;
    if (!selMark) {
      ownPanel.hidden = true;
      ownPanel.innerHTML = "";
      return;
    }
    var p = selMark, act = selOwner || p.owners[0];
    var isShared = p.owners.length > 1;
    var pctAll = (p.w / TOTAL_WORDS * 100).toFixed(2);
    ownPanel.innerHTML = "";
    var head = document.createElement("div");
    head.className = "aown-head";
    var ey = document.createElement("p");
    ey.className = "aown-ey";
    ey.textContent = isShared
      ? "Pooled heading \u00b7 " + p.owners.length + " owners"
      : "Selected section \u00b7 1 owner";
    var closeBtn = document.createElement("button");
    closeBtn.type = "button";
    closeBtn.className = "aown-close";
    closeBtn.setAttribute("aria-label", "Close owner ledger");
    closeBtn.textContent = "\u00d7";
    closeBtn.addEventListener("click", function () { selectMark(null, null, { push: false }); });
    head.appendChild(ey);
    head.appendChild(closeBtn);
    ownPanel.appendChild(head);

    var title = document.createElement("p");
    title.className = "aown-title";
    title.textContent = p.t;
    ownPanel.appendChild(title);

    var meta = document.createElement("p");
    meta.className = "aown-meta";
    meta.textContent = (isShared ? "Pooled weight: " : "Apportioned weight: ") +
      p.w.toLocaleString("en-CA") + " words (" + pctAll + "% of " +
      TOTAL_WORDS.toLocaleString("en-CA") + ")";
    ownPanel.appendChild(meta);

    var openLink = document.createElement("a");
    openLink.className = "aown-open";
    openLink.id = "aown-open";
    openLink.href = act.href;
    openLink.textContent = "Open in " + act.title + " \u2192";
    openLink.addEventListener("click", function () { recordPassageReturn(p, act.s); });
    var actions = document.createElement("div");
    actions.className = "aown-actions";
    actions.appendChild(openLink);
    ownPanel.appendChild(actions);

    if (isShared) {
      var cmpBtn = document.createElement("button");
      cmpBtn.type = "button";
      cmpBtn.className = "chip";
      cmpBtn.textContent = "Compare two owners";
      cmpBtn.addEventListener("click", function () { openCompare(p, act.s); });
      actions.appendChild(cmpBtn);

      var tie = document.createElement("p");
      tie.className = "aown-sum";
      tie.textContent = sumLine(p);
      ownPanel.appendChild(tie);

      var note = document.createElement("p");
      note.className = "aown-note";
      note.textContent = "Listed owner first (build order). Choosing an owner updates the link and highlights its fan arc without moving coordinates, camera, or view. The angle is each owner's centre from the pooled mark, along the sphere.";
      ownPanel.appendChild(note);

      var ol = document.createElement("ol");
      ol.className = "aown-ledger";
      p.owners.forEach(function (ow, idx) {
        var li = document.createElement("li");
        li.className = "aown-row" + (ow.s === act.s ? " is-active" : "");
        li.setAttribute("data-owner", ow.s);
        coupleOwner(li, ow.s);

        var share = p.w > 0 ? (ow.w / p.w * 100) : 0;

        var pick = document.createElement("button");
        pick.type = "button";
        pick.className = "aown-pick";
        if (ow.s === act.s) pick.setAttribute("aria-current", "true");
        pick.addEventListener("click", function () { chooseOwner(ow.s); });

        var nm = document.createElement("span");
        nm.className = "aown-nm";
        nm.textContent = ow.title + (idx === 0 ? " (listed)" : "");
        var wt = document.createElement("span");
        wt.className = "aown-wt";
        wt.textContent = ow.w.toLocaleString("en-CA") + " words" + (p.w > 0 ? " \u00b7 " + share.toFixed(1) + "%" : "");
        var sep = ownerSep(p, ow);
        if (sep != null) {
          var dg = document.createElement("span");
          dg.className = "aown-deg";
          dg.textContent = " \u00b7 " + sep.toFixed(1) + "\u00b0 from the mark";
          wt.appendChild(dg);
        }
        var barWrap = document.createElement("span");
        barWrap.className = "aown-bar";
        var barFill = document.createElement("i");
        barFill.style.width = (p.w > 0 ? Math.max(2, Math.min(100, share)) : 0) + "%";
        barWrap.appendChild(barFill);

        pick.appendChild(nm);
        pick.appendChild(wt);
        pick.appendChild(barWrap);

        var go = document.createElement("a");
        go.className = "aown-go";
        go.href = ow.href;
        go.textContent = "Read";
        go.setAttribute("aria-label", "Read " + p.t + " in " + ow.title);

        li.appendChild(pick);
        li.appendChild(go);
        ol.appendChild(li);
      });
      ownPanel.appendChild(ol);
    }
    ownPanel.hidden = false;
  }
  /* The tie-out: the owners' words joined by plus signs, largest first, and
     the pooled total they foot to. A heading with no measured words says so
     instead of printing a total it does not have. */
  function sumLine(p) {
    var ws = p.owners.map(function (o) { return o.w || 0; });
    var sum = ws.reduce(function (a, b) { return a + b; }, 0);
    if (!sum && !p.w) return "No measured words under this heading. Nothing to apportion.";
    ws.sort(function (a, b) { return b - a; });
    var line = ws.map(function (w) { return w.toLocaleString("en-CA"); }).join(" + ") +
      " = " + sum.toLocaleString("en-CA") + " words";
    if (sum !== p.w) line += "; the pooled mark records " + p.w.toLocaleString("en-CA") + ", a difference of " +
      Math.abs(p.w - sum).toLocaleString("en-CA");
    return line;
  }
  /* an owner's document centre from the pooled mark, in degrees along the sphere */
  function ownerSep(p, ow) {
    var g = ow.r || bySlug[ow.s];
    if (!g) return null;
    var a = nrm([p.x, p.y, p.z]), b = nrm([g.x, g.y, g.z]);
    return Math.acos(Math.max(-1, Math.min(1, a[0] * b[0] + a[1] * b[1] + a[2] * b[2]))) * 180 / Math.PI;
  }
  function coupleOwner(el, slug) {
    function on() { if (hoverOwner !== slug) { hoverOwner = slug; invalidate(); } }
    function off() { if (hoverOwner === slug) { hoverOwner = null; invalidate(); } }
    el.addEventListener("mouseenter", on);
    el.addEventListener("mouseleave", off);
    el.addEventListener("focusin", on);
    el.addEventListener("focusout", off);
  }
  /* A panel that opens away from the control that opened it is brought on
     screen and given focus, so the change is seen without scrolling for it.
     The sticky stage stays in view on a desktop while the side column moves. */
  /* a panel opened from the stage is brought fully on screen, its head below
     the site bar (scroll-margin), and takes focus so the change is announced */
  function reveal(el) {
    if (!el || el.hidden) return;
    var r = el.getBoundingClientRect(), top = parseFloat(getComputedStyle(el).scrollMarginTop) || 0;
    if (r.top < top || r.bottom > window.innerHeight) {
      var tall = r.height > window.innerHeight - top;
      try { el.scrollIntoView({ behavior: reduced ? "auto" : "smooth", block: tall ? "start" : "nearest" }); } catch (e) {}
    }
    try { el.focus({ preventScroll: true }); } catch (e2) { el.focus(); }
  }
  function chooseOwner(slug) {
    if (!selMark) return;
    var found = null;
    for (var i = 0; i < selMark.owners.length; i++) {
      if (selMark.owners[i].s === slug) { found = selMark.owners[i]; break; }
    }
    if (!found) return;
    selOwner = found;
    renderOwnerPanel();
    writeSelState(false);
    invalidate();
  }
  function selectMark(p, ownerSlug, opts) {
    opts = opts || {};
    if (!p) {
      selMark = null;
      selOwner = null;
      renderOwnerPanel();
      if (!opts.silent) writeSelState(false);
      invalidate();
      return;
    }
    if (mode === "tour" && !opts.keepTour) toFree(true);
    driftUntil = 0;
    selMark = p;
    selOwner = p.owners[0];
    if (ownerSlug) {
      for (var i = 0; i < p.owners.length; i++) {
        if (p.owners[i].s === ownerSlug) { selOwner = p.owners[i]; break; }
      }
    }
    renderOwnerPanel();
    if (!opts.silent) writeSelState(!!opts.push);
    if (opts.reveal === "focus") reveal(ownPanel);
    else if (opts.reveal === "scroll" && ownPanel && !ownPanel.hidden) {
      try { ownPanel.scrollIntoView({ behavior: reduced ? "auto" : "smooth", block: "nearest" }); } catch (e) {}
    }
    invalidate();
  }
  window.addEventListener("popstate", function () {
    try {
      var uqP = new URLSearchParams(location.search);
      var su = uqP.get("mark") || uqP.get("sel");
      var info = su && ownerByUrl[su];
      var so = uqP.get("owner") || uqP.get("own") || (info && info.owner ? info.owner.s : null);
      if (su && byUrl[su]) selectMark(byUrl[su], so, { silent: true });
      else selectMark(null, null, { silent: true });
    } catch (e) {}
  });

  stage.addEventListener("pointerup", function (e) {
    var wasDrag = moved > 6;
    var fromLabel = downLabel;
    if (ptrCount() <= 1) downLabel = null;
    endDrag(e);
    if (wasDrag) return;
    if (fromLabel) return;
    var l = local(e), p = hit(l[0], l[1]);
    if (e.pointerType === "touch") { tapLight(l, p); return; }
    if (p) {
      if (p.owners && p.owners.length > 1) {
        selectMark(p, (selMark === p && selOwner) ? selOwner.s : null, { push: true, reveal: "focus" });
        return;
      }
      openPassage(p, p.r ? p.r.slug : null);
      return;
    }
    if (mode === "tour") return;
    /* an empty patch inside a document's territory selects that document */
    if (!focus) {
      var g = nearestRegion(l[0], l[1]);
      if (g) setFocus(g);
    }
  });
  stage.addEventListener("pointercancel", function (e) {
    moved = Math.max(moved, 7);
    endDrag(e);
  });
  labelBox.addEventListener("click", function (e) {
    if (moved > 6) {
      e.preventDefault();
      e.stopPropagation();
    }
  }, true);
  /* Taking the pointer off the sphere takes its light away. A light set
     down by a tap or the keyboard stays where it was put; touch fires a
     leave after every tap, and that must not put it out. */
  stage.addEventListener("pointerleave", function (e) {
    if (dragging || e.pointerType === "touch") return;
    if (T.mode === "screen" || !T.on) { setHover(null); lightOut(); }
  });

  /* Touch has no hover, so a tap used to open the passage at once and a
     phone never saw what a mark was. Now a tap sets the light down and the
     readout says what it found; a second tap on the lit mark opens it, and
     a second tap on the lit territory flies in, as a click does. A tap off
     the sphere puts the light out. */
  function tapLight(l, p) {
    if (p) {
      if (p.owners && p.owners.length > 1) {
        selectMark(p, (selMark === p && selOwner) ? selOwner.s : null, { push: true });
      }
      lightMark(p, "world", true);
      openMobSheet(p, (selMark === p && selOwner) ? selOwner.s : (p.r ? p.r.slug : null));
      return;
    }
    closeMobSheet();
    var v = unproject(l[0], l[1]);
    if (!v) { setHover(null); lightOut(); return; }
    var g = regionAt(v).g;
    if (g && T.on && T.reg === g && !hover && mode !== "tour" && !focus) {
      setFocus(g); return;
    }
    setHover(null);
    lightWorld(v, "world", true);
  }

  /* ---------------------------------------------- light: keyboard ----
     The sphere takes focus, and the arrow keys carry the light in the
     order the index prints: left and right a section at a time through a
     document and on into the next, up and down a document at a time, Home
     and End to a document's first and last section. Enter opens the lit
     section; Escape puts the light out. The first key lights the mark
     nearest the middle of the view, where the reader is already looking.
     A mark round the back brings the camera to it. */
  cv.tabIndex = 0;
  cv.removeAttribute("aria-hidden");
  cv.setAttribute("role", "application");
  cv.setAttribute("aria-roledescription", "sphere");
  cv.setAttribute("aria-label", "The sphere. Arrow keys carry a light from section to " +
    "section in the order of the index below, up and down a document at a time. " +
    "Enter opens the lit section; Escape puts the light out.");
  function keyOk(p) { return p.on && (!focus || hasOwner(p, focus)); }
  function keyFirst() {
    var best = null;
    for (var i = 0; i < pts.length; i++) {
      var p = pts[i];
      if (!keyOk(p) || p.sx < 0 || p.sx > W || p.sy < 0 || p.sy > H) continue;
      if (!best || p.sz > best.sz) best = p;
    }
    return best;
  }
  function keyNext(p, key) {
    var n = pts.length, i, j, q;
    if (key === "ArrowRight" || key === "ArrowLeft") {
      var d = key === "ArrowRight" ? 1 : -1;
      for (j = 1; j <= n; j++) {
        q = pts[(p.i + d * j + n * 2) % n];
        if (keyOk(q)) return q;
      }
      return p;
    }
    if (key === "Home" || key === "End") {
      var its = p.r.items.filter(keyOk);
      return its.length ? (key === "Home" ? its[0] : its[its.length - 1]) : p;
    }
    var m = regions.length, dr = key === "ArrowDown" ? 1 : -1;
    for (j = 1; j <= m; j++) {
      var g = regions[(p.r.i + dr * j + m * 2) % m];
      for (i = 0; i < g.items.length; i++) if (keyOk(g.items[i])) return g.items[i];
    }
    return p;
  }
  var KEYS = { ArrowRight: 1, ArrowLeft: 1, ArrowUp: 1, ArrowDown: 1, Home: 1, End: 1 };
  cv.addEventListener("keydown", function (e) {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    var k = e.key;
    if (k === "Enter" && hover && T.on) {
      e.preventDefault(); e.stopPropagation();
      if (hover.owners && hover.owners.length > 1 && selMark !== hover) {
        selectMark(hover, null, { push: true, reveal: "scroll" });
      } else {
        window.location.href = (selMark === hover && selOwner) ? selOwner.href : hover.href;
      }
      return;
    }
    if (k === "Escape" && T.on) {
      e.preventDefault(); e.stopPropagation();
      setHover(null); lightOut(); sayEl.textContent = _said = "";
      return;
    }
    if (!KEYS[k]) return;
    e.preventDefault(); e.stopPropagation();
    var cur = hover && T.on && T.mode === "key" ? hover : null;
    var nx = cur ? keyNext(cur, k) : keyFirst();
    if (!nx) return;
    lightMark(nx, "key", true);
    /* round the back, or off the frame when flown in: turn to it, at the
       current zoom, with the same flight every other move uses */
    if (nx.sz < 0.25 || nx.sx < 12 || nx.sx > W - 12 || nx.sy < 12 || nx.sy > H - 12) {
      var f = facing(unit(nx));
      flyTo({ yaw: f.yaw, pitch: f.pitch }, 650);
    }
  });
  var hintBefore = null, hintKeys = "Arrow keys carry the light through the index. " +
    "Up and down change document. Enter opens; Escape puts it out.";
  cv.addEventListener("focus", function () {
    var fv = true;
    try { fv = cv.matches(":focus-visible"); } catch (x) {}
    if (!fv) return;
    hintBefore = hintEl.textContent;
    hintEl.textContent = hintKeys;
  });
  cv.addEventListener("blur", function () {
    if (hintBefore !== null && hintEl.textContent === hintKeys) hintEl.textContent = hintBefore;
    hintBefore = null;
    if (T.mode === "key") { setHover(null); lightOut(); }
  });

  function nearestRegion(mx, my) {
    var best = null, bd = 70 * 70;
    for (var i = 0; i < regions.length; i++) {
      var g = regions[i];
      if (g.sz <= 0.1) continue;
      var dx = g.sx - mx, dy = g.sy - my, d = dx * dx + dy * dy;
      if (d < bd) { bd = d; best = g; }
    }
    return best;
  }

  function markTurned() {
    turned = true;
    if (restore) restore.hidden = false;
    if (caption) caption.textContent = "You have turned it yourself.";
  }
  if (restore) {
    restore.addEventListener("click", function () {
      turned = false;
      restore.hidden = true;
      if (caption) caption.textContent = "";
      if (mode === "tour") showStage(plates[step].getAttribute("data-stage"));
      else setFocus(focus);
    });
  }

  /* ---------------------------------------------------------- focus --- */
  /* The cap the reader is inside, in degrees, from the marks themselves. */
  function focusCapDeg(g) {
    if (g.disc > 0) return g.disc * 180 / Math.PI;
    if (g.capDeg !== undefined) return g.capDeg;
    var m = 0;
    for (var i = 0; i < g.items.length; i++) {
      var p = g.items[i];
      var d = p.x * g.x + p.y * g.y + p.z * g.z;
      var a = Math.acos(Math.max(-1, Math.min(1, d))) * 180 / Math.PI;
      if (a > m) m = a;
    }
    return (g.capDeg = m);
  }

  function setFocus(g) {
    focus = g;
    if (g) {
      var f = facing([g.x, g.y, g.z]);
      /* the cap fills the stage, but never so far that the silhouette leaves
         the frame: the "on a sphere" cue matters most at depth */
      var want = Math.max(1.2, Math.min(2.3, 2.35 - Math.sqrt(g.n) * 0.085));
      var lim = (Math.min(cx, cy) - 10) / (R0 || 1);
      flyTo({ yaw: f.yaw, pitch: f.pitch, zoom: Math.min(want, Math.max(1.15, lim)) }, 1000);
      crumb.hidden = false;
      crumbNow.textContent = g.title + "  ·  " + g.n +
        (g.n === 1 ? " section" : " sections");
      hintEl.textContent = "";
      namedNote = true;
      showDoc(g);
      document.body.classList.add("atlas-indoc");
      [].forEach.call(list.querySelectorAll(".areg"), function (s) {
        s.classList.toggle("cur", s.getAttribute("data-s") === g.slug);
      });
    } else {
      flyTo({ pitch: -0.28, zoom: 1 }, 850);
      crumb.hidden = true;
      namedNote = false;
      hintEl.textContent = defaultHint();
      showDoc(null);
      document.body.classList.remove("atlas-indoc");
      [].forEach.call(list.querySelectorAll(".areg"), function (s) {
        s.classList.remove("cur");
      });
    }
    syncLabels(true); syncRegions(true); invalidate();
  }

  /* The panel carries the focused document in full: every section as a real
     link, in order. The sphere names what it has room for and says how many;
     the panel is where "every one of them" is kept, and the only version of a
     flight a keyboard can take. */
  function showDoc(g) {
    if (!docPanel) return;
    if (!g) {
      docPanel.hidden = true; docPanel.innerHTML = "";
      if (mode === "free") showDocList();
      return;
    }
    var h = document.createElement("div");
    h.className = "adoc-h";
    var a = document.createElement("a");
    a.href = g.url; a.className = "adoc-t"; a.textContent = g.title;
    var m = document.createElement("p");
    m.className = "adoc-m"; m.textContent = g.meta;
    var n = document.createElement("p");
    n.className = "adoc-n";
    var totalOwn = g.allOwners.length;
    var sharedExtra = totalOwn - g.n;
    n.textContent = totalOwn + (totalOwn === 1 ? " section" : " sections") +
      (sharedExtra > 0 ? " (includes " + sharedExtra + " shared headings listed under another owner)" : ", all listed here");
    h.appendChild(a); h.appendChild(m); h.appendChild(n);
    var ol = document.createElement("ol");
    ol.className = "adoc-l";
    g.allOwners.forEach(function (entry) {
      var p = entry.p, ow = entry.owner;
      var li = document.createElement("li");
      li.setAttribute("data-l", String(p.lvl));
      var link = document.createElement("a");
      link.href = ow.href;
      link.textContent = p.t;
      /* the list is the light's other handle: a section pointed at or
         focused here is the section lit there */
      link.addEventListener("focus", function () { lightMark(p, "list"); });
      link.addEventListener("blur", function () { setHover(null); lightOut(); });
      link.addEventListener("mouseenter", function () { lightMark(p, "list"); });
      link.addEventListener("mouseleave", function () { setHover(null); lightOut(); });
      li.appendChild(link);
      if (p.owners && p.owners.length > 1) {
        var ob = document.createElement("button");
        ob.type = "button";
        ob.className = "aown-pill";
        ob.textContent = p.owners.length + " owners \u00b7 " + ow.w.toLocaleString("en-CA") + "w";
        ob.addEventListener("click", function () { selectMark(p, ow.s, { push: true, reveal: "focus" }); });
        li.appendChild(ob);
      }
      ol.appendChild(li);
    });
    docPanel.innerHTML = "";
    docPanel.appendChild(h);
    docPanel.appendChild(ol);
    docPanel.hidden = false;
  }

  /* The hint said "choose a document" over a page with no visible list of
     documents. Free mode names every one, in library order, which is the order
     stop five explains. Sphere, document, section becomes three visible steps
     rather than a model the reader has to infer. */
  var everyDoc = false;
  function showDocList() {
    if (!docPanel || focus) return;
    var h = document.createElement("div");
    h.className = "adoc-h";
    var t = document.createElement("p");
    t.className = "adoc-k";
    var whole = regions.filter(function (r) { return r.surface !== "author"; }).length;
    var mine = lensWant ? regions.filter(function (r) { return r.lens; }) : [];
    t.textContent = mine.length && !everyDoc ? mine.length + " documents for " + roleName(lensRole) : whole + " documents";
    var n = document.createElement("p");
    n.className = "adoc-n";
    n.textContent = "Independent work first. Choose one and the camera flies to it.";
    h.appendChild(t);
    /* with a role chosen the list is that role's documents, and one press
       brings back the rest: lit among all of them, they had to be hunted for */
    if (mine.length) {
      var every = document.createElement("button");
      every.type = "button";
      every.className = "adoc-all";
      every.textContent = everyDoc ? "Show only these " + mine.length : "Show all " + whole;
      every.addEventListener("click", function () {
        everyDoc = !everyDoc; showDocList();
        var again = docPanel.querySelector(".adoc-all"); if (again) again.focus();
      });
      h.appendChild(every);
    }
    h.appendChild(n);
    var ol = document.createElement("ul");
    ol.className = "adoc-r";
    (mine.length && !everyDoc ? mine : regions).forEach(function (r) {
      var li = document.createElement("li");
      var b = document.createElement("button");
      b.type = "button";
      b.className = "adoc-b";
      b.setAttribute("data-surface", r.surface);
      var nm = document.createElement("span");
      nm.className = "adoc-bt";
      nm.textContent = r.title;
      var ct = document.createElement("span");
      ct.className = "adoc-bn";
      ct.textContent = String(r.n);
      b.appendChild(nm); b.appendChild(ct);
      b.addEventListener("click", function () { setFocus(r); });
      b.addEventListener("mouseenter", function () { peek(r); });
      b.addEventListener("mouseleave", function () { peek(null); });
      b.addEventListener("focus", function () { peek(r); });
      b.addEventListener("blur", function () { peek(null); });
      li.appendChild(b);
      ol.appendChild(li);
    });
    /* one stop past the whole list, for a reader on the keyboard */
    var past = document.createElement("button");
    past.type = "button";
    past.className = "adoc-past";
    past.textContent = "Skip the list to the views";
    past.addEventListener("click", function () {
      var b0 = document.querySelector("#amodes [aria-pressed='true']") || bGlobe;
      if (b0 && b0.offsetParent) b0.focus(); else cv.focus();
    });
    docPanel.innerHTML = "";
    docPanel.appendChild(past);
    docPanel.appendChild(h);
    docPanel.appendChild(ol);
    docPanel.hidden = false;
  }
  /* pointing at a name lights its territory: one set, two views */
  var peeked = null;
  function peek(r) {
    if (peeked === r) return;
    peeked = r;
    /* a document's name lights the document, not its first section */
    setHover(null);
    if (r) lightWorld([r.x, r.y, r.z], "list"); else lightOut();
    invalidate();
  }

  /* A flat map does not turn: dragging the Planisphere moves the point the
     disc is centred on, and Equal Earth is fixed on its meridian. */
  function defaultHint() {
    var tail = narrow() ? "Choose a document below to fly to it."
      : "Point at a mark to read the section, click to open it. Choose a document to fly in.";
    if (view === "equal") return "The map is fixed on its centre meridian. " + tail;
    if (view === "plan") return "Drag to move the centre of the disc. " + tail;
    return "Drag to turn it. " + tail;
  }
  /* The footer under the stage names the projection in force, where it is
     centred and what it keeps true. It is rewritten when the view changes
     and when the camera comes to rest, never on a frame of its own. */
  function ll(latR, lonR) {
    return degLabel(latR * 180 / Math.PI, "N", "S") + " " + degLabel(wrapLon(lonR) * 180 / Math.PI, "E", "W");
  }
  var projLast = "";
  function syncProj() {
    if (!projEl) return;
    var t;
    if (view === "equal") {
      t = "Equal Earth \u00b7 centre meridian " + degLabel(EQ_MERIDIAN * 180 / Math.PI, "E", "W") +
        ", cut at " + degLabel(wrapLon(EQ_MERIDIAN + Math.PI) * 180 / Math.PI, "E", "W") +
        " \u00b7 equal-area: every region keeps its share of the surface; shapes shear toward the edges";
    } else if (view === "plan") {
      t = "Planisphere \u00b7 Lambert azimuthal equal-area, centred on " + ll(cam.pitch, -cam.yaw) +
        " \u00b7 equal-area, true bearings from the centre; the rim is the opposite point";
    } else if (view === "globe") {
      t = "Globe \u00b7 orthographic, facing " + ll(cam.pitch, -cam.yaw) +
        " \u00b7 one hemisphere at a time; true shape at the centre, foreshortened toward the limb";
    } else {
      t = "";
    }
    if (cam.zoom > 1.005 || cam.zoom < 0.995) t += " \u00b7 zoom " + cam.zoom.toFixed(2) + "\u00d7";
    if (t !== projLast) { projEl.textContent = t; projLast = t; }
    if (plateK) plateK.textContent = URLS.VIEWS[view] || "Globe";
  }
  document.getElementById("acrumbout").addEventListener("click", function () {
    setFocus(null);
  });

  /* ---------------------------------------------------------- stages -- */
  function showStage(name, snap) {
    staged = STAGES[name] ? STAGES[name]() : null;
    /* On a phone the stage is short and the hint and key sit close under it:
       a staged zoom past 1 pushes the sphere's lower quarter beneath them.
       The composition is the desktop's; the phone gets the whole object. */
    if (staged && staged.cam && narrow()) {
      staged.cam.zoom = Math.min(staged.cam.zoom, 1);
    }
    if (staged && staged.cam) {
      if (snap) {
        /* The opening view is a composed picture, not an arrival: flying into
           it redraws 1,247 marks for 1,100ms and there is no earlier view to
           have been following. Moves between stops still fly, because there
           the motion is what says the two pictures are of one object. */
        cam.yaw = staged.cam.yaw; cam.pitch = staged.cam.pitch;
        cam.zoom = staged.cam.zoom; tween = null;
        project();
      } else flyTo(staged.cam, 1100);
    }
    if (staged && staged.key && staged.key.length) {
      stageKey.hidden = false;
      stageKey.innerHTML = "";
      staged.key.forEach(function (k) {
        var s = document.createElement("span");
        s.className = "sk sk-" + k[0];
        s.appendChild(document.createTextNode(k[1]));
        stageKey.appendChild(s);
      });
    } else {
      stageKey.hidden = true;
      stageKey.textContent = "";
    }
    syncLabels(true); syncRegions(true); invalidate();
  }

  function setStep(i, push) {
    step = Math.max(0, Math.min(plates.length - 1, i));
    turned = false;
    if (restore) restore.hidden = true;
    if (caption) caption.textContent = "";
    plates.forEach(function (pl, k) {
      pl.hidden = k !== step;
      pl.setAttribute("aria-hidden", String(k !== step));
    });
    [].forEach.call(guide.querySelectorAll("a"), function (a, k) {
      if (k === step) a.setAttribute("aria-current", "step");
      else a.removeAttribute("aria-current");
    });
    var prev = document.getElementById("pprev"), next = document.getElementById("pnext");
    prev.setAttribute("aria-disabled", String(step === 0));
    prev.href = "#label-" + Math.max(1, step);
    var lastStep = step === plates.length - 1;
    if (lastStep) {
      next.textContent = "Start exploring →";
      next.href = "#atlas";
    } else {
      next.textContent = "Next label →";
      next.href = "#label-" + (step + 2);
    }
    /* the last plate hands over, so it must not name an arrow that goes
       nowhere; both hints name what is true of a staged view */
    hintEl.textContent = lastStep
      ? "Drag the sphere, or take the whole corpus below."
      : "Drag to turn it, or press → for the next label.";
    showStage(plates[step].getAttribute("data-stage"), !booted);
    if (push && booted) {
      try { history.replaceState(null, "", "#label-" + (step + 1)); } catch (e) {}
    }
    try { sessionStorage.setItem("atlas.step", String(step)); } catch (e) {}
  }

  function toFree(remember) {
    mode = "free";
    staged = null;
    turned = false;
    document.body.classList.remove("atlas-tour");
    if (restore) restore.hidden = true;
    if (caption) caption.textContent = "";
    document.body.classList.add("atlas-free");
    document.body.classList.remove("atlas-indoc");
    plates.forEach(function (pl) { pl.hidden = true; });
    guide.hidden = true;
    navbar.hidden = true;
    freebar.hidden = false;
    if (instr) instr.hidden = false;
    if (footEl) footEl.hidden = false;
    if (tourBar) tourBar.hidden = true;
    stageKey.hidden = true;
    hintEl.textContent = defaultHint();
    if (lensWant) {
      var nFace = 0, fx = 0, fy = 0, fz = 0;
      regions.forEach(function (g) {
        if (!g.lens) return;
        nFace++; fx += g.x; fy += g.y; fz += g.z;
      });
      var fmag = Math.sqrt(fx * fx + fy * fy + fz * fz);
      if (nFace && fmag > 0.05) {
        var ff = facing([fx / fmag, fy / fmag, fz / fmag]);
        flyTo({ yaw: ff.yaw, pitch: ff.pitch, zoom: cam.zoom }, 650);
      }
      driftUntil = 0;
    } else {
      /* the page opens on its face, still; only a reader's own step out of
         the tour is carried by a turn */
      if (booted) flyTo({ pitch: -0.28, zoom: cam.zoom }, 800); else cam.pitch = -0.28;
      driftUntil = 0;
    }
    showDocList();
    setView(view);
    if (remember) {
      try { localStorage.setItem("atlas.seen", "1"); } catch (e) {}
    }
    syncLabels(true); syncRegions(true); invalidate();
  }
  function toTour(i) {
    mode = "tour";
    document.body.classList.add("atlas-tour");
    focus = null;
    showDoc(null);
    document.body.classList.remove("atlas-free");
    document.body.classList.remove("atlas-indoc");
    guide.hidden = false;
    navbar.hidden = false;
    freebar.hidden = true;
    if (instr) instr.hidden = true;
    if (footEl) footEl.hidden = true;
    if (tourBar) tourBar.hidden = false;
    crumb.hidden = true;
    if (results) { results.hidden = true; results.innerHTML = ""; }
    if (typeof closeMobSheet === "function") closeMobSheet();
    setStep(i || 0, true);
    setView(view);
  }

  document.getElementById("pnext").addEventListener("click", function (e) {
    e.preventDefault();
    if (step === plates.length - 1) toFree(true); else setStep(step + 1, true);
  });
  document.getElementById("pprev").addEventListener("click", function (e) {
    e.preventDefault();
    if (step > 0) setStep(step - 1, true);
  });
  document.getElementById("pskip").addEventListener("click", function (e) {
    e.preventDefault(); toFree(true);
    var q0 = document.getElementById("aq");
    if (q0) q0.focus();
  });
  var skipI = document.getElementById("askipi");
  if (skipI) skipI.addEventListener("click", function () {
    toFree(true);
    var b0 = document.querySelector("#amodes [aria-pressed='true']") || document.getElementById("aglobe");
    if (b0 && b0.offsetParent) b0.focus();
    else cv.focus();
  });
  document.getElementById("preplay").addEventListener("click", function () {
    toTour(0);
    var b = document.getElementById("pnext");
    if (b) b.focus();
  });
  [].forEach.call(guide.querySelectorAll("a"), function (a, k) {
    a.addEventListener("click", function (e) { e.preventDefault(); setStep(k, true); });
  });

  /* -------------------------------------------------------- search ---- */
  /* A query used to change one sentence and leave the sphere alone, so it
     produced an emptier picture rather than a more informative one. It now
     lights the hits, swings the camera to their centre of mass, and writes a
     list of real anchors a keyboard can walk. */
  var q = document.getElementById("aq");
  var searchTimer = 0;
  function runSearch() {
    filter = q.value.trim().toLowerCase();
    if (filter && mode === "tour") toFree(true);
    shown = 0;
    var hits = [], sum = [0, 0, 0];
    for (var i = 0; i < pts.length; i++) {
      var p = pts[i];
      p.on = !filter || p.lt.indexOf(filter) > -1 ||
        p.r.title.toLowerCase().indexOf(filter) > -1;
      if (p.on) {
        shown++;
        if (filter && hits.length < 5000) {
          hits.push(p); sum[0] += p.x; sum[1] += p.y; sum[2] += p.z;
        }
      }
    }
    [].forEach.call(list.querySelectorAll(".areg"), function (sec) {
      var any = 0;
      [].forEach.call(sec.querySelectorAll(".areg-l > li"), function (li) {
        var a = li.querySelector("a");
        var t = (a ? a.textContent : "").toLowerCase();
        var ok = !filter || t.indexOf(filter) > -1 ||
          (sec.getAttribute("data-t") || "").toLowerCase().indexOf(filter) > -1;
        li.hidden = !ok;
        if (ok) any++;
      });
      sec.hidden = !any;
    });
    var qt = q.value.trim();
    countEl.textContent = !filter
      ? "Showing all " + pts.length.toLocaleString("en-CA") + " sections."
      : shown === 0
        ? "No section matches “" + qt + "”."
        : "Showing " + shown.toLocaleString("en-CA") + " of " +
          pts.length.toLocaleString("en-CA") + " sections matching “" + qt + "”.";
    /* with no search it says what the page's first line has said, so it is
       left to a screen reader; a search brings it back for everyone */
    countEl.classList.toggle("sr", !filter);
    showResults(hits, qt);
    /* a search is also a move: turn to where the word actually lives */
    if (filter && hits.length && !focus) {
      var m = Math.sqrt(sum[0] * sum[0] + sum[1] * sum[1] + sum[2] * sum[2]);
      if (m > 0.05) {
        var f = facing([sum[0] / m, sum[1] / m, sum[2] / m]);
        flyTo({ yaw: f.yaw, pitch: f.pitch }, 700);
      }
    }
    setHover(null);
    lightOut();
    driftUntil = 0;
    syncLabels(true); syncRegions(true); invalidate();
  }
  function showResults(hits, qt) {
    if (!results) return;
    if (!filter) { results.hidden = true; results.innerHTML = ""; return; }
    results.innerHTML = "";
    if (!hits.length) {
      var e = document.createElement("p");
      e.className = "ares-empty";
      e.textContent = "Try a shorter word, or the name of a document. " +
        "The whole corpus is still on the sphere; clearing the box brings it back.";
      results.appendChild(e);
      results.hidden = false;
      return;
    }
    var byreg = [], seen = {};
    hits.forEach(function (p) {
      if (!seen[p.r.slug]) { seen[p.r.slug] = []; byreg.push(p.r); }
      seen[p.r.slug].push(p);
    });
    byreg.sort(function (a, b) {
      if (lensWant) {
        var al = a.lens ? 1 : 0, bl = b.lens ? 1 : 0;
        if (al !== bl) return bl - al;
      }
      return seen[b.slug].length - seen[a.slug].length;
    });
    var shownN = 0;
    var ol = document.createElement("ol");
    ol.className = "ares-l";
    for (var i = 0; i < byreg.length && shownN < 14; i++) {
      var r = byreg[i], group = seen[r.slug];
      var head = document.createElement("li");
      head.className = "ares-g" + (lensWant && r.lens ? " is-role" : "");
      head.textContent = r.title + (lensWant && r.lens ? " \u00b7 in role" : "") + " \u00b7 " + group.length;
      ol.appendChild(head);
      for (var j = 0; j < group.length && shownN < 14; j++, shownN++) {
        var li = document.createElement("li");
        var a = document.createElement("a");
        a.href = group[j].href;
        a.textContent = group[j].t;
        (function (p) {
          a.addEventListener("focus", function () { lightMark(p, "list"); });
          a.addEventListener("blur", function () { setHover(null); lightOut(); });
          a.addEventListener("click", function () { recordPassageReturn(p, p.r ? p.r.slug : null); });
          li.appendChild(a);
          if (p.owners && p.owners.length > 1) {
            var ob = document.createElement("button");
            ob.type = "button";
            ob.className = "aown-pill";
            ob.textContent = p.owners.length + " owners";
            ob.addEventListener("click", function () { selectMark(p, null, { push: true, reveal: "focus" }); });
            li.appendChild(ob);
          }
        })(group[j]);
        ol.appendChild(li);
      }
    }
    results.appendChild(ol);
    if (hits.length > shownN) {
      var more = document.createElement("p");
      more.className = "ares-more";
      more.textContent = "and " + (hits.length - shownN).toLocaleString("en-CA") +
        " more, every one of them lit on the sphere. The full list has them all.";
      results.appendChild(more);
    }
    results.hidden = false;
  }
  if (q) {
    q.addEventListener("input", function () {
      clearTimeout(searchTimer);
      /* the count line is a live region; announcing every keystroke turns a
         status into a stutter */
      searchTimer = setTimeout(runSearch, 140);
    });
    q.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && q.value) {
        e.preventDefault(); q.value = ""; runSearch();
      }
    });
  }

  /* --------------------------------------------------------- modes ---- */
  var bGlobe = document.getElementById("aglobe");
  var bList = document.getElementById("alist");
  var bPlan = document.getElementById("aplan");
  var bEq = document.getElementById("aeqearth");
  var view = "globe";
  function setPlanisphere(on) {
    unfoldTo = on ? 1 : 0;
    if (reduced) { unfold = unfoldTo; unfoldOn = false; }
    else unfoldOn = true;
    try { sessionStorage.setItem("atlas.plan", on ? "1" : "0"); } catch (e) {}
    invalidate();
  }
  function setEqualEarth(on) {
    eqTo = on ? 1 : 0;
    if (reduced) { eqA = eqTo; eqOn = false; }
    else eqOn = true;
    invalidate();
  }
  if (bPlan) bPlan.addEventListener("click", function () { setView("plan"); });
  if (bEq) bEq.addEventListener("click", function () { setView("equal"); });
  function setZoom(z) { cam.zoom = clampZoom(z); invalidate(); }
  var azin = document.getElementById("azin"), azout = document.getElementById("azout"), az1 = document.getElementById("az1");
  if (azin) azin.addEventListener("click", function () { setZoom(cam.zoom * 1.15); });
  if (azout) azout.addEventListener("click", function () { setZoom(cam.zoom / 1.15); });
  if (az1) az1.addEventListener("click", function () { setZoom(1); });
  cv.addEventListener("wheel", function (e) {
    if (!(e.ctrlKey || e.metaKey)) return;
    e.preventDefault();
    setZoom(cam.zoom * Math.exp(-e.deltaY * 0.0018));
  }, { passive: false });

  /* Clipped to a single pixel, the index kept all 1,247 links in the tab
     order, so a sighted keyboard user fell into thirteen hundred stops with no
     visible focus. It is a disclosure now: away while the sphere is showing,
     one labelled control back, and visible with real focus rings when open. */
  var under = document.getElementById("aunder");
  function syncViewUrl() {
    if (!booted) return;
    URLS.write({ view: view });
  }
  function setView(next) {
    if (next === true) next = view === "list" ? "globe" : view;
    if (next === false) next = "list";
    view = URLS.view(next);
    cv.setAttribute("data-view", view);
    stage.setAttribute("data-view", view);
    var globe = view !== "list";
    stage.hidden = !globe;
    if (under) under.hidden = !globe;
    list.hidden = globe;
    list.classList.toggle("as-compact", globe && narrow());
    bGlobe.setAttribute("aria-pressed", String(view === "globe"));
    if (bPlan) bPlan.setAttribute("aria-pressed", String(view === "plan"));
    if (bEq) bEq.setAttribute("aria-pressed", String(view === "equal"));
    bList.setAttribute("aria-pressed", String(view === "list"));
    document.body.classList.toggle("atlas-listview", view === "list");
    setCompact(globe && narrow());
    if (view === "plan") { setEqualEarth(false); setPlanisphere(true); }
    else if (view === "equal") { setPlanisphere(false); setEqualEarth(true); }
    else if (view === "globe") { setEqualEarth(false); setPlanisphere(false); }
    try { sessionStorage.setItem("atlas.view", view); } catch (e) {}
    syncViewUrl();
    if (mode === "free" && !focus && hintEl && booted) hintEl.textContent = defaultHint();
    syncProj();
    if (typeof syncMobBar === "function") syncMobBar();
    if (globe) { size(); project(); if (booted) { syncLabels(true); syncRegions(true); } kick(); }
  }
  bGlobe.addEventListener("click", function () { setView("globe"); });
  bList.addEventListener("click", function () { setView("list"); });

  /* the whole corpus in one thumb's worth of scrolling, each document's
     sections one tap away */
  var compact = null, pendingCompact = null;
  function setCompact(on) {
    if (!enhanced) { pendingCompact = on; return; }
    if (compact === on) return;
    compact = on;
    [].forEach.call(list.querySelectorAll(".areg"), function (sec) {
      var ol = sec.querySelector(".areg-l");
      var btn = sec.querySelector(".areg-open");
      if (!ol) return;
      if (on) {
        if (!btn) {
          btn = document.createElement("button");
          btn.type = "button";
          btn.className = "areg-open";
          btn.setAttribute("aria-expanded", "false");
          btn.textContent = "Show sections";
          btn.addEventListener("click", function () {
            var open = btn.getAttribute("aria-expanded") === "true";
            btn.setAttribute("aria-expanded", String(!open));
            btn.textContent = open ? "Show sections" : "Hide sections";
            ol.hidden = open;
            sec.classList.toggle("is-open", !open);
          });
          sec.appendChild(btn);
        }
        btn.hidden = false;
        ol.hidden = btn.getAttribute("aria-expanded") !== "true";
        sec.classList.toggle("is-open", !ol.hidden);
      } else {
        if (btn) btn.hidden = true;
        ol.hidden = false;
        sec.classList.remove("is-open");
      }
    });
  }

  /* A document heading flies the camera to that document. A hundred buttons
     and a layout invalidation have nothing to do with first paint, so they
     wait until the main thread is free. */
  var enhanced = false;
  function enhanceIndex() {
    if (enhanced) return;
    enhanced = true;
    [].forEach.call(list.getElementsByClassName("areg"), function (sec) {
      var head = sec.querySelector(".areg-h");
      if (!head || !head.querySelector("a")) return;
      var b = document.createElement("button");
      b.type = "button";
      b.className = "areg-fly";
      b.textContent = "Show on the sphere";
      b.addEventListener("click", function () {
        var g = bySlug[sec.getAttribute("data-s")];
        if (!g) return;
        if (mode === "tour") toFree(true);
        setView(view === "plan" ? "plan" : "globe");
        setFocus(g);
        stage.scrollIntoView({ block: "center",
          behavior: reduced ? "auto" : "smooth" });
      });
      head.appendChild(b);
    });
    if (pendingCompact !== null) { var c = pendingCompact; pendingCompact = null; setCompact(c); }
  }
  function whenIdle(fn) {
    if (window.requestIdleCallback) requestIdleCallback(fn, { timeout: 1800 });
    else setTimeout(fn, 240);
  }

  /* ------------------------------------------------------ keyboard ---- */
  document.addEventListener("keydown", function (e) {
    var tag = (e.target.tagName || "").toLowerCase();
    if (tag === "input" || tag === "textarea" || e.metaKey || e.ctrlKey || e.altKey) return;
    if (mode === "tour") {
      if (e.key === "ArrowRight" || e.key === " ") {
        e.preventDefault();
        if (step === plates.length - 1) toFree(true); else setStep(step + 1, true);
      } else if (e.key === "ArrowLeft") {
        e.preventDefault(); if (step > 0) setStep(step - 1, true);
      } else if (e.key === "Escape") {
        e.preventDefault(); toFree(true);
        /* the tour's own buttons are gone, so focus goes back to the one
           that opened it rather than to the top of the page */
        document.getElementById("preplay").focus({ preventScroll: true });
      }
      return;
    }
    if (e.key === "Escape" && focus) { e.preventDefault(); setFocus(null); }
    var singles = true;
    try { singles = localStorage.getItem("keys.singles") !== "off"; } catch (eS) {}
    if (singles && mode === "free" && (e.key === "+" || e.key === "=")) {
      e.preventDefault(); cam.zoom = clampZoom(cam.zoom * 1.15); invalidate();
    }
    if (singles && mode === "free" && (e.key === "-" || e.key === "_")) {
      e.preventDefault(); cam.zoom = clampZoom(cam.zoom / 1.15); invalidate();
    }
    if (singles && mode === "free" && e.key === "0") {
      e.preventDefault(); cam.zoom = 1; invalidate();
    }
    if (singles && mode === "free" && (e.key === "p" || e.key === "P")) {
      e.preventDefault(); setView(view === "plan" ? "globe" : "plan");
    }
    if (singles && mode === "free" && (e.key === "e" || e.key === "E")) {
      e.preventDefault(); setView(view === "equal" ? "globe" : "equal");
    }
    /* In free view the sphere sits after the document buttons in the tab
       order. An arrow pressed with nothing in particular focused goes
       straight to it, so the light is one key away from page load. */
    if (KEYS[e.key] && (e.target === document.body || e.target === document.documentElement) &&
        !stage.hidden) {
      e.preventDefault();
      cv.focus();
      cv.dispatchEvent(new KeyboardEvent("keydown", { key: e.key, bubbles: true, cancelable: true }));
    }
  });

  var rt;
  window.addEventListener("resize", function () {
    clearTimeout(rt);
    rt = setTimeout(function () {
      _font = null; _mc = {}; _mcn = 0;
      for (var i = 0; i < labels.length; i++) labels[i].w = 0;
      for (var j = 0; j < rlabels.length; j++) rlabels[j].w = 0;
      setView(view);
      if (stage.hidden) return;
      size(); project(); syncLabels(true); syncRegions(true); invalidate();
    }, 120);
  });

  /* ------------------------------------------------------- survey ----
     Left alone in free view, the camera surveys the shelf: it flies from
     document to document on a nearest-neighbour path and holds each one for
     a time proportional to its section count, so the motion is the corpus
     reading itself out, not an idle spin. Any input, anywhere, hands the
     camera straight back and re-arms the clock. Off under reduced motion,
     off on phones, off while the stage is off screen. */
  var svy = { on: false, r: null, t1: 0, idle: 0, seq: [], i: 0 };
  function svyStop() {
    if (svy.t1) { clearTimeout(svy.t1); svy.t1 = 0; }
    if (svy.on) { svy.on = false; svy.r = null; tween = null; invalidate(); }
  }
  /* ------------------------------------------------- word-light ------
     Prose that names a document is live: pointing at the name lights the
     territory, and choosing it flies in. The words carry data-reg, written
     at build time from the same slugs the placement uses. */
  var wlR = null;
  function wlSet(r) {
    if (wlR === r) return;
    wlR = r;
    invalidate();
  }
  (function () {
    var host = document.getElementById("aplates");
    if (!host) return;
    function regOf(e) {
      var el = e.target && e.target.closest && e.target.closest(".lw");
      return el ? bySlug[el.getAttribute("data-reg")] || null : null;
    }
    host.addEventListener("mouseover", function (e) { var r = regOf(e); if (r) wlSet(r); });
    host.addEventListener("mouseout", function (e) { if (regOf(e)) wlSet(null); });
    host.addEventListener("focusin", function (e) { var r = regOf(e); if (r) wlSet(r); });
    host.addEventListener("focusout", function (e) { if (regOf(e)) wlSet(null); });
    function go(e) {
      var r = regOf(e);
      if (!r) return;
      e.preventDefault();
      wlSet(null);
      if (mode !== "free") toFree(true);
      setFocus(r);
    }
    host.addEventListener("click", go);
    host.addEventListener("keydown", function (e) {
      if (e.key === "Enter" || e.key === " ") go(e);
    });
  })();

  document.addEventListener("pointerdown", svyStop, true);
  document.addEventListener("keydown", svyStop, true);
  document.addEventListener("wheel", svyStop, true);
  document.addEventListener("input", svyStop, true);
  document.addEventListener("visibilitychange", function () {
    if (document.hidden) svyStop();
  });
  /* Survey is opt-in. Idle stillness holds: the 12s auto-arm is retired. */

  /* Boot. A returning reader is not made to sit through the labels again, and
     a deep link to one of them wins over both.

     Nothing reads geometry before the index is put away: measuring the stage
     first forced a full layout with 1,247 items still in flow. setView sizes
     the stage itself. */
  /* The sphere's first face is chosen against the data rather than
     inherited: the camera opens on the computed centre of the independent
     work. Both the tour's first stop and a returning reader's free view
     start from the strongest face. */
  if (FACTS.homeC) {
    var hc0 = facing(FACTS.homeC);
    cam.yaw = hc0.yaw; cam.pitch = hc0.pitch;
  }
  /* A reader who arrives from one of the documents finds that document
     front and centre: the sphere orients around where they just were. */
  var cameFrom = null;
  try {
    if (document.referrer) {
      var ru = new URL(document.referrer);
      if (ru.origin === location.origin) {
        var rb = ru.pathname.split("/").pop();
        for (var rf = 0; rf < regions.length; rf++) {
          if (regions[rf].url === rb) { cameFrom = regions[rf]; break; }
        }
      }
    }
  } catch (e) {}
  if (cameFrom) {
    var cf0 = facing([cameFrom.x, cameFrom.y, cameFrom.z]);
    cam.yaw = cf0.yaw; cam.pitch = cf0.pitch;
  }
  /* A reader who arrives from home keeps the sphere's last orientation
     and the role they chose. URL params win; the session store is next. */
  var carriedYaw = null, carriedPitch = null;
  try {
    var uq = new URLSearchParams(location.search);
    if (uq.has("yaw") && uq.has("pitch")) {
      carriedYaw = +uq.get("yaw"); carriedPitch = +uq.get("pitch");
    } else {
      /* Session yaw is a fallback for a core-page arrival whose link lost
         its query. A reload of the Atlas itself is not that arrival: the
         tour stays the first face, as it is on a fresh visit. */
      var fromOther = false;
      if (document.referrer) {
        var ref = new URL(document.referrer);
        var refPage = ref.pathname.split("/").pop() || "index.html";
        fromOther = ref.origin === location.origin && refPage !== "atlas.html"
          && /^(index|library|resume|about|selected)\.html$/.test(refPage);
      }
      if (fromOther) {
        var sy = sessionStorage.getItem("sphere.yaw"), sp = sessionStorage.getItem("sphere.pitch");
        if (sy != null && sp != null) { carriedYaw = +sy; carriedPitch = +sp; }
      }
    }
  } catch (e) {}
  if (carriedYaw != null && isFinite(carriedYaw) && carriedPitch != null && isFinite(carriedPitch)) {
    cam.yaw = carriedYaw; cam.pitch = carriedPitch;
  }
  var LENS_ROLES = {}, LENS_LABELS = {};
  try { LENS_ROLES = JSON.parse((document.getElementById("lens-roles") || {}).textContent || "{}"); } catch (e) {}
  try { LENS_LABELS = JSON.parse((document.getElementById("lens-labels") || {}).textContent || "{}"); } catch (e) {}
  /* The declared label, so FP&A is never printed as "Fpa". */
  function roleName(id) {
    if (!id || id === "all") return "Everything";
    if (Object.prototype.hasOwnProperty.call(LENS_LABELS, id) && LENS_LABELS[id]) return LENS_LABELS[id];
    return id.charAt(0).toUpperCase() + id.slice(1);
  }
  function showFinding(v) {
    var hostF = document.getElementById("lens-findings");
    if (!hostF) return;
    var asides = hostF.querySelectorAll(".lens-find");
    var shown = null;
    for (var i = 0; i < asides.length; i++) {
      var on = asides[i].getAttribute("data-find") === (v || "all");
      asides[i].hidden = !on;
      if (on) shown = asides[i];
    }
    var slot = document.getElementById("atlas-lens");
    var old = slot && slot.parentNode.querySelector(".atlas-find");
    if (old) old.parentNode.removeChild(old);
    /* with no role chosen there is no one finding to lead with */
    if (slot && shown && v && v !== "all") {
      var clone = shown.cloneNode(true);
      clone.hidden = false;
      /* Beside the sphere the finding is one line, the figure and the piece
         it comes from; the full finding and its check open under it. The
         instruments, not the finding, own the first screen here. */
      var wrap = document.createElement("div");
      wrap.className = "atlas-find";
      var line = document.createElement("p");
      line.className = "atlas-find-1";
      var figB = clone.querySelector(".lens-find-fig b");
      var figS = clone.querySelector(".lens-find-fig span");
      var src = clone.querySelector(".lens-find-line a");
      var fb = document.createElement("b");
      fb.textContent = figB ? figB.textContent : "";
      line.appendChild(fb);
      if (figS) {
        var fs = document.createElement("span");
        fs.className = "atlas-find-l";
        fs.textContent = figS.textContent;
        fs.title = figS.textContent;
        line.appendChild(fs);
      }
      if (src) {
        var fa = document.createElement("a");
        fa.href = src.getAttribute("href");
        fa.textContent = src.textContent;
        line.appendChild(fa);
      }
      var more = document.createElement("button");
      more.type = "button";
      more.className = "atlas-find-more";
      more.setAttribute("aria-expanded", "false");
      more.textContent = "The finding";
      var body = clone;
      body.classList.add("atlas-find-b");
      body.id = "atlas-find-b";
      body.hidden = true;
      more.setAttribute("aria-controls", body.id);
      more.addEventListener("click", function () {
        var open = more.getAttribute("aria-expanded") === "true";
        more.setAttribute("aria-expanded", String(!open));
        body.hidden = open;
      });
      line.appendChild(more);
      wrap.appendChild(line);
      wrap.appendChild(body);
      slot.parentNode.insertBefore(wrap, slot.nextSibling);
    }
  }
  function applyLens(v, fly) {
    if (v && v !== "all" && !Object.prototype.hasOwnProperty.call(LENS_ROLES, v)) v = "all";
    lensRole = v || "all";
    var urls = lensRole !== "all" && Object.prototype.hasOwnProperty.call(LENS_ROLES, lensRole) ? LENS_ROLES[lensRole] : null;
    lensWant = null;
    regions.forEach(function (g) {
      g.lens = false;
      if (g.el) g.el.classList.remove("is-lens");
    });
    var nLit = 0, sx = 0, sy = 0, sz = 0;
    if (urls && urls.length) {
      lensWant = {};
      for (var ui = 0; ui < urls.length; ui++) lensWant[urls[ui]] = true;
      regions.forEach(function (g) {
        g.lens = !!lensWant[g.url];
        if (g.el) g.el.classList.toggle("is-lens", g.lens);
        if (g.lens) { nLit++; sx += g.x; sy += g.y; sz += g.z; }
      });
    }
    var note = document.getElementById("atlas-lens");
    if (note) {
      note.hidden = !lensWant;
      if (lensWant) note.textContent = "Role: " + roleName(lensRole) + " \u00b7 " + nLit + " documents lit.";
    }
    everyDoc = false;
    if (docPanel && docPanel.querySelector(".adoc-past")) showDocList();
    document.documentElement.setAttribute("data-lens", lensRole);
    try { sessionStorage.setItem("lens", lensRole === "all" ? "all" : lensRole); } catch (e) {}
    URLS.write({ lens: lensRole });
    /* the shell reads the address before storage, so the address changes
       first; then every carried link and the shell's own echoes follow */
    document.dispatchEvent(new CustomEvent("lenschange", { detail: lensRole }));
    showFinding(lensRole);
    var bar = document.getElementById("atlas-roles");
    if (bar) {
      [].forEach.call(bar.querySelectorAll("[data-lens]"), function (b) {
        var on = b.getAttribute("data-lens") === lensRole;
        b.setAttribute("aria-checked", on ? "true" : "false");
        b.tabIndex = on ? 0 : -1;
      });
    }
    if (fly && lensWant) {
      var mag = Math.sqrt(sx * sx + sy * sy + sz * sz);
      if (nLit && mag > 0.05) {
        var lf = facing([sx / mag, sy / mag, sz / mag]);
        flyTo({ yaw: lf.yaw, pitch: lf.pitch }, 650);
      }
    } else if (!fly && lensWant && carriedYaw == null) {
      var mag2 = Math.sqrt(sx * sx + sy * sy + sz * sz);
      if (nLit && mag2 > 0.05) {
        var lf2 = facing([sx / mag2, sy / mag2, sz / mag2]);
        cam.yaw = lf2.yaw; cam.pitch = lf2.pitch;
      }
    }
    invalidate();
  }
  (function () {
    var bar = document.getElementById("atlas-roles");
    if (bar) {
      var ids = ["all"].concat(Object.keys(LENS_ROLES));
      ids.forEach(function (id) {
        var b = document.createElement("button");
        b.type = "button";
        b.className = "chip";
        b.setAttribute("role", "radio");
        b.setAttribute("data-lens", id);
        b.tabIndex = id === "all" ? 0 : -1;
        b.textContent = roleName(id);
        b.addEventListener("click", function () {
          if (mode !== "free") toFree(true);
          applyLens(id, true);
        });
        bar.appendChild(b);
      });
      bar.addEventListener("keydown", function (e) {
        var radios = [].slice.call(bar.querySelectorAll("[role='radio']"));
        var i = radios.indexOf(document.activeElement);
        if (i < 0) return;
        var n = i;
        if (e.key === "ArrowRight" || e.key === "ArrowDown") n = (i + 1) % radios.length;
        else if (e.key === "ArrowLeft" || e.key === "ArrowUp") n = (i - 1 + radios.length) % radios.length;
        else if (e.key === "Home") n = 0;
        else if (e.key === "End") n = radios.length - 1;
        else return;
        e.preventDefault();
        radios[n].focus();
        radios[n].click();
      });
    }
    var v = null;
    try {
      v = new URLSearchParams(location.search).get("lens") || sessionStorage.getItem("lens");
      if (v && v !== "all" && !Object.prototype.hasOwnProperty.call(LENS_ROLES, v)) v = "all";
    } catch (e) {}
    applyLens(v || "all", false);
  })();
  try {
    var uq2 = new URLSearchParams(location.search);
    if (uq2.has("zoom") && isFinite(+uq2.get("zoom"))) cam.zoom = clampZoom(+uq2.get("zoom"));
    else {
      var sz = sessionStorage.getItem("sphere.zoom");
      if (sz && isFinite(+sz) && (uq2.has("yaw") || uq2.has("lens") || uq2.get("plan") === "1")) {
        cam.zoom = clampZoom(+sz);
      }
    }
    if (uq2.get("plan") === "1" || sessionStorage.getItem("atlas.plan") === "1") {
      unfold = unfoldTo = 1;
    }
  } catch (e) {}
  var seen = false, wanted = -1;
  try { seen = localStorage.getItem("atlas.seen") === "1"; } catch (e) {}
  var m0 = /^#label-(\d)$/.exec(location.hash || "");
  if (m0) wanted = +m0[1] - 1;

  /* The address wins; a view kept in this tab stands in only when the
     address names none, so a return from a passage lands on the face and the
     projection it left. */
  var urlSt = URLS.read(new URLSearchParams(location.search));
  var bootView = urlSt.view;
  if (!bootView) {
    try {
      var savedView = sessionStorage.getItem("atlas.view");
      if (savedView) bootView = URLS.view(savedView);
      else if (sessionStorage.getItem("atlas.plan") === "1") bootView = "plan";
    } catch (e) {}
  }
  bootView = URLS.view(bootView);
  eqA = eqTo = bootView === "equal" ? 1 : 0;
  unfold = unfoldTo = bootView === "plan" ? 1 : 0;
  setView(bootView);

  var initSel = urlSt.sel, initOwn = urlSt.own, initSample = urlSt.sample, initDoc = urlSt.doc, initCompare = urlSt.compare;
  try {
    if (!initSel) initSel = sessionStorage.getItem("atlas.sel");
    if (!initOwn) initOwn = sessionStorage.getItem("atlas.own");
  } catch (e) {}
  if (wanted >= 0) { toTour(wanted); }
  else if (bootView !== "globe" || seen || initSel || initSample != null || initDoc || initCompare
           || (carriedYaw != null && isFinite(carriedYaw) && carriedPitch != null && isFinite(carriedPitch))
           || (lensRole && lensRole !== "all")) {
    toFree(false);
    if (cameFrom) {
      hintEl.textContent = "You came from \u201c" + cameFrom.title +
        "\u201d: its territory is front and centre. Drag to turn the rest.";
    }
  }
  else { toFree(false); }

  /* ------------------------------------ URL composer & passage return --- */
  function recordPassageReturn(p, ownerSlug, explicitHref) {
    try {
      var targetHref = explicitHref || (p ? p.href : "");
      if (!explicitHref && p && p.owners && ownerSlug) {
        for (var i = 0; i < p.owners.length; i++) {
          if (p.owners[i].s === ownerSlug) { targetHref = p.owners[i].href; break; }
        }
      }
      var rec = {
        docUrl: targetHref,
        markTitle: p ? p.t : "",
        frag: targetHref,
        owner: ownerSlug || (p && p.r ? p.r.slug : ""),
        slug: focus ? focus.slug : (ownerSlug || (p && p.r ? p.r.slug : "")),
        yaw: cam.yaw.toFixed(3),
        pitch: cam.pitch.toFixed(3),
        zoom: cam.zoom !== 1 ? cam.zoom.toFixed(2) : "",
        view: view,
        lens: lensRole,
        ts: Date.now()
      };
      sessionStorage.setItem("atlas.return", JSON.stringify(rec));
    } catch (e) {}
  }
  function openPassage(p, ownerSlug, explicitHref) {
    if (!p && !explicitHref) return;
    recordPassageReturn(p, ownerSlug, explicitHref);
    var dest = explicitHref || (p ? p.href : "");
    if (!dest) return;
    if (lensRole && lensRole !== "all" && typeof window.__hrefFor === "function") {
      dest = window.__hrefFor(dest, { lens: lensRole });
    }
    window.location.href = dest;
  }

  /* --------------------------- Dual-Owner Passage Comparison (lazy JSON) -- */
  var cmpHost = document.getElementById("acompare");
  var cmpSampleBtn = document.getElementById("acompare-sample");
  var excerptCache = {};
  var sharedMarks = pts.filter(function (p) { return p.owners && p.owners.length > 1; });
  sharedMarks.sort(function (a, b) { return (b.owners.length - a.owners.length) || (b.w - a.w); });

  function fetchExcerpts(slug) {
    if (excerptCache[slug]) return excerptCache[slug];
    excerptCache[slug] = fetch("atlas-excerpts/" + encodeURIComponent(slug) + ".json")
      .then(function (r) { return r.ok ? r.json() : null; })
      .catch(function () { return null; });
    return excerptCache[slug];
  }
  function ownerAnchor(href) {
    var i = (href || "").indexOf("#");
    return i >= 0 ? href.slice(i + 1) : "";
  }
  function renderCompare(p, slugA, slugB) {
    if (!cmpHost || !p || !p.owners || p.owners.length < 2) return;
    var focusedId = cmpHost.contains(document.activeElement) ? document.activeElement.id : "";
    var owners = p.owners;
    var oA = owners[0], oB = owners[1];
    for (var oi = 0; oi < owners.length; oi++) {
      if (owners[oi].s === slugA) oA = owners[oi];
      if (owners[oi].s === slugB) oB = owners[oi];
    }
    if (oA === oB) oB = owners[0] === oA ? owners[1] : owners[0];

    var totalW = p.w || 0;
    var sumW = 0;
    for (var wi = 0; wi < owners.length; wi++) sumW += (owners[wi].w || 0);
    var empty = !totalW && !sumW;
    function pctOf(w) { return totalW ? (w / totalW * 100) : 0; }

    cmpHost.hidden = false;
    cmpHost.innerHTML = "";
    if (cmpSampleBtn) cmpSampleBtn.setAttribute("aria-expanded", "true");

    var head = document.createElement("div");
    head.className = "acmp-head";
    var kEl = document.createElement("p");
    kEl.className = "acmp-k";
    kEl.textContent = "Dual-Owner Passage Comparison \u00b7 " + owners.length + " owners \u00b7 pooled weight";
    var closeBtn = document.createElement("button");
    closeBtn.type = "button";
    closeBtn.className = "acmp-close";
    closeBtn.textContent = "Close comparison";
    closeBtn.addEventListener("click", function () { closeCompare(true); });
    head.appendChild(kEl);
    head.appendChild(closeBtn);
    cmpHost.appendChild(head);

    var h3 = document.createElement("h3");
    h3.className = "acmp-title";
    h3.textContent = p.t;
    cmpHost.appendChild(h3);

    var sw = document.createElement("div");
    sw.className = "acmp-sw";
    var swLbl = document.createElement("label");
    swLbl.setAttribute("for", "acmp-mark-sel");
    swLbl.textContent = "Pooled heading:";
    var swSel = document.createElement("select");
    swSel.id = "acmp-mark-sel";
    sharedMarks.slice(0, 60).forEach(function (sm) {
      var opt = document.createElement("option");
      opt.value = sm.href;
      opt.textContent = sm.t + " (" + sm.owners.length + " owners, " +
        (sm.w ? sm.w.toLocaleString("en-CA") + " words" : "no measured words") + ")";
      if (sm === p) opt.selected = true;
      swSel.appendChild(opt);
    });
    swSel.addEventListener("change", function () {
      var np = byUrl[swSel.value];
      if (np) {
        selectMark(np, null, { push: false });
        renderCompare(np);
        var ns = document.getElementById("acmp-mark-sel");
        if (ns) ns.focus();
      }
    });
    sw.appendChild(swLbl);
    sw.appendChild(swSel);
    cmpHost.appendChild(sw);

    var ledger = document.createElement("div");
    ledger.className = "acmp-ledger";
    var recon = document.createElement("p");
    recon.className = "acmp-recon";
    if (empty) {
      recon.textContent = "No measured words under this heading. Nothing to apportion.";
    } else {
      recon.textContent = "Pooled mark total: " + totalW.toLocaleString("en-CA") +
        " words \u00b7 Sum of " + owners.length + " owner shares: " + sumW.toLocaleString("en-CA") +
        " words" + (totalW ? " (" + pctOf(sumW).toFixed(1) + "% of the pooled total)" : "");
      var tie = document.createElement("p");
      tie.className = "acmp-sum";
      tie.textContent = sumLine(p);
      ledger.appendChild(recon);
      ledger.appendChild(tie);
    }
    if (empty) ledger.appendChild(recon);
    var ol = document.createElement("ol");
    ol.className = "acmp-owners";
    owners.forEach(function (ow) {
      var li = document.createElement("li");
      li.className = "acmp-owner" + (ow === oA ? " is-a" : (ow === oB ? " is-b" : ""));
      coupleOwner(li, ow.s);
      var pct = pctOf(ow.w || 0);
      var row = document.createElement("div");
      row.className = "acmp-orow";
      var nm = document.createElement("span");
      nm.className = "acmp-oname";
      nm.textContent = ow.title + (ow === oA ? " [A]" : (ow === oB ? " [B]" : ""));
      var val = document.createElement("span");
      val.className = "acmp-oval";
      val.textContent = (ow.w || 0).toLocaleString("en-CA") + " words" + (totalW ? " \u00b7 " + pct.toFixed(1) + "%" : "");
      var sep = ownerSep(p, ow);
      var dg = document.createElement("span");
      dg.className = "acmp-deg";
      dg.textContent = sep == null ? "" : sep.toFixed(1) + "\u00b0 from the mark";
      row.appendChild(nm);
      row.appendChild(val);
      row.appendChild(dg);
      li.appendChild(row);
      if (totalW) {
        var bar = document.createElement("span");
        bar.className = "acmp-bar";
        var fill = document.createElement("i");
        fill.style.width = Math.max(2, Math.min(100, pct)).toFixed(1) + "%";
        bar.appendChild(fill);
        li.appendChild(bar);
      }
      ol.appendChild(li);
    });
    ledger.appendChild(ol);
    cmpHost.appendChild(ledger);

    var pairbar = document.createElement("div");
    pairbar.className = "acmp-pairbar";
    function makePicker(id, lbl, chosen, onCh) {
      var box = document.createElement("label");
      box.className = "acmp-pick";
      var sp = document.createElement("span");
      sp.textContent = lbl;
      var sel = document.createElement("select");
      sel.id = id;
      owners.forEach(function (ow) {
        var o = document.createElement("option");
        o.value = ow.s;
        o.textContent = ow.title + " (" + (ow.w || 0).toLocaleString("en-CA") + "w)";
        if (ow === chosen) o.selected = true;
        sel.appendChild(o);
      });
      sel.addEventListener("change", function () {
        onCh(sel.value);
        var again = document.getElementById(id);
        if (again) again.focus();
      });
      box.appendChild(sp);
      box.appendChild(sel);
      return box;
    }
    pairbar.appendChild(makePicker("acmp-a", "Owner A:", oA, function (v) { renderCompare(p, v, oB.s); }));
    pairbar.appendChild(makePicker("acmp-b", "Owner B:", oB, function (v) { renderCompare(p, oA.s, v); }));
    cmpHost.appendChild(pairbar);

    var grid = document.createElement("div");
    grid.className = "acmp-grid";
    function makePane(tag, ow) {
      var pane = document.createElement("article");
      pane.className = "acmp-pane";
      coupleOwner(pane, ow.s);
      var pm = document.createElement("p");
      pm.className = "acmp-pmeta";
      pm.textContent = tag + " \u00b7 " + (ow.w || 0).toLocaleString("en-CA") + " words" +
        (totalW ? " (" + pctOf(ow.w || 0).toFixed(1) + "%)" : "");
      var sepP = ownerSep(p, ow);
      if (sepP != null) {
        var pd = document.createElement("span");
        pd.className = "acmp-deg";
        pd.textContent = " \u00b7 " + sepP.toFixed(1) + "\u00b0 from the mark";
        pm.appendChild(pd);
      }
      var h4 = document.createElement("h4");
      h4.textContent = ow.title;
      var ex = document.createElement("p");
      ex.className = "acmp-excerpt";
      ex.textContent = "Loading excerpt\u2026";
      var a = document.createElement("a");
      a.className = "acmp-link";
      a.href = ow.href;
      a.textContent = "Open passage in " + ow.title + " \u2192";
      a.addEventListener("click", function () { recordPassageReturn(p, ow.s, ow.href); });
      pane.appendChild(pm);
      pane.appendChild(h4);
      pane.appendChild(ex);
      pane.appendChild(a);
      fetchExcerpts(ow.s).then(function (data) {
        var anc = ownerAnchor(ow.href);
        var txt = data && data.excerpts && anc ? data.excerpts[anc] : "";
        ex.textContent = txt || "Open the passage directly to inspect this section in full context.";
      });
      return pane;
    }
    grid.appendChild(makePane("Owner A", oA));
    grid.appendChild(makePane("Owner B", oB));
    cmpHost.appendChild(grid);
    if (focusedId) {
      var restored = document.getElementById(focusedId);
      if (restored) restored.focus({ preventScroll: true });
    }
  }
  /* the control a panel was opened from, so closing it puts focus back there */
  var cmpOpener = null, resOpener = null;
  function backTo(el, fallback) {
    var t = (el && document.contains(el) && el.offsetParent !== null) ? el : fallback;
    if (t && t.offsetParent !== null) t.focus();
    else cv.focus();
  }
  function openCompare(p, ownerA, ownerB, quiet) {
    var target = (p && p.owners && p.owners.length > 1) ? p : (sharedMarks[0] || null);
    if (!target) return;
    if (!quiet) cmpOpener = document.activeElement;
    if (mode !== "free") toFree(true);
    selectMark(target, ownerA || null, { push: false });
    renderCompare(target, ownerA, ownerB);
    URLS.write({ compare: true });
    if (!quiet) reveal(cmpHost);
  }
  function closeCompare(refocus) {
    if (!cmpHost || cmpHost.hidden) return;
    cmpHost.hidden = true;
    cmpHost.innerHTML = "";
    hoverOwner = null;
    if (cmpSampleBtn) cmpSampleBtn.setAttribute("aria-expanded", "false");
    URLS.write({ compare: null });
    invalidate();
    if (refocus) backTo(cmpOpener, cmpSampleBtn);
    cmpOpener = null;
  }
  if (cmpSampleBtn) {
    cmpSampleBtn.addEventListener("click", function () {
      if (cmpHost && !cmpHost.hidden) { closeCompare(false); return; }
      var cur = (selMark && selMark.owners && selMark.owners.length > 1) ? selMark : (sharedMarks[0] || null);
      openCompare(cur);
    });
  }

  /* ---------------------------- Lazy 7-Work Resonance (zero audio) ------ */
  var resHost = document.getElementById("aresonance");
  var resBtn = document.getElementById("aresonance-btn");
  var resDataPromise = null;
  var resTerm = "evidence", resWorkA = 0, resWorkB = 1, resHitA = 0, resHitB = 0;

  function loadResonance() {
    if (!resDataPromise) {
      resDataPromise = fetch("atlas-excerpts/resonance-7.json")
        .then(function (r) { return r.ok ? r.json() : null; })
        .catch(function () { return null; });
    }
    return resDataPromise;
  }
  function renderResonance(data) {
    if (!resHost || !data || !data.works || !data.works.length) return;
    var focusKey = resHost.contains(document.activeElement)
      ? document.activeElement.getAttribute("data-focus-key") : null;
    var terms = data.terms || [];
    if (terms.indexOf(resTerm) < 0) resTerm = terms[0] || "evidence";
    var works = data.works;
    if (resWorkA >= works.length) resWorkA = 0;
    if (resWorkB >= works.length || resWorkB === resWorkA) resWorkB = (resWorkA + 1) % works.length;

    resHost.hidden = false;
    resHost.innerHTML = "";
    if (resBtn) resBtn.setAttribute("aria-expanded", "true");

    var head = document.createElement("div");
    head.className = "acmp-head";
    var kEl = document.createElement("p");
    kEl.className = "acmp-k";
    kEl.textContent = "Paired word occurrence check \u00b7 7 works \u00b7 silent";
    var closeBtn = document.createElement("button");
    closeBtn.type = "button";
    closeBtn.className = "acmp-close";
    closeBtn.textContent = "Close word check";
    closeBtn.addEventListener("click", function () { closeResonance(true); });
    head.appendChild(kEl);
    head.appendChild(closeBtn);
    resHost.appendChild(head);

    var rule = document.createElement("p");
    rule.className = "ares-rule";
    rule.textContent = data.note || "A word match establishes occurrence only.";
    resHost.appendChild(rule);

    var tbar = document.createElement("div");
    tbar.className = "ares-terms";
    terms.forEach(function (tm) {
      var b = document.createElement("button");
      b.type = "button";
      b.className = "chip";
      b.setAttribute("data-focus-key", "term-" + tm);
      b.setAttribute("aria-pressed", String(tm === resTerm));
      b.textContent = tm;
      b.addEventListener("click", function () {
        resTerm = tm; resHitA = 0; resHitB = 0;
        renderResonance(data);
      });
      tbar.appendChild(b);
    });
    resHost.appendChild(tbar);

    var rows = document.createElement("ol");
    rows.className = "ares-rows";
    works.forEach(function (w, idx) {
      var hits = (w.hits && w.hits[resTerm]) || [];
      var li = document.createElement("li");
      li.className = "ares-row" + (idx === resWorkA ? " is-a" : (idx === resWorkB ? " is-b" : ""));
      var wb = document.createElement("button");
      wb.type = "button";
      wb.className = "ares-wbtn";
      wb.setAttribute("data-focus-key", "work-" + idx);
      wb.disabled = !hits.length;
      wb.textContent = w.label + " (" + hits.length + ")" + (idx === resWorkA ? " [A]" : (idx === resWorkB ? " [B]" : ""));
      wb.addEventListener("click", function () {
        if (idx === resWorkA || idx === resWorkB) return;
        resWorkB = resWorkA; resHitB = resHitA;
        resWorkA = idx; resHitA = 0;
        renderResonance(data);
      });
      var tr = document.createElement("span");
      tr.className = "ares-track";
      tr.setAttribute("aria-hidden", "true");
      hits.slice(0, 60).forEach(function (h) {
        var tick = document.createElement("i");
        tick.style.left = (Math.max(0, Math.min(1, h[0])) * 100).toFixed(2) + "%";
        tr.appendChild(tick);
      });
      li.appendChild(wb);
      li.appendChild(tr);
      rows.appendChild(li);
    });
    resHost.appendChild(rows);

    var grid = document.createElement("div");
    grid.className = "acmp-grid";
    function resPane(tag, wIdx, hIdx, setHit) {
      var w = works[wIdx];
      var hits = (w.hits && w.hits[resTerm]) || [];
      var pane = document.createElement("article");
      pane.className = "acmp-pane";
      var pm = document.createElement("p");
      pm.className = "acmp-pmeta";
      pm.textContent = tag + " \u00b7 " + w.label + " \u00b7 " + hits.length + " matches for \"" + resTerm + "\"";
      var h4 = document.createElement("h4");
      h4.textContent = w.title;
      var ex = document.createElement("p");
      ex.className = "acmp-excerpt";
      var cur = hits.length ? hits[hIdx % hits.length] : null;
      if (cur) {
        ex.appendChild(document.createTextNode(cur[3]));
        var mk = document.createElement("mark");
        mk.textContent = cur[4];
        ex.appendChild(mk);
        ex.appendChild(document.createTextNode(cur[5]));
      } else {
        ex.textContent = "No occurrence of \"" + resTerm + "\" in this work.";
      }
      var foot = document.createElement("div");
      foot.className = "ares-pfoot";
      if (hits.length > 1) {
        var nxt = document.createElement("button");
        nxt.type = "button";
        nxt.className = "chip";
        nxt.setAttribute("data-focus-key", "next-" + tag);
        nxt.textContent = "Next match (" + ((hIdx % hits.length) + 1) + "/" + hits.length + ")";
        nxt.addEventListener("click", function () { setHit((hIdx + 1) % hits.length); renderResonance(data); });
        foot.appendChild(nxt);
      }
      var dest = cur && cur[2] ? (w.url + "#" + cur[2]) : w.url;
      var a = document.createElement("a");
      a.className = "acmp-link";
      a.href = dest;
      a.textContent = "Open in " + w.title + " \u2192";
      a.addEventListener("click", function () { recordPassageReturn(byUrl[dest] || null, w.slug, dest); });
      foot.appendChild(a);
      pane.appendChild(pm);
      pane.appendChild(h4);
      pane.appendChild(ex);
      pane.appendChild(foot);
      return pane;
    }
    grid.appendChild(resPane("Work A", resWorkA, resHitA, function (n) { resHitA = n; }));
    grid.appendChild(resPane("Work B", resWorkB, resHitB, function (n) { resHitB = n; }));
    resHost.appendChild(grid);
    if (focusKey) {
      var restored = [].find.call(resHost.querySelectorAll("[data-focus-key]"), function (el) {
        return el.getAttribute("data-focus-key") === focusKey;
      });
      if (restored && !restored.disabled) restored.focus({ preventScroll: true });
    }
  }
  function closeResonance(refocus) {
    if (!resHost || resHost.hidden) return;
    resHost.hidden = true;
    resHost.innerHTML = "";
    if (resBtn) resBtn.setAttribute("aria-expanded", "false");
    if (refocus) backTo(resOpener, resBtn);
    resOpener = null;
  }
  if (resBtn) {
    resBtn.addEventListener("click", function () {
      if (resHost && !resHost.hidden) { closeResonance(false); return; }
      resOpener = resBtn;
      if (mode !== "free") toFree(true);
      loadResonance().then(function (data) {
        if (data) {
          renderResonance(data);
          reveal(resHost);
        }
      });
    });
  }
  /* Escape closes the panel or sheet that holds focus and hands focus back
     to the control that opened it. */
  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape" || e.defaultPrevented) return;
    var a = document.activeElement;
    if (mobSheet && !mobSheet.hidden && (mobSheet.contains(a) || a === cv || a === document.body)) {
      e.preventDefault(); e.stopPropagation(); closeMobSheet(true); return;
    }
    if (cmpHost && !cmpHost.hidden && (cmpHost.contains(a) || a === cmpSampleBtn)) {
      e.preventDefault(); e.stopPropagation(); closeCompare(true); return;
    }
    if (resHost && !resHost.hidden && (resHost.contains(a) || a === resBtn)) {
      e.preventDefault(); e.stopPropagation(); closeResonance(true); return;
    }
  }, true);

  /* ------------------------------------ Thumb-first Mobile Atlas -------- */
  var mobBar = document.getElementById("amob-bar");
  var mobSheet = document.getElementById("amob-sheet");
  function syncMobBar() {
    if (!mobBar) return;
    var show = narrow() && mode === "free";
    mobBar.hidden = !show;
    document.body.classList.toggle("atlas-thumbs", show);
    [].forEach.call(mobBar.querySelectorAll("[data-mob-view]"), function (btn) {
      var v = btn.getAttribute("data-mob-view");
      btn.setAttribute("aria-pressed", String(view === v));
    });
    var sp = document.getElementById("asamp-panel");
    var st = mobBar.querySelector("[data-mob-action='sample']");
    if (st) st.setAttribute("aria-pressed", String(!!(sp && !sp.hidden)));
  }
  /* The sheet is a non-modal dialog: the sphere above it stays live. Focus
     goes into it when it opens and back to the sphere when it closes. */
  function closeMobSheet(refocus) {
    if (!mobSheet || mobSheet.hidden) return;
    var had = mobSheet.contains(document.activeElement);
    mobSheet.hidden = true;
    mobSheet.innerHTML = "";
    if (refocus === true || had) cv.focus({ preventScroll: true });
  }
  function openMobSheet(p, ownerSlug) {
    if (!mobSheet || !narrow() || !p) return;
    if (window.__atlasSample && document.getElementById("asamp-panel") &&
        !document.getElementById("asamp-panel").hidden) window.__atlasSample.close(true);
    var owners = p.owners && p.owners.length ? p.owners : [{ s: p.r.slug, title: p.r.title, href: p.href, w: p.w }];
    var active = owners[0];
    if (ownerSlug) {
      for (var i = 0; i < owners.length; i++) {
        if (owners[i].s === ownerSlug) { active = owners[i]; break; }
      }
    }
    mobSheet.hidden = false;
    mobSheet.innerHTML = "";

    var head = document.createElement("div");
    head.className = "amob-shead";
    var sk = document.createElement("p");
    sk.className = "amob-sk";
    sk.textContent = owners.length > 1
      ? ("Pooled heading \u00b7 " + owners.length + " owners \u00b7 " + p.w.toLocaleString("en-CA") + "w")
      : (active.title + " \u00b7 " + p.w.toLocaleString("en-CA") + "w");
    var sx = document.createElement("button");
    sx.type = "button";
    sx.className = "amob-sx";
    sx.setAttribute("aria-label", "Close section card");
    sx.textContent = "\u00d7";
    sx.addEventListener("click", function () { closeMobSheet(true); });
    head.appendChild(sk);
    head.appendChild(sx);
    mobSheet.appendChild(head);

    var st = document.createElement("p");
    st.className = "amob-stitle";
    st.textContent = p.t;
    mobSheet.appendChild(st);

    if (owners.length > 1) {
      var owBox = document.createElement("div");
      owBox.className = "amob-owners";
      owners.forEach(function (ow) {
        var chip = document.createElement("button");
        chip.type = "button";
        chip.className = "amob-ochip";
        chip.setAttribute("aria-pressed", String(ow === active));
        chip.textContent = ow.title + " (" + (ow.w || 0).toLocaleString("en-CA") + "w)";
        chip.addEventListener("click", function () {
          selectMark(p, ow.s, { push: false });
          openMobSheet(p, ow.s);
          var on = mobSheet.querySelector(".amob-ochip[aria-pressed='true']");
          if (on) on.focus({ preventScroll: true });
        });
        owBox.appendChild(chip);
      });
      mobSheet.appendChild(owBox);
    }

    var acts = document.createElement("div");
    acts.className = "amob-sacts";
    var go = document.createElement("a");
    go.className = "amob-go";
    go.href = active.href;
    go.textContent = "Open passage \u2192";
    go.addEventListener("click", function (ev) {
      ev.preventDefault();
      openPassage(p, active.s, active.href);
    });
    acts.appendChild(go);
    if (owners.length > 1) {
      var cmp = document.createElement("button");
      cmp.type = "button";
      cmp.className = "amob-sec";
      cmp.textContent = "Compare";
      cmp.addEventListener("click", function () {
        closeMobSheet();
        openCompare(p, active.s);
      });
      acts.appendChild(cmp);
    }
    if (active.r || bySlug[active.s]) {
      var fly = document.createElement("button");
      fly.type = "button";
      fly.className = "amob-sec";
      fly.textContent = "Fly to doc";
      fly.addEventListener("click", function () {
        closeMobSheet(true);
        setFocus(active.r || bySlug[active.s]);
      });
      acts.appendChild(fly);
    }
    mobSheet.appendChild(acts);
    mobSheet.setAttribute("aria-label", "Section details: " + p.t);
    try { mobSheet.focus({ preventScroll: true }); } catch (e) { mobSheet.focus(); }
  }
  if (mobBar) {
    mobBar.addEventListener("click", function (e) {
      var btn = e.target && e.target.closest ? e.target.closest("button") : null;
      if (!btn) return;
      var v = btn.getAttribute("data-mob-view");
      if (v) { closeMobSheet(); setView(v); return; }
      if (btn.getAttribute("data-mob-action") === "sample") {
        closeMobSheet();
        var sb = document.getElementById("asample");
        if (sb) sb.click();
      }
    });
  }
  window.addEventListener("resize", function () {
    if (!narrow()) closeMobSheet();
    syncMobBar();
  });

  if (initDoc && bySlug[initDoc]) {
    setFocus(bySlug[initDoc]);
  }
  var bootMarkHref = initSel;
  if (bootMarkHref && byUrl[bootMarkHref]) {
    var initInfo = ownerByUrl[bootMarkHref];
    var initP = byUrl[bootMarkHref];
    var bootOwner = initOwn || (initInfo && initInfo.owner ? initInfo.owner.s : null);
    selectMark(initP, bootOwner, { silent: true });
    lightMark(initP, "world", true);
    if (carriedYaw == null) {
      var sf = facing(unit(initP));
      cam.yaw = sf.yaw; cam.pitch = sf.pitch; tween = null; driftUntil = 0;
    }
  }
  if (initCompare) {
    var selP = initSel && byUrl[initSel];
    var cp = (selP && selP.owners.length > 1) ? selP : (byUrl[initCompare] || sharedMarks[0]);
    if (cp) openCompare(cp, initOwn || null, null, true);
  }
  syncMobBar();
  /* Tour and free mode both fly the camera. A reader who arrived with an
     orientation keeps that face: the fly is cancelled and the carried
     yaw and pitch are put back before the first paint. */
  if (wanted < 0 && carriedYaw != null && isFinite(carriedYaw) && carriedPitch != null && isFinite(carriedPitch)) {
    tween = null;
    driftUntil = 0;
    cam.yaw = carriedYaw; cam.pitch = carriedPitch;
  }
  booted = true;
  invalidate();
  /* Expose minimal read/select hooks for lazy-loaded atlas-sample.js */
  var sampleLoaded = false, sampleLoading = false;
  window.__atlasApi = {
    pts: pts,
    regions: regions,
    bySlug: bySlug,
    byUrl: byUrl,
    ownerByUrl: ownerByUrl,
    TOTAL_WORDS: TOTAL_WORDS,
    selectMark: selectMark,
    chooseOwner: chooseOwner,
    setView: setView,
    toFree: toFree,
    flyTo: flyTo,
    facing: facing,
    unit: unit,
    lightMark: lightMark,
    invalidate: invalidate,
    openCompare: openCompare,
    openMobSheet: openMobSheet,
    closeMobSheet: closeMobSheet,
    syncMobBar: syncMobBar,
    reveal: reveal,
    getSelected: function () { return { mark: selMark, owner: selOwner }; }
  };
  function loadSampleModule(openNow) {
    var hostA = document.getElementById("atlas");
    var src = hostA && hostA.getAttribute("data-sample-src");
    if (!src) return;
    if (sampleLoaded && window.__atlasSample) {
      if (openNow) window.__atlasSample.toggle();
      return;
    }
    if (sampleLoading) return;
    sampleLoading = true;
    var sc = document.createElement("script");
    sc.src = src;
    sc.defer = true;
    sc.onload = function () {
      sampleLoaded = true;
      sampleLoading = false;
      if (window.__atlasSample) {
        if (openNow) window.__atlasSample.open();
        else window.__atlasSample.boot();
      }
    };
    sc.onerror = function () { sampleLoading = false; };
    document.head.appendChild(sc);
  }
  var bSample = document.getElementById("asample");
  if (bSample) {
    bSample.addEventListener("click", function () {
      if (mode === "tour") toFree(true);
      loadSampleModule(true);
    });
  }
  if (initSample != null) loadSampleModule(false);
  /* One section a day, the same for every visit that day, drawn from the
     corpus itself: the owner asked that the page hand something back each
     time it is opened. Deterministic from the date, so a return visit the
     same day lands on the same passage. */
  (function () {
    var el = document.getElementById("atoday");
    if (!el || !pts.length) return;
    var day = Math.floor(Date.now() / 864e5);
    var p = pts[day % pts.length];
    var a = document.createElement("a");
    a.href = p.href;
    a.textContent = p.t;
    el.appendChild(document.createTextNode("Today\u2019s section: "));
    el.appendChild(a);
    el.appendChild(document.createTextNode(" \u00b7 " + p.r.title));
    /* it stands with the study tools, not between the search and its list */
    var foot = document.getElementById("afoot");
    if (foot) foot.appendChild(el);
    el.hidden = false;
  })();
  whenIdle(enhanceIndex);
})();
