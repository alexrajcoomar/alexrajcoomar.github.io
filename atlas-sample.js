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
  var INTERVAL = Math.floor(N / K); /* 26365 */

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
    try {
      var u = new URL(location.href);
      if (seed == null) u.searchParams.delete("sample");
      else u.searchParams.set("sample", String(seed));
      history.replaceState(history.state, "", u.pathname + u.search + u.hash);
    } catch (e) {}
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

    /* Pooled-vs-owner diagnostic from live corpus data */
    var overPooled = [], maxOwn = 0;
    for (var pi = 0; pi < api.pts.length; pi++) {
      var pt = api.pts[pi];
      if (pt.owners && pt.owners.length > 1 && pt.w > INTERVAL) overPooled.push(pt);
      for (var oi = 0; oi < (pt.owners || []).length; oi++) {
        if (pt.owners[oi].w > maxOwn) maxOwn = pt.owners[oi].w;
      }
    }
    var conceded = api.byUrl["crucible-run-0.html#what-each-agent-conceded"];
    var concededRates = conceded ? conceded.owners.map(function (ow) {
      return ow.s + " " + (ow.w / INTERVAL * 100).toFixed(2) + "% (" + ow.w.toLocaleString("en-CA") + "w)";
    }).join(", ") : "";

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
    closeBtn.addEventListener("click", close);
    head.appendChild(ey);
    head.appendChild(closeBtn);
    panel.appendChild(head);

    var meta = document.createElement("p");
    meta.className = "asamp-meta";
    meta.textContent = "Population " + cum.toLocaleString("en-CA") + " words, interval " +
      INTERVAL.toLocaleString("en-CA") + ", start " + seed.toLocaleString("en-CA") + ". " +
      Object.keys(distinctRows).length + " distinct owner rows across " +
      Object.keys(docs).length + " documents.";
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
      sub.textContent = item.h.g.title + " \u00b7 " + item.h.w.toLocaleString("en-CA") +
        " words (" + (item.h.w / INTERVAL * 100).toFixed(2) + "% of starts) \u00b7 word " +
        item.pos.toLocaleString("en-CA");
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

    var box = document.createElement("div");
    box.className = "asamp-box";
    var overText = overPooled.map(function (pt) {
      return "\u201c" + pt.t + "\u201d (" + pt.w.toLocaleString("en-CA") + "w pooled)";
    }).join(" and ");
    box.innerHTML =
      "<b>Why pooling misleads:</b> " + overText + " both exceed the " +
      INTERVAL.toLocaleString("en-CA") + "-word interval if pooled, yet no single owner row does " +
      "(largest owner row is " + maxOwn.toLocaleString("en-CA") + " words). " +
      "Resolving to single owners gives \u201cWhat each agent conceded\u201d start hit rates of " +
      concededRates + ".<br>" +
      "<b>Uniform vs word-weighted:</b> Today\u2019s section draws uniformly across 1,834 marks " +
      "(1/1,834 = 0.055% each), whereas \u201cWhat each agent conceded\u201d carries 6.46% of corpus words.<br>" +
      "<b>Limit:</b> Words are not dollars. This is a declared, re-performable reading-list draw, not an audit conclusion.";
    panel.appendChild(box);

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
      za.textContent = z.p.t + " (" + z.g.title + ")";
      zli.appendChild(za);
      zul.appendChild(zli);
    });
    det.appendChild(zul);
    panel.appendChild(det);

    panel.hidden = false;
    if (trigger) trigger.setAttribute("aria-expanded", "true");
    if (sync) writeUrl(seed);
  }

  function close() {
    panel.hidden = true;
    if (trigger) trigger.setAttribute("aria-expanded", "false");
    writeUrl(null);
  }

  function open(seed) {
    var s = seed;
    if (s == null) {
      try { s = new URLSearchParams(location.search).get("sample"); } catch (e) {}
    }
    draw(s || 1, true);
  }

  function toggle() {
    if (panel.hidden) open(); else close();
  }

  function boot() {
    try {
      var s = new URLSearchParams(location.search).get("sample");
      if (s != null) draw(s, false);
    } catch (e) {}
  }

  window.__atlasSample = { open: open, close: close, toggle: toggle, draw: draw, boot: boot };
})();
