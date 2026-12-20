/* The Long Room. Enhancement only: every link works with scripts off. */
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

  var corpusEl = document.getElementById("wf-corpus");
  var corpus = { pieces: [], links: [] };
  if (corpusEl) {
    try { corpus = JSON.parse(corpusEl.textContent); } catch (e) { corpus = { pieces: [], links: [] }; }
  }
  var bySlug = {};
  corpus.pieces.forEach(function (p) { bySlug[p.slug] = p; });

  /* search */
  var dlg = document.getElementById("wf-search");
  var input = document.getElementById("wf-q");
  var list = document.getElementById("wf-hits");
  var openBtn = document.getElementById("wf-searchbtn");
  var active = 0;

  function hitsFor(q) {
    q = (q || "").trim().toLowerCase();
    var out = [];
    for (var i = 0; i < corpus.pieces.length; i++) {
      var p = corpus.pieces[i];
      var hay = (p.t + " " + p.s + " " + (p.tags || []).join(" ") + " " + (p.c || "") + " " + p.k).toLowerCase();
      if (!q || hay.indexOf(q) > -1) out.push(p);
      if (out.length >= 12) break;
    }
    return out;
  }
  function renderHits() {
    if (!list) return;
    var hits = hitsFor(input.value);
    active = 0;
    if (!hits.length) {
      list.innerHTML = "<li class=\"empty\">No piece matches that search.</li>";
      return;
    }
    list.innerHTML = hits.map(function (p, i) {
      return "<li role=\"option\"><a href=\"" + p.u + "\" aria-selected=\"" + (i === 0 ? "true" : "false") + "\"><b>" +
        escapeHtml(p.t) + "</b><br><span class=\"small\">" + escapeHtml(p.s) + "</span></a></li>";
    }).join("");
  }
  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;", "'": "&#39;" })[c];
    });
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
    list.addEventListener("keydown", function (ev) {
      var links = list.querySelectorAll("a");
      if (!links.length) return;
      if (ev.key === "ArrowDown" || ev.key === "ArrowUp") {
        ev.preventDefault();
        active = ev.key === "ArrowDown" ? Math.min(links.length - 1, active + 1) : Math.max(0, active - 1);
        for (var i = 0; i < links.length; i++) links[i].setAttribute("aria-selected", i === active ? "true" : "false");
        links[active].focus();
      }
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

  /* role desks */
  var tabs = document.querySelectorAll("[data-desk]");
  function showDesk(id) {
    var panels = document.querySelectorAll("[data-desk-panel]");
    tabs.forEach(function (tab) {
      var on = tab.getAttribute("data-desk") === id;
      tab.setAttribute("aria-selected", on ? "true" : "false");
    });
    panels.forEach(function (panel) {
      panel.hidden = panel.getAttribute("data-desk-panel") !== id;
    });
    try {
      var url = new URL(location.href);
      if (id === "all") url.searchParams.delete("lens");
      else url.searchParams.set("lens", id);
      history.replaceState(history.state, "", url.pathname + url.search + url.hash);
    } catch (e) {}
  }
  if (tabs.length) {
    tabs.forEach(function (tab) {
      tab.addEventListener("click", function () { showDesk(tab.getAttribute("data-desk")); });
    });
    var start = "all";
    try { start = new URLSearchParams(location.search).get("lens") || "all"; } catch (e) {}
    if (!document.querySelector('[data-desk="' + start + '"]')) start = "all";
    showDesk(start);
  }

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
      var val = btn.getAttribute("data-value");
      state[key] = val;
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

  /* connection map: document-level, drawn from recorded links */
  var canvas = document.getElementById("wf-map");
  var card = document.getElementById("wf-map-card");
  var nodes = [];
  var hover = -1;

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
    ctx.lineWidth = Math.max(1, canvas.width / 900);
    corpus.links.forEach(function (pair) {
      var a = nodes[index[pair[0]]], b = nodes[index[pair[1]]];
      if (!a || !b) return;
      var lit = hover >= 0 && (nodes[hover] === a || nodes[hover] === b);
      var cross = a.p.surface !== b.p.surface;
      if (!lit && !cross && a.p.surface === "course") return;
      ctx.strokeStyle = lit ? carbon : rule;
      ctx.globalAlpha = lit ? 0.95 : (cross ? 0.7 : 0.55);
      ctx.lineWidth = lit ? Math.max(1.6, canvas.width / 700) : Math.max(1.1, canvas.width / 1000);
      ctx.beginPath();
      ctx.moveTo(a.x, a.y);
      ctx.lineTo(b.x, b.y);
      ctx.stroke();
    });
    ctx.globalAlpha = 1;
    nodes.forEach(function (n, i) {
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
      if (i === hover) {
        ctx.strokeStyle = ink;
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.arc(n.x, n.y, n.r + 4, 0, Math.PI * 2);
        ctx.stroke();
      }
    });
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

  function showNode(i) {
    hover = i;
    drawMap();
    if (!card) return;
    if (i < 0) {
      card.innerHTML = "<h3>The stacks</h3><p>Each mark is one piece. A line is a link one document's prose makes to another. Point at a mark, or tab through the list under the map.</p>";
      return;
    }
    var p = nodes[i].p;
    var related = [];
    corpus.links.forEach(function (pair) {
      if (pair[0] === p.slug && bySlug[pair[1]]) related.push(bySlug[pair[1]]);
      if (pair[1] === p.slug && bySlug[pair[0]]) related.push(bySlug[pair[0]]);
    });
    var uniq = [];
    var seen = {};
    related.forEach(function (r) { if (!seen[r.slug]) { seen[r.slug] = 1; uniq.push(r); } });
    card.innerHTML = "<h3><a href=\"" + p.u + "\">" + escapeHtml(p.t) + "</a></h3>" +
      "<p>" + escapeHtml(p.s) + "</p>" +
      "<p class=\"small\">" + escapeHtml(p.k) + " · " + escapeHtml(p.surface) +
      (p.w ? " · " + p.w.toLocaleString("en-CA") + " words" : "") + "</p>" +
      (uniq.length ? "<p>Linked from the prose:</p><ul>" + uniq.slice(0, 8).map(function (r) {
        return "<li><a href=\"" + r.u + "\">" + escapeHtml(r.t) + "</a></li>";
      }).join("") + "</ul>" : "<p class=\"small\">No recorded prose link to another listed piece.</p>");
  }

  if (canvas) {
    layout();
    drawMap();
    canvas.addEventListener("pointermove", function (ev) { showNode(nodeAt(ev)); });
    canvas.addEventListener("pointerleave", function () { showNode(-1); });
    canvas.addEventListener("click", function (ev) {
      var i = nodeAt(ev);
      if (i >= 0) location.href = nodes[i].p.u;
    });
    window.addEventListener("resize", function () { layout(); drawMap(); });
    showNode(-1);
  }

  /* keep theme in sync if another page wrote it */
  if (!root.getAttribute("data-theme")) {
    var stored = storedTheme();
    if (stored === "light" || stored === "dark") root.setAttribute("data-theme", stored);
  }
  paintTheme();
})();
