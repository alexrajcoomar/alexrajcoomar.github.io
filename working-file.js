/* The Long Room. Enhancement only: every link works with scripts off.
   Motion is pointer, focus, or key driven. Nothing requests a frame at rest. */
(function () {
  "use strict";

  var reduced = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
  var root = document.documentElement;

  function storedTheme() {
    try { return localStorage.getItem("theme"); } catch (e) { return null; }
  }
  function isDark() {
    var t = root.getAttribute("data-theme");
    if (t) return t === "dark";
    return !!(window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches);
  }
  function paintTheme() {
    var dark = isDark();
    var picks = document.querySelectorAll(".wf-theme [data-pick]");
    for (var i = 0; i < picks.length; i++) {
      var on = (picks[i].getAttribute("data-pick") === "dark") === dark;
      picks[i].setAttribute("aria-pressed", on ? "true" : "false");
    }
  }
  function setTheme(next) {
    root.setAttribute("data-theme", next);
    try { localStorage.setItem("theme", next); } catch (e) {}
    paintTheme();
    drawMap();
  }
  var themeBox = document.querySelector(".wf-theme");
  if (themeBox) {
    themeBox.addEventListener("click", function (ev) {
      var btn = ev.target.closest("[data-pick]");
      if (!btn) return;
      setTheme(btn.getAttribute("data-pick"));
    });
    paintTheme();
  }

  /* Torch: a static light that moves only when the reader moves. */
  function placeTorch(x, y) {
    root.style.setProperty("--torch-x", x + "px");
    root.style.setProperty("--torch-y", y + "px");
  }
  document.addEventListener("pointermove", function (ev) {
    placeTorch(ev.clientX, ev.clientY);
  });
  document.addEventListener("focusin", function (ev) {
    var box = ev.target.getBoundingClientRect && ev.target.getBoundingClientRect();
    if (box) placeTorch(box.left + box.width / 2, box.top + box.height / 2);
  });

  var corpusEl = document.getElementById("wf-corpus");
  var corpus = { pieces: [], links: [], provenance: [], desks: {}, trails: [] };
  if (corpusEl) {
    try { corpus = JSON.parse(corpusEl.textContent); } catch (e) {}
  }
  var bySlug = {};
  corpus.pieces.forEach(function (p) { bySlug[p.slug] = p; });

  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;", "'": "&#39;" })[c];
    });
  }

  /* command palette */
  var dlg = document.getElementById("wf-search");
  var input = document.getElementById("wf-q");
  var list = document.getElementById("wf-hits");
  var openBtn = document.getElementById("wf-searchbtn");
  var active = 0;

  var actions = [
    { t: "Hiring desk: Audit", s: "Open the audit briefing", u: "index.html?desk=audit", kind: "action" },
    { t: "Hiring desk: Tax", s: "Open the tax briefing", u: "index.html?desk=tax", kind: "action" },
    { t: "Hiring desk: FP&A", s: "Open the FP&A briefing", u: "index.html?desk=fpa", kind: "action" },
    { t: "Hiring desk: Data", s: "Open the data briefing", u: "index.html?desk=data", kind: "action" },
    { t: "Hiring desk: Consulting", s: "Open the consulting briefing", u: "index.html?desk=consulting", kind: "action" },
    { t: "Night ledger", s: "Switch to the dark face", u: "#theme-dark", kind: "action" },
    { t: "Working paper", s: "Switch to the light face", u: "#theme-light", kind: "action" },
    { t: "Interactive instruments", s: "Would you pass, Would you sign, Dollarama desk", u: "tools.html", kind: "action" },
    { t: "Resume", s: "Education, Taxwide, projects", u: "resume.html", kind: "action" },
    { t: "Atlas", s: "Every section, on one sphere", u: "atlas.html", kind: "action" },
    { t: "Reading room", s: "All 78 pieces", u: "library.html", kind: "action" }
  ];

  function hitsFor(q) {
    q = (q || "").trim().toLowerCase();
    var out = [];
    actions.forEach(function (a) {
      var hay = (a.t + " " + a.s).toLowerCase();
      if (!q || hay.indexOf(q) > -1) out.push(a);
    });
    for (var i = 0; i < corpus.pieces.length; i++) {
      var p = corpus.pieces[i];
      var hay = (p.t + " " + p.s + " " + (p.tags || []).join(" ") + " " + (p.c || "") + " " + p.k + " " + (p.roles || []).join(" ")).toLowerCase();
      if (!q || hay.indexOf(q) > -1) {
        out.push({ t: p.t, s: p.s, u: p.u, kind: "piece" });
      }
      if (out.length >= 16) break;
    }
    return out;
  }
  function renderHits() {
    if (!list) return;
    var hits = hitsFor(input.value);
    active = 0;
    if (!hits.length) {
      list.innerHTML = "<li class=\"empty\">No piece or action matches that search.</li>";
      return;
    }
    list.innerHTML = hits.map(function (p, i) {
      return "<li role=\"option\"><a href=\"" + p.u + "\" data-kind=\"" + p.kind + "\" aria-selected=\"" + (i === 0 ? "true" : "false") + "\"><b>" +
        escapeHtml(p.t) + "</b><br><span class=\"small\">" + escapeHtml(p.s) + "</span></a></li>";
    }).join("");
  }
  function openSearch() {
    if (!dlg) return;
    if (typeof dlg.showModal === "function") dlg.showModal();
    else dlg.setAttribute("open", "");
    renderHits();
    if (input) { input.value = ""; input.focus(); }
  }
  function closeSearch() {
    if (!dlg) return;
    if (typeof dlg.close === "function") dlg.close();
    else dlg.removeAttribute("open");
  }
  if (openBtn) openBtn.addEventListener("click", openSearch);
  if (input) input.addEventListener("input", renderHits);
  if (list) {
    list.addEventListener("click", function (ev) {
      var a = ev.target.closest("a");
      if (!a) return;
      if (a.getAttribute("href") === "#theme-dark") { ev.preventDefault(); setTheme("dark"); closeSearch(); }
      if (a.getAttribute("href") === "#theme-light") { ev.preventDefault(); setTheme("light"); closeSearch(); }
    });
    list.addEventListener("keydown", function (ev) {
      var links = list.querySelectorAll("a");
      if (!links.length) return;
      if (ev.key === "ArrowDown" || ev.key === "ArrowUp") {
        ev.preventDefault();
        active = ev.key === "ArrowDown" ? Math.min(links.length - 1, active + 1) : Math.max(0, active - 1);
        for (var i = 0; i < links.length; i++) links[i].setAttribute("aria-selected", i === active ? "true" : "false");
        links[active].focus();
      }
      if (ev.key === "Enter" && links[active]) links[active].click();
    });
  }
  if (input) {
    input.addEventListener("keydown", function (ev) {
      var links = list ? list.querySelectorAll("a") : [];
      if (ev.key === "ArrowDown" && links[0]) { ev.preventDefault(); links[0].focus(); }
      if (ev.key === "Enter" && links[0]) { ev.preventDefault(); links[0].click(); }
    });
  }
  document.addEventListener("keydown", function (ev) {
    var tag = (ev.target && ev.target.tagName) || "";
    var typing = tag === "INPUT" || tag === "TEXTAREA" || (ev.target && ev.target.isContentEditable);
    if ((ev.key === "/" && !typing) || ((ev.metaKey || ev.ctrlKey) && ev.key.toLowerCase() === "k")) {
      ev.preventDefault();
      openSearch();
    }
    if (ev.key === "Escape") closeSearch();
  });

  /* desks and briefings */
  var tabs = document.querySelectorAll("[data-desk]");
  function showDesk(id) {
    tabs.forEach(function (tab) {
      tab.setAttribute("aria-selected", tab.getAttribute("data-desk") === id ? "true" : "false");
    });
    document.querySelectorAll("[data-desk-panel]").forEach(function (panel) {
      panel.hidden = panel.getAttribute("data-desk-panel") !== id;
    });
    document.querySelectorAll("[data-brief]").forEach(function (brief) {
      brief.hidden = brief.getAttribute("data-brief") !== id;
    });
    try {
      var url = new URL(location.href);
      url.searchParams.delete("lens");
      if (id === "all") url.searchParams.delete("desk");
      else url.searchParams.set("desk", id);
      history.replaceState(history.state, "", url.pathname + url.search + url.hash);
    } catch (e) {}
  }
  if (tabs.length) {
    tabs.forEach(function (tab) {
      tab.addEventListener("click", function () { showDesk(tab.getAttribute("data-desk")); });
    });
    var start = "all";
    try {
      var params = new URLSearchParams(location.search);
      start = params.get("desk") || params.get("lens") || "all";
    } catch (e) {}
    if (!document.querySelector('[data-desk="' + start + '"]') && start !== "all") start = "all";
    if (document.querySelector("[data-brief]")) showDesk(start);
    else {
      tabs.forEach(function (tab) {
        tab.setAttribute("aria-selected", tab.getAttribute("data-desk") === start ? "true" : "false");
      });
      document.querySelectorAll("[data-desk-panel]").forEach(function (panel) {
        panel.hidden = panel.getAttribute("data-desk-panel") !== start;
      });
    }
  }

  /* trace a claim */
  document.querySelectorAll(".claim-open").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var open = btn.getAttribute("aria-expanded") === "true";
      document.querySelectorAll(".claim-open").forEach(function (other) {
        other.setAttribute("aria-expanded", "false");
        var chain = document.getElementById(other.getAttribute("aria-controls"));
        if (chain) chain.hidden = true;
      });
      if (!open) {
        btn.setAttribute("aria-expanded", "true");
        var next = document.getElementById(btn.getAttribute("aria-controls"));
        if (next) next.hidden = false;
      }
    });
  });

  /* library filters */
  var cards = document.querySelectorAll(".card[data-slug]");
  var qbox = document.getElementById("lib-q");
  var countline = document.getElementById("lib-count");
  var state = { q: "", kind: "all", surface: "all", role: "all" };
  function applyLib() {
    if (!cards.length) return;
    var shown = 0;
    cards.forEach(function (card) {
      var hay = (card.getAttribute("data-search") || "").toLowerCase();
      var ok = (!state.q || hay.indexOf(state.q) > -1) &&
        (state.kind === "all" || card.getAttribute("data-kind") === state.kind) &&
        (state.surface === "all" || card.getAttribute("data-surface") === state.surface) &&
        (state.role === "all" || (card.getAttribute("data-roles") || "").split(" ").indexOf(state.role) > -1);
      card.hidden = !ok;
      if (ok) shown += 1;
    });
    if (countline) countline.textContent = "Showing " + shown + " of " + cards.length + " pieces";
  }
  if (qbox) {
    qbox.addEventListener("input", function () {
      state.q = qbox.value.trim().toLowerCase();
      applyLib();
    });
  }
  document.querySelectorAll("[data-filter]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var key = btn.getAttribute("data-filter");
      state[key] = btn.getAttribute("data-value");
      document.querySelectorAll('[data-filter="' + key + '"]').forEach(function (other) {
        other.setAttribute("aria-pressed", other === btn ? "true" : "false");
      });
      applyLib();
    });
  });
  try {
    var roleQ = new URLSearchParams(location.search).get("role");
    if (roleQ && document.querySelector('[data-filter="role"][data-value="' + roleQ + '"]')) {
      state.role = roleQ;
      document.querySelectorAll('[data-filter="role"]').forEach(function (btn) {
        btn.setAttribute("aria-pressed", btn.getAttribute("data-value") === roleQ ? "true" : "false");
      });
    }
  } catch (e) {}
  applyLib();

  /* map */
  var canvas = document.getElementById("wf-map");
  var card = document.getElementById("wf-map-card");
  var nodes = [];
  var hover = -1;
  var selected = -1;
  var mapFilter = { role: "all", kind: "all", surface: "all" };

  function matches(p) {
    return (mapFilter.kind === "all" || p.k.toLowerCase() === mapFilter.kind) &&
      (mapFilter.surface === "all" || p.surface === mapFilter.surface) &&
      (mapFilter.role === "all" || (p.roles || []).indexOf(mapFilter.role) > -1);
  }

  function layout() {
    if (!canvas) return;
    var rect = canvas.getBoundingClientRect();
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.max(1, Math.floor(rect.width * dpr));
    canvas.height = Math.max(1, Math.floor(rect.height * dpr));
    var w = canvas.width, h = canvas.height;
    var groups = { independent: [], course: [], personal: [] };
    corpus.pieces.forEach(function (p) {
      (groups[p.surface] || groups.independent).push(p);
    });
    nodes = [];
    function place(list, cx, cy, rx, ry) {
      var n = list.length || 1;
      list.forEach(function (p, i) {
        var a = (Math.PI * 2 * i) / n - Math.PI / 2;
        nodes.push({
          p: p,
          x: cx + Math.cos(a) * rx,
          y: cy + Math.sin(a) * ry,
          r: Math.max(4 * dpr, Math.min(11 * dpr, 3 * dpr + Math.sqrt(p.w || 400) / 18))
        });
      });
    }
    place(groups.independent, w * 0.50, h * 0.34, w * 0.34, h * 0.22);
    place(groups.course, w * 0.32, h * 0.74, w * 0.24, h * 0.16);
    place(groups.personal, w * 0.74, h * 0.74, w * 0.16, h * 0.14);
  }

  function cssVar(name) {
    return getComputedStyle(root).getPropertyValue(name).trim();
  }

  function drawMap() {
    if (!canvas || !nodes.length) return;
    var ctx = canvas.getContext("2d");
    var ink = cssVar("--ink") || "#1c1914";
    var carbon = cssVar("--carbon") || "#1a4f8b";
    var pencil = cssVar("--pencil") || "#9e2b24";
    var rule = cssVar("--ink-3") || "#5c564c";
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    var index = {};
    nodes.forEach(function (n, i) { index[n.p.slug] = i; });
    var focus = selected >= 0 ? selected : hover;
    corpus.links.forEach(function (pair) {
      var a = nodes[index[pair[0]]], b = nodes[index[pair[1]]];
      if (!a || !b) return;
      var lit = focus >= 0 && (nodes[focus] === a || nodes[focus] === b);
      var cross = a.p.surface !== b.p.surface;
      if (!lit && !cross && a.p.surface === "course") return;
      var on = matches(a.p) && matches(b.p);
      ctx.strokeStyle = lit ? carbon : rule;
      ctx.globalAlpha = !on ? 0.08 : (lit ? 0.95 : (cross ? 0.7 : 0.55));
      ctx.lineWidth = lit ? Math.max(1.6, canvas.width / 700) : Math.max(1.1, canvas.width / 1000);
      ctx.beginPath();
      ctx.moveTo(a.x, a.y);
      ctx.lineTo(b.x, b.y);
      ctx.stroke();
    });
    ctx.globalAlpha = 1;
    nodes.forEach(function (n, i) {
      var on = matches(n.p);
      ctx.globalAlpha = on ? 1 : 0.22;
      ctx.beginPath();
      ctx.arc(n.x, n.y, n.r, 0, Math.PI * 2);
      if (n.p.surface === "independent") {
        ctx.fillStyle = carbon;
        ctx.fill();
      } else if (n.p.surface === "personal") {
        ctx.fillStyle = pencil;
        ctx.fill();
      } else {
        ctx.strokeStyle = ink;
        ctx.lineWidth = Math.max(1.2, canvas.width / 800);
        ctx.stroke();
      }
      if (i === focus || i === selected) {
        ctx.strokeStyle = ink;
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.arc(n.x, n.y, n.r + 4, 0, Math.PI * 2);
        ctx.stroke();
      }
    });
    ctx.globalAlpha = 1;
  }

  function nodeAt(ev) {
    var rect = canvas.getBoundingClientRect();
    var dpr = canvas.width / rect.width;
    var x = (ev.clientX - rect.left) * dpr;
    var y = (ev.clientY - rect.top) * dpr;
    var best = -1, bestD = 18 * dpr;
    nodes.forEach(function (n, i) {
      var d = Math.hypot(n.x - x, n.y - y);
      if (d < bestD) { bestD = d; best = i; }
    });
    return best;
  }

  function relatedOf(slug) {
    var outgoing = [], incoming = [];
    corpus.links.forEach(function (pair) {
      if (pair[0] === slug && bySlug[pair[1]]) outgoing.push(bySlug[pair[1]]);
      if (pair[1] === slug && bySlug[pair[0]]) incoming.push(bySlug[pair[0]]);
    });
    return { outgoing: outgoing, incoming: incoming };
  }

  function inspect(i) {
    selected = i;
    hover = i;
    drawMap();
    document.querySelectorAll(".map-node").forEach(function (btn) {
      btn.setAttribute("aria-current", nodes[i] && btn.getAttribute("data-slug") === nodes[i].p.slug ? "true" : "false");
    });
    if (!card) return;
    if (i < 0) {
      card.innerHTML = "<h3>Inspector</h3><p>Each mark is one piece. A line is a link one document's prose makes to another.</p>";
      return;
    }
    var p = nodes[i].p;
    var rel = relatedOf(p.slug);
    function hopList(items, empty) {
      if (!items.length) return "<p class=\"small\">" + empty + "</p>";
      return "<ul class=\"hops\">" + items.slice(0, 10).map(function (r) {
        return "<li><button type=\"button\" class=\"hop\" data-slug=\"" + r.slug + "\">" + escapeHtml(r.t) + "</button></li>";
      }).join("") + "</ul>";
    }
    card.innerHTML = "<h3>" + escapeHtml(p.t) + "</h3>" +
      "<p>" + escapeHtml(p.s) + "</p>" +
      "<p class=\"small\">" + escapeHtml(p.k) + " · " + escapeHtml(p.surface) +
      (p.d ? " · " + escapeHtml(p.d) : "") +
      (p.w ? " · " + p.w.toLocaleString("en-CA") + " words" : "") + "</p>" +
      "<p class=\"small\">Desks: " + ((p.roles && p.roles.length) ? escapeHtml(p.roles.join(", ")) : "none declared") + "</p>" +
      "<p><a class=\"btn-go\" href=\"" + p.u + "\">Open the piece</a></p>" +
      "<p class=\"kicker\">Outgoing prose links</p>" + hopList(rel.outgoing, "No outgoing prose link to another listed piece.") +
      "<p class=\"kicker\">Incoming prose links</p>" + hopList(rel.incoming, "No incoming prose link from another listed piece.");
  }

  function indexOfSlug(slug) {
    for (var i = 0; i < nodes.length; i++) if (nodes[i].p.slug === slug) return i;
    return -1;
  }

  function moveSelection(dir) {
    if (!nodes.length) return;
    var i = selected < 0 ? 0 : selected;
    var guard = 0;
    do {
      i = (i + dir + nodes.length) % nodes.length;
      guard += 1;
    } while (!matches(nodes[i].p) && guard < nodes.length);
    inspect(i);
  }

  if (canvas) {
    layout();
    drawMap();
    canvas.addEventListener("pointermove", function (ev) {
      hover = nodeAt(ev);
      drawMap();
    });
    canvas.addEventListener("pointerleave", function () {
      hover = selected;
      drawMap();
    });
    canvas.addEventListener("click", function (ev) {
      var i = nodeAt(ev);
      if (i >= 0) inspect(i);
    });
    canvas.addEventListener("keydown", function (ev) {
      if (ev.key === "ArrowRight" || ev.key === "ArrowDown") { ev.preventDefault(); moveSelection(1); }
      if (ev.key === "ArrowLeft" || ev.key === "ArrowUp") { ev.preventDefault(); moveSelection(-1); }
      if (ev.key === "Enter" && selected >= 0) { ev.preventDefault(); location.href = nodes[selected].p.u; }
      if (ev.key === "Escape") { inspect(-1); }
    });
    window.addEventListener("resize", function () { layout(); drawMap(); });
  }

  document.querySelectorAll("[data-map-filter]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var key = btn.getAttribute("data-map-filter");
      mapFilter[key] = btn.getAttribute("data-value");
      document.querySelectorAll('[data-map-filter="' + key + '"]').forEach(function (other) {
        other.setAttribute("aria-pressed", other === btn ? "true" : "false");
      });
      drawMap();
    });
  });
  document.querySelectorAll(".map-node").forEach(function (btn) {
    btn.addEventListener("click", function () {
      inspect(indexOfSlug(btn.getAttribute("data-slug")));
      if (canvas) canvas.focus();
    });
  });
  if (card) {
    card.addEventListener("click", function (ev) {
      var hop = ev.target.closest(".hop");
      if (!hop) return;
      inspect(indexOfSlug(hop.getAttribute("data-slug")));
    });
  }

  if (!root.getAttribute("data-theme")) {
    var stored = storedTheme();
    if (stored === "light" || stored === "dark") root.setAttribute("data-theme", stored);
  }
  paintTheme();
})();
