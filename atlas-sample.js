/* Lazy-loaded Monetary-Unit Word Sampling draw for the Atlas.
   Loaded only when the reader opens Sample 20 or arrives with ?sample=. */
(function () {
  "use strict";
  var api = window.__atlasApi;
  var panel = document.getElementById("asamp-panel");
  var trigger = document.getElementById("asample");
  if (!api || !panel) return;

  var N = api.TOTAL_WORDS || 527300;
  var K = 20;
  var INTERVAL = Math.floor(N / K);

  /* Build cumulative word-unit frame in Atlas index order (doc order, then reading order k). */
  var frame = [], zeros = [], cum = 0;
  for (var ri = 0; ri < api.regions.length; ri++) {
    var g = api.regions[ri];
    if (g.surface === "author") continue;
    var rows = g.allOwners || [];
    for (var j = 0; j < rows.length; j++) {
      var entry = rows[j];
      var w = entry.owner.w || 0;
      if (w > 0) {
        var lo = cum + 1;
        cum += w;
        frame.push({ p: entry.p, o: entry.owner, g: g, lo: lo, hi: cum, w: w });
      } else {
        zeros.push({ p: entry.p, o: entry.owner, g: g });
      }
    }
  }

  function findHit(wordPos) {
    var lo = 0, hi = frame.length - 1;
    while (lo <= hi) {
      var mid = (lo + hi) >> 1;
      var it = frame[mid];
      if (wordPos < it.lo) hi = mid - 1;
      else if (wordPos > it.hi) lo = mid + 1;
      else return it;
    }
    return null;
  }

  function clampSeed(v) {
    var n = parseInt(v, 10);
    if (!isFinite(n) || n < 1) return 1;
    if (n > INTERVAL) return INTERVAL;
    return n;
  }

  function writeUrl(seed) {
    window.__atlasUrl.write({ sample: seed });
  }

  function fmt(n) { return n.toLocaleString("en-CA"); }
  function pct(x, d) { return (x * 100).toFixed(d) + "%"; }
  function ownerName(o, g) { return o.title || (g && g.title) || o.s; }
  function startShare(w) {
    return w >= INTERVAL ? "every start" : pct(w / INTERVAL, 2) + " of starts";
  }
  function quoted(t) { return "\u201c" + t + "\u201d"; }
  function listOf(items) {
    if (items.length < 2) return items.join("");
    return items.slice(0, -1).join(", ") + (items.length > 2 ? "," : "") + " and " + items[items.length - 1];
  }

  function pooledBox(overPooled, maxOwn, maxOwnRow, bigPooled) {
    var box = document.createElement("div");
    box.className = "asamp-box";
    function para(label, text) {
      var b = document.createElement("b");
      b.textContent = label;
      var pEl = document.createElement("p");
      pEl.appendChild(b);
      pEl.appendChild(document.createTextNode(" " + text));
      box.appendChild(pEl);
    }
    var n = overPooled.length;
    var ivl = fmt(INTERVAL) + "-word interval";
    var why;
    if (!n) {
      why = "No pooled heading exceeds the " + ivl + ", so pooling forces no certain selection in this corpus.";
    } else {
      var shown = overPooled.slice(0, 3).map(function (pt) {
        return quoted(pt.t) + " (" + fmt(pt.w) + " words pooled)";
      });
      if (n > 3) shown.push((n - 3) + " more");
      why = listOf(shown) + " " + (n === 1 ? "exceeds" : (n === 2 ? "both exceed" : "all exceed")) +
        " the " + ivl + " when pooled, so every start would select " + (n === 1 ? "it" : "each of them") + ". ";
      why += maxOwn < INTERVAL
        ? "No single owner row does: the largest, in " + ownerName(maxOwnRow) + ", is " + fmt(maxOwn) + " words."
        : "The largest owner row, in " + ownerName(maxOwnRow) + ", is " + fmt(maxOwn) + " words and exceeds it too.";
    }
    para("Why pooling misleads:", why);
    if (bigPooled) {
      var rates = bigPooled.owners.map(function (ow) {
        return ownerName(ow) + " " + startShare(ow.w || 0) + " (" + fmt(ow.w || 0) + " words)";
      });
      para("Resolved to owners:", "the largest pooled heading, " + quoted(bigPooled.t) + ", splits into " +
        bigPooled.owners.length + " owner rows with start hit rates of " + listOf(rates) + ".");
    }
    var m = api.pts.length;
    var uni = "Today\u2019s section draws uniformly across " + fmt(m) + " marks (1/" + fmt(m) + " = " +
      pct(1 / m, 3) + " each)";
    if (bigPooled && cum) uni += ", whereas " + quoted(bigPooled.t) + " carries " + pct(bigPooled.w / cum, 2) + " of sampled words.";
    else uni += ".";
    para("Uniform vs word-weighted:", uni);
    para("Limit:", "Words are not dollars. This is a declared, re-performable reading-list draw, not an audit conclusion.");
    return box;
  }

  function draw(seed, sync) {
    seed = clampSeed(seed);
    var hits = [], docs = {}, distinctRows = {};
    for (var k = 0; k < K; k++) {
      var pos = seed + k * INTERVAL;
      var h = findHit(pos);
      if (h) {
        hits.push({ idx: k + 1, pos: pos, h: h });
        docs[h.g.slug] = 1;
        distinctRows[h.o.href] = 1;
      }
    }

    /* Pooled-vs-owner diagnostic, every figure counted from the marks */
    var overPooled = [], maxOwn = 0, maxOwnRow = null, bigPooled = null;
    for (var pi = 0; pi < api.pts.length; pi++) {
      var pt = api.pts[pi];
      if (pt.owners && pt.owners.length > 1) {
        if (pt.w > INTERVAL) overPooled.push(pt);
        if (!bigPooled || pt.w > bigPooled.w) bigPooled = pt;
      }
      for (var oi = 0; oi < (pt.owners || []).length; oi++) {
        if (pt.owners[oi].w > maxOwn) { maxOwn = pt.owners[oi].w; maxOwnRow = pt.owners[oi]; }
      }
    }
    overPooled.sort(function (a, b) { return b.w - a.w; });

    panel.innerHTML = "";
    var head = document.createElement("div");
    head.className = "asamp-head";
    var ey = document.createElement("p");
    ey.className = "asamp-ey";
    ey.textContent = "Monetary-unit word sampling \u00b7 20 items";
    var closeBtn = document.createElement("button");
    closeBtn.type = "button";
    closeBtn.className = "asamp-close";
    closeBtn.setAttribute("aria-label", "Close sampling drawer");
    closeBtn.textContent = "\u00d7";
    closeBtn.addEventListener("click", function () { close(); });
    head.appendChild(ey);
    head.appendChild(closeBtn);
    panel.appendChild(head);

    var meta = document.createElement("p");
    meta.className = "asamp-meta";
    meta.textContent = "Population " + cum.toLocaleString("en-CA") + " words, interval " +
      INTERVAL.toLocaleString("en-CA") + ", start " + seed.toLocaleString("en-CA") + ". " +
      Object.keys(distinctRows).length + " distinct owner rows across " +
      Object.keys(docs).length + " documents. \u201c% of starts\u201d is the share of the " +
      fmt(INTERVAL) + " possible starts that select this row.";
    panel.appendChild(meta);

    var form = document.createElement("form");
    form.className = "asamp-form";
    var lbl = document.createElement("label");
    lbl.setAttribute("for", "asamp-seed");
    lbl.textContent = "Start (1 to " + INTERVAL.toLocaleString("en-CA") + ")";
    var inp = document.createElement("input");
    inp.id = "asamp-seed";
    inp.type = "number";
    inp.min = "1";
    inp.max = String(INTERVAL);
    inp.value = String(seed);
    var goBtn = document.createElement("button");
    goBtn.type = "submit";
    goBtn.className = "chip";
    goBtn.textContent = "Draw";
    var rndBtn = document.createElement("button");
    rndBtn.type = "button";
    rndBtn.className = "chip";
    rndBtn.textContent = "Random";
    rndBtn.addEventListener("click", function () {
      draw(1 + Math.floor(Math.random() * INTERVAL), true);
    });
    var p1 = document.createElement("button");
    p1.type = "button";
    p1.className = "chip";
    p1.textContent = "Start 1";
    p1.addEventListener("click", function () { draw(1, true); });
    var pMax = document.createElement("button");
    pMax.type = "button";
    pMax.className = "chip";
    pMax.textContent = "Start " + INTERVAL.toLocaleString("en-CA");
    pMax.addEventListener("click", function () { draw(INTERVAL, true); });
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      draw(inp.value, true);
    });
    form.appendChild(lbl);
    form.appendChild(inp);
    form.appendChild(goBtn);
    form.appendChild(rndBtn);
    form.appendChild(p1);
    form.appendChild(pMax);
    panel.appendChild(form);

    var ol = document.createElement("ol");
    ol.className = "asamp-list";
    hits.forEach(function (item) {
      var li = document.createElement("li");
      li.className = "asamp-item";
      var ix = document.createElement("span");
      ix.className = "asamp-ix";
      ix.textContent = (item.idx < 10 ? "0" : "") + item.idx;
      var body = document.createElement("span");
      var a = document.createElement("a");
      a.href = item.h.o.href;
      a.textContent = item.h.p.t;
      var sub = document.createElement("span");
      sub.className = "asamp-sub";
      sub.textContent = ownerName(item.h.o, item.h.g) + " \u00b7 " + fmt(item.h.w) +
        " words (" + startShare(item.h.w) + ") \u00b7 word " + fmt(item.pos);
      body.appendChild(a);
      body.appendChild(sub);
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "aown-pill";
      btn.textContent = "Locate";
      btn.addEventListener("click", function () {
        api.selectMark(item.h.p, item.h.o.s, { push: false });
        var f = api.facing(api.unit(item.h.p));
        api.flyTo({ yaw: f.yaw, pitch: f.pitch }, 550);
      });
      li.appendChild(ix);
      li.appendChild(body);
      li.appendChild(btn);
      ol.appendChild(li);
    });
    panel.appendChild(ol);

    panel.appendChild(pooledBox(overPooled, maxOwn, maxOwnRow, bigPooled));

    var det = document.createElement("details");
    det.className = "asamp-zeros";
    var sum = document.createElement("summary");
    sum.textContent = "Zero-word rows excluded from word-unit selection (" + zeros.length + " corpus owner rows)";
    det.appendChild(sum);
    var zul = document.createElement("ul");
    zul.className = "asamp-zlist";
    zeros.forEach(function (z) {
      var zli = document.createElement("li");
      var za = document.createElement("a");
      za.href = z.o.href;
      za.textContent = z.p.t + " (" + ownerName(z.o, z.g) + ")";
      zli.appendChild(za);
      zul.appendChild(zli);
    });
    det.appendChild(zul);
    panel.appendChild(det);

    var refocus = panel.contains(document.activeElement) && document.activeElement.id;
    panel.hidden = false;
    if (trigger) trigger.setAttribute("aria-expanded", "true");
    if (sync) writeUrl(seed);
    if (refocus) {
      var again = document.getElementById(refocus);
      if (again) again.focus();
    }
    if (api.syncMobBar) api.syncMobBar();
  }

  /* on a phone the drawer is a bottom sheet over the sphere; it labels
     itself as a dialog only while it is one */
  function sheetRole() {
    var sheet = window.matchMedia && window.matchMedia("(max-width: 48rem)").matches;
    if (sheet) panel.setAttribute("role", "dialog");
    else panel.removeAttribute("role");
  }

  function close(quiet) {
    if (panel.hidden) return;
    var had = panel.contains(document.activeElement);
    panel.hidden = true;
    if (trigger) trigger.setAttribute("aria-expanded", "false");
    writeUrl(null);
    if (api.syncMobBar) api.syncMobBar();
    if (!quiet || had) {
      var tab = document.querySelector("#amob-bar:not([hidden]) [data-mob-action='sample']");
      var back = tab || trigger;
      if (back && back.offsetParent !== null) back.focus({ preventScroll: true });
    }
  }

  function open(seed) {
    var s = seed;
    if (s == null) {
      try { s = new URLSearchParams(location.search).get("sample"); } catch (e) {}
    }
    if (api.closeMobSheet) api.closeMobSheet();
    sheetRole();
    draw(s || 1, true);
    if (api.reveal) api.reveal(panel);
  }

  function toggle() {
    if (panel.hidden) open(); else close();
  }

  function boot() {
    try {
      var s = new URLSearchParams(location.search).get("sample");
      if (s != null) { sheetRole(); draw(s, false); }
    } catch (e) {}
  }

  panel.addEventListener("keydown", function (e) {
    if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); close(); }
  });

  window.__atlasSample = { open: open, close: close, toggle: toggle, draw: draw, boot: boot };
})();
