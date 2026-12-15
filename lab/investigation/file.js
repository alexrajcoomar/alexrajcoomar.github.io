/* The file. Enhancement only: theme, keys, and which reading is current.
   With this script off, every exhibit, lever and mark is a link. */
(function () {
  "use strict";

  var reduced = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;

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
      var on = levers[i].getAttribute("data-world") === c.world && (c.hash === "world-" + c.world || c.mark);
      /* The default reading stays current until a lever or a mark is chosen. */
      if (!c.mark && c.hash !== "world-" + c.world && levers[i].classList.contains("is-default")) on = true;
      if (!c.mark && c.hash !== "world-" + c.world && !levers[i].classList.contains("is-default")) on = false;
      levers[i].setAttribute("aria-current", on ? "true" : "false");
    }
    var buttons = document.querySelectorAll(".marks a[data-mark-for]");
    for (var b = 0; b < buttons.length; b++) {
      var name = buttons[b].getAttribute("data-mark-for");
      var mid = c.world + "-" + name;
      if (document.getElementById(mid)) buttons[b].setAttribute("href", "#" + mid);
      buttons[b].setAttribute("aria-current", c.hash === mid ? "true" : "false");
    }
    var scope = document.getElementById("markscope");
    if (scope) {
      var lever = document.querySelector('.rail a[data-world="' + c.world + '"]');
      var label = lever ? lever.getAttribute("data-label") : "";
      var base = scope.getAttribute("data-base") || "";
      var chosen = c.mark || c.hash === "world-" + c.world;
      scope.textContent = (chosen && label) ? ("These marks use the reading: " + label + ".") : base;
    }
    var live = document.getElementById("live");
    var el = c.hash ? document.getElementById(c.hash) : null;
    if (live && el) {
      var text = el.getAttribute("data-live") || "";
      if (!text) {
        var head = el.querySelector ? el.querySelector("h2, h3") : null;
        text = head ? head.textContent : el.textContent;
      }
      text = (text || "").replace(/\s+/g, " ").trim().slice(0, 240);
      if (text && text !== live.textContent) live.textContent = text;
    }
  }

  /* A later key can move focus before the hashchange from the previous
     key arrives. Record the navigation that should still own focus. */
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
  });

  window.addEventListener("hashchange", function () {
    var mine = navEpoch;
    sync();
    if (mine !== epoch) return;
    var id = (location.hash || "").replace(/^#/, "");
    if (id) focusId(id);
  });
  sync();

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
      var ex = document.getElementById("exhibit-" + key);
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
      var levers = [].slice.call(document.querySelectorAll(".rail a[data-world]"));
      if (!levers.length) return;
      var c = current();
      var idx = 0;
      for (var i = 0; i < levers.length; i++) {
        if (levers[i].getAttribute("data-world") === c.world) idx = i;
      }
      var next = key === "]" ? (idx + 1) % levers.length : (idx + levers.length - 1) % levers.length;
      levers[next].click();
      e.preventDefault();
      return;
    }

    if (MARK_KEYS[key]) {
      var c2 = current();
      var id = c2.world + "-" + MARK_KEYS[key];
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
})();
