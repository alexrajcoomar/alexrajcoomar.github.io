/* The file. Enhancement only: theme, a stored mark, keys.
   With this script off, a mark is still a link, and :target opens the names. */
(function () {
  "use strict";

  var reduced = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
  var STORE = "file.docket";
  var MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  var MARK_LABEL = {
    sign: "Signed", withhold: "Withheld", request: "Requested the slip",
    pass: "Passed", hold: "Held", reclass: "Reclassified",
    rely: "Relied on the screen", doubt: "Did not rely", ask: "Asked for the counterparty"
  };

  function isDark() {
    return document.documentElement.getAttribute("data-theme") !== "light";
  }

  var themesel = document.getElementById("themesel");
  var picks = themesel ? [].slice.call(themesel.querySelectorAll(".tsel")) : [];

  function paintTheme() {
    var dark = isDark();
    for (var i = 0; i < picks.length; i++) {
      var on = (picks[i].getAttribute("data-pick") === "dark") === dark;
      picks[i].setAttribute("aria-pressed", on ? "true" : "false");
    }
  }

  function setTheme(next) {
    document.documentElement.setAttribute("data-theme", next);
    try { localStorage.setItem("theme", next); } catch (err) {}
    paintTheme();
  }

  if (themesel) {
    for (var p = 0; p < picks.length; p++) {
      picks[p].addEventListener("click", function () {
        setTheme(this.getAttribute("data-pick"));
      });
    }
    paintTheme();
  }

  function load() {
    try {
      var raw = localStorage.getItem(STORE);
      return raw ? JSON.parse(raw) : {};
    } catch (err) { return {}; }
  }
  function save(data) {
    try { localStorage.setItem(STORE, JSON.stringify(data)); } catch (err) {}
  }
  function stamp(iso) {
    var d = new Date(iso);
    if (isNaN(d.getTime())) return "";
    var h = d.getHours(), m = d.getMinutes();
    return d.getDate() + " " + MONTHS[d.getMonth()] + " " + d.getFullYear()
      + ", " + (h < 10 ? "0" : "") + h + ":" + (m < 10 ? "0" : "") + m;
  }
  function fileId() {
    return document.body.getAttribute("data-file") || "";
  }
  function touchOpened(file) {
    var data = load();
    var rec = data[file] || {};
    if (!rec.opened) {
      rec.opened = new Date().toISOString();
      data[file] = rec;
      save(data);
    }
  }
  function remember(file, mark, world) {
    if (!file || file === "docket" || !mark) return;
    var data = load();
    var rec = data[file] || {};
    var changed = rec.mark !== mark || rec.world !== world;
    rec.mark = mark;
    rec.world = world;
    if (!rec.opened) rec.opened = new Date().toISOString();
    if (changed || !rec.at) rec.at = new Date().toISOString();
    data[file] = rec;
    save(data);
  }
  function paintDocket() {
    var data = load();
    var files = ["sign", "entry", "screen"];
    var opened = 0;
    for (var i = 0; i < files.length; i++) {
      var rec = data[files[i]];
      var text = "";
      if (rec && rec.mark) {
        text = (MARK_LABEL[rec.mark] || rec.mark) + (rec.at ? " · " + stamp(rec.at) : "");
        opened++;
      } else if (rec && rec.opened) {
        text = "Opened, no mark";
        opened++;
      }
      var notes = document.querySelectorAll('[data-file="' + files[i] + '"]');
      for (var n = 0; n < notes.length; n++) {
        if (notes[n].classList.contains("marknote") || notes[n].classList.contains("sheet-mark")) {
          notes[n].textContent = text;
        }
      }
    }
    var count = document.getElementById("opened-count");
    if (count) count.textContent = opened + " of 3 files opened.";
  }

  function worlds() {
    return (document.body.getAttribute("data-worlds") || "").split(/\s+/).filter(Boolean);
  }
  function marks() {
    return (document.body.getAttribute("data-marks") || "").split(/\s+/).filter(Boolean);
  }

  function current() {
    var h = (location.hash || "").replace(/^#/, "");
    var ws = worlds();
    var ms = marks();
    var world = ws[0] || "";
    var mark = "";
    for (var i = 0; i < ws.length; i++) {
      if (h === "world-" + ws[i]) world = ws[i];
      for (var j = 0; j < ms.length; j++) {
        if (h === ws[i] + "-" + ms[j]) {
          world = ws[i];
          mark = ms[j];
        }
      }
    }
    return { hash: h, world: world, mark: mark };
  }

  function sync() {
    var c = current();
    var levers = document.querySelectorAll(".rail a[data-world]");
    for (var i = 0; i < levers.length; i++) {
      var w = levers[i].getAttribute("data-world");
      var on = false;
      if (c.mark) on = w === c.world;
      else if (c.hash === "world-" + w) on = true;
      else if (!c.hash && levers[i].classList.contains("is-default")) on = true;
      levers[i].setAttribute("aria-current", on ? "true" : "false");
    }
    var buttons = document.querySelectorAll(".marks a[data-mark-for]");
    for (var b = 0; b < buttons.length; b++) {
      var name = buttons[b].getAttribute("data-mark-for");
      var mid = (c.world || worlds()[0] || "") + "-" + name;
      if (document.getElementById(mid)) buttons[b].setAttribute("href", "#" + mid);
      buttons[b].setAttribute("aria-current", c.mark === name ? "true" : "false");
    }
    var live = document.getElementById("live");
    var el = c.hash ? document.getElementById(c.hash) : null;
    if (live && el) {
      var text = el.getAttribute("data-live") || "";
      text = (text || "").replace(/\s+/g, " ").trim().slice(0, 240);
      if (text && text !== live.textContent) live.textContent = text;
    }
    if (c.mark) remember(fileId(), c.mark, c.world);
  }

  var epoch = 0;
  var navEpoch = 0;

  function focusId(id) {
    var el = document.getElementById(id);
    if (!el) return;
    try { el.focus({ preventScroll: true }); }
    catch (err) { el.focus(); }
  }

  function ownNavigation() {
    navEpoch = ++epoch;
  }

  document.addEventListener("click", function (e) {
    var node = e.target;
    while (node && node.tagName !== "A") node = node.parentNode;
    if (!node) return;
    var href = node.getAttribute("href") || "";
    if (href.charAt(0) === "#") ownNavigation();
    /* A reading keeps the mark already made. The link itself stays #world-id
       so its label is not restyled as a mark button. */
    if (node.getAttribute("data-world") && !node.getAttribute("data-mark-for")) {
      var mark = current().mark;
      var next = node.getAttribute("data-world") + "-" + mark;
      if (mark && document.getElementById(next)) {
        e.preventDefault();
        if (location.hash === "#" + next) focusId(next);
        else location.hash = next;
      }
    }
  });

  window.addEventListener("hashchange", function () {
    var mine = navEpoch;
    sync();
    if (mine !== epoch) return;
    var id = (location.hash || "").replace(/^#/, "");
    if (id) focusId(id);
  });

  var MARK_KEYS = {
    s: "sign", w: "withhold", r: "request",
    p: "pass", h: "hold", c: "reclass",
    y: "rely", n: "doubt", a: "ask"
  };

  document.addEventListener("keydown", function (e) {
    if (e.altKey || e.ctrlKey || e.metaKey) return;
    var tag = e.target && e.target.tagName;
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || (e.target && e.target.isContentEditable)) return;
    var key = e.key;

    if (key === "?") {
      var det = document.getElementById("keys");
      if (!det) return;
      det.open = !det.open;
      var summary = det.querySelector("summary");
      if (det.open && summary) summary.focus();
      e.preventDefault();
      return;
    }

    if (key === "Escape") {
      var sheet = document.getElementById("keys");
      if (sheet && sheet.open) {
        sheet.open = false;
        e.preventDefault();
        return;
      }
      var back = document.querySelector("[data-escape]");
      if (back) location.href = back.getAttribute("href");
      return;
    }

    if (key >= "1" && key <= "9") {
      var finding = document.getElementById("finding");
      if (finding && getComputedStyle(finding).display === "none") return;
      var ex = (key === "1" && document.getElementById("names"))
        ? document.getElementById("names")
        : document.getElementById("exhibit-" + key);
      if (!ex) return;
      epoch++;
      try {
        ex.scrollIntoView({ block: "start", behavior: reduced ? "auto" : "smooth" });
      } catch (err) {
        ex.scrollIntoView(true);
      }
      ex.focus();
      e.preventDefault();
      return;
    }

    if (key === "[" || key === "]") {
      if (document.getElementById("finding") && !current().mark) return;
      var levers = [].slice.call(document.querySelectorAll(".rail a[data-world]"));
      if (!levers.length) return;
      var c = current();
      var idx = 0;
      for (var i = 0; i < levers.length; i++) {
        if (levers[i].getAttribute("data-world") === c.world) idx = i;
      }
      var step = key === "]" ? (idx + 1) % levers.length : (idx + levers.length - 1) % levers.length;
      levers[step].click();
      e.preventDefault();
      return;
    }

    if (MARK_KEYS[key]) {
      var c2 = current();
      var id = (c2.world || worlds()[0] || "") + "-" + MARK_KEYS[key];
      if (!document.getElementById(id)) return;
      ownNavigation();
      if (location.hash === "#" + id) focusId(id);
      else location.hash = id;
      e.preventDefault();
      return;
    }

    if (key === "ArrowDown" || key === "ArrowUp") {
      var cards = [].slice.call(document.querySelectorAll(".folder h2 a"));
      if (cards.length < 2) return;
      var at = cards.indexOf(document.activeElement);
      if (at === -1) return;
      var dir = key === "ArrowDown" ? 1 : -1;
      cards[(at + dir + cards.length) % cards.length].focus();
      e.preventDefault();
    }
  });

  var file = fileId();
  if (file && file !== "docket") touchOpened(file);
  if (file === "docket") paintDocket();
  var prior = load()[file];
  if (file && file !== "docket" && prior && prior.mark && !location.hash) {
    var backHash = prior.world + "-" + prior.mark;
    if (document.getElementById(backHash)) location.hash = backHash;
  }
  sync();
})();
