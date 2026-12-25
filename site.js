/* ============================================================
   Alex Rajcoomar: portfolio
   One script for every page. Hand-written, no dependencies.

   Everything here is an enhancement: with JavaScript off the
   pages are still complete documents and every link still works.
   ============================================================ */

/* atlas-url:begin
   The one place the Atlas address is spelled. The build copies this block,
   byte for byte, into atlas.html ahead of atlas.js and into the return
   script of every standalone piece, and fails when a copy drifts or when a
   view token used anywhere else is not one of VIEWS. Selection is sel and
   own; mark and owner are read as older spellings and never written. */
(function (w) {
  if (w.__atlasUrl) return;
  var VIEWS = { globe: "Globe", plan: "Planisphere", equal: "Equal Earth", list: "List" };
  var ALIAS = { eqearth: "equal", planisphere: "plan" };
  var ROLES = { tax: "Tax", audit: "Audit", fpa: "FP&A", data: "Data" };
  var KEYS = ["yaw", "pitch", "zoom", "view", "plan", "sel", "own", "mark", "owner", "doc", "sample", "compare"];
  function has(o, k) { return Object.prototype.hasOwnProperty.call(o, k); }
  function view(v) {
    v = String(v == null ? "" : v).toLowerCase();
    if (has(ALIAS, v)) v = ALIAS[v];
    return has(VIEWS, v) ? v : "globe";
  }
  function read(sp) {
    var v = sp.has("view") ? view(sp.get("view")) : (sp.get("plan") === "1" ? "plan" : null);
    return {
      lens: sp.get("lens"), yaw: sp.get("yaw"), pitch: sp.get("pitch"), zoom: sp.get("zoom"), view: v,
      sel: sp.get("sel") || sp.get("mark"), own: sp.get("own") || sp.get("owner"),
      doc: sp.get("doc"), sample: sp.get("sample"), compare: sp.get("compare")
    };
  }
  function put(sp, k, v) { if (v == null || v === "" || v === false) sp.delete(k); else sp.set(k, String(v)); }
  function apply(sp, st) {
    if ("lens" in st) put(sp, "lens", st.lens && st.lens !== "all" ? st.lens : null);
    if ("yaw" in st || "pitch" in st) {
      var ok = st.yaw != null && st.yaw !== "" && st.pitch != null && st.pitch !== "";
      put(sp, "yaw", ok ? st.yaw : null); put(sp, "pitch", ok ? st.pitch : null);
    }
    if ("zoom" in st) put(sp, "zoom", st.zoom != null && +st.zoom !== 1 ? st.zoom : null);
    if ("view" in st) { sp.delete("plan"); var v = view(st.view); put(sp, "view", v === "globe" ? null : v); }
    if ("sel" in st) { sp.delete("mark"); put(sp, "sel", st.sel); }
    if ("own" in st) { sp.delete("owner"); put(sp, "own", st.own); }
    if ("doc" in st) put(sp, "doc", st.doc);
    if ("sample" in st) put(sp, "sample", st.sample);
    if ("compare" in st) put(sp, "compare", st.compare ? "1" : null);
    return sp;
  }
  function strip(sp) { KEYS.forEach(function (k) { sp.delete(k); }); return sp; }
  function write(st, push) {
    try {
      var u = new URL(location.href);
      apply(u.searchParams, st);
      var next = u.pathname + u.search + u.hash;
      if (next === location.pathname + location.search + location.hash) return;
      if (push) history.pushState(history.state, "", next);
      else history.replaceState(history.state, "", next);
    } catch (e) {}
  }
  function fromReturn(ret, lens) {
    var r = lens === "all" ? null : (lens && lens !== "all" ? lens : (ret.lens && ret.lens !== "all" ? ret.lens : null));
    return {
      lens: r,
      yaw: ret.yaw, pitch: ret.pitch, zoom: ret.zoom, view: ret.view,
      sel: ret.frag || "", own: ret.owner || "", doc: ret.slug || ""
    };
  }
  function label(ret, lens) {
    var bits = ["Atlas"];
    if (ret.markTitle) bits.push(ret.markTitle);
    var v = view(ret.view);
    if (v !== "globe") bits.push(VIEWS[v]);
    var r = lens === "all" ? null : (lens && lens !== "all" ? lens : (ret.lens && ret.lens !== "all" ? ret.lens : null));
    if (r) bits.push(has(ROLES, r) ? ROLES[r] : r);
    return bits.join(" \u00b7 ");
  }
  function returnHref(ret, lens) {
    var u = new URL("atlas.html", location.href);
    apply(u.searchParams, fromReturn(ret, lens));
    return "atlas.html" + u.search;
  }
  w.__atlasUrl = { VIEWS: VIEWS, ROLES: ROLES, view: view, read: read, apply: apply, strip: strip,
                   write: write, fromReturn: fromReturn, label: label, returnHref: returnHref };
})(window);
/* atlas-url:end */

/* ----------------------------------------------------------- the hand ----
   A drawing that scrolls is an instrument, and scrolling is the hand that
   works it. As a drawing comes up the window it is told how far it has come,
   from 0, its question, to 1, its answer: scroll back and it goes back by the
   same way, stop and it stops. The page is never held or slowed.

     var h = hand.follow(el, { set: function (p) { ... } });

   set(p) draws the state p. The way is measured on one point of el, "at"
   (0 its top, 1 its foot, .5 when not given): p is 0 while that point is
   lower than "from" of the window's height and 1 once it is above "to"
   (1.02 and .52 when not given; either may be a function).

   whole: true, in their place, is for a drawing large enough to be watched.
   Its way begins once a third of it is on screen (a quarter, for one that
   nearly fills the window) and is over while all of it is, or as much as the
   window holds, with 120 pixels of scroll still to go before its top leaves.
   Between the two it takes "span" of the window's height, .63 when not given.
   A page that opens with the drawing in sight begins it at the first scroll,
   and the foot of the page never comes before the answer.

   place: true is for what says where the reader is, and not how far a drawing
   has come: the row being read, the ink that runs down a long table. It is
   given p as it stands, without settling, and a jump is to it like any scroll.

   h.hold() lets go: a reader who has taken the drawing in hand keeps it, and
   no later scroll moves it. h.held says whether that has happened. h.asked is
   the p the page's place asks for.

   Settling. A wheel moves a page in jumps, so the p a drawing is given runs
   after the p asked of it, as a door on a good closer does: quickly, without
   passing it, the same at any frame rate, and over within 240 milliseconds of
   the last scroll. After that no frame is asked for.

   Jumping. A reader who comes by a role link, an address with a # in it, the
   back button or the End key did not scroll a drawing through its question,
   and is given its answer. When the page is about to jump, or has moved more
   than six tenths of a window in one frame, every drawing in or above the
   window it lands on takes p = 1 and keeps it, until it has gone back below
   the foot of the window. From then on it follows again. hand.leap(el) says
   that the page is about to stand at el. Until the reader does something, or
   for the first 800 milliseconds after the page has loaded, every move of the
   page is the browser finding its place, and counts as a jump.

   A reader who asked for less motion is given 1, the answer, at once and for
   good. So is paper.

   hand.beside(read) is for what else on the page answers the scroll. After a
   scroll or a resize read is called once, in the same frame, with the
   drawings' own boxes just read and nothing yet written. It reads what it
   needs and may give back what it will write, which is called when all of them
   have read: so the page is laid out once a frame and not once for each. ---- */
/* until the reader has scrolled, pressed or typed, what a script sets as the page
   opens is simply there: nothing fades by itself. From then on (.woken) a word or a
   stroke that changes may take its short time */
(function (root, on) {
  function wake() { root.classList.add("woken"); on.forEach(function (n) { removeEventListener(n, wake, true); }); }
  on.forEach(function (n) { addEventListener(n, wake, { capture: true, passive: true }); });
})(document.documentElement, ["scroll", "pointerdown", "keydown"]);

window.hand = (function () {
  "use strict";
  var all = [], others = [], raf = 0, moved = true, was = scrollY, then = 0, last = -1e9, printing = false, opening = true;
  var still = matchMedia("(prefers-reduced-motion:reduce)"), phone = matchMedia("(max-width:44rem)"), QUICK = 34, REST = 240;
  function val(v) { return typeof v === "function" ? v() : v; }
  function clamp(v) { return v < 0 ? 0 : v > 1 ? 1 : v; }
  function floor() { return document.documentElement.scrollHeight - innerHeight; }
  /* the p asked of a drawing whose box is r, once the page has moved on by dy */
  function place(f, r, dy, end) {
    var H = innerHeight, top = r.top - dy, a, b;
    if (!f.whole) { a = val(f.from); b = val(f.to); return clamp((a - (top + r.height * f.at) / H) / (a - b)); }
    /* on a phone the header's first row stays over the page */
    var first = r.top + scrollY, room = Math.max(phone.matches ? 188 : 132, val(f.room) || 0);
    a = Math.min(first, H - r.height * (r.height > 0.7 * H ? 0.25 : 1 / 3));
    b = Math.max(room, a - f.span * H, first - end + 8);
    return a > b ? clamp((a - top) / (a - b)) : top < a ? 1 : 0;
  }
  function give(f, p) { f.p = p; if (p !== f.drawn) { f.drawn = p; f.set(p); } }
  /* where everything is, read first; then the drawings, written */
  function run(t) {
    raf = 0;
    var H = innerHeight, y = scrollY, at = t || performance.now(), dt = then ? Math.min(0.1, Math.max(0, at - then) / 1000) : 1 / 60;
    var over = !t || still.matches || printing || at - last > REST, more = false, jump = Math.abs(y - was) > 0.6 * H || (opening && y > 0), end;
    /* a jump that was stopped on its way keeps no promise */
    if (over) all.forEach(function (f) { if (f.kept === 1) { f.kept = 0; moved = true; } });
    if (moved) { end = floor(); all.forEach(function (f) {
      if (f.held) return;
      var r = f.el.getBoundingClientRect(), p = place(f, r, 0, end), below = r.top >= H || y < 1;
      f.out = r.top >= H || r.bottom <= 0;
      if (f.place) { f.p = f.asked = still.matches || printing ? 1 : p; return; }
      /* kept: 1, promised by a jump that is under way; 2, given */
      if (p > 0 && (jump || f.kept)) f.kept = 2;
      else if (f.kept === 2 && below) f.kept = 0;
      f.asked = still.matches || printing || f.kept ? 1 : p;
    }); }
    var wrote = moved && t ? others.map(function (f) { return f(); }) : [];
    moved = false; was = y;
    all.forEach(function (f) {
      if (f.held) return;
      if (f.kept === 1) more = true;
      if (f.p === f.asked && !f.v) return;
      var x = f.p - f.asked, c, e;
      if (!over && !jump && !f.out) {
        c = (f.v + QUICK * x) * dt; e = Math.exp(-QUICK * dt);
        f.v = (f.v - QUICK * c) * e; x = (x + c) * e;
        if (Math.abs(x) > 0.0006 || Math.abs(f.v) > 0.02) { more = true; f.p = clamp(f.asked + x); return; }
      }
      f.v = 0; f.p = f.asked;
    });
    all.forEach(function (f) { if (!f.held) give(f, f.p); });
    wrote.forEach(function (f) { if (f) f(); });
    then = more ? at : 0;
    if (more) raf = requestAnimationFrame(run);
  }
  function ask() { moved = true; last = performance.now(); if (!raf) raf = requestAnimationFrame(run); }
  /* the page is about to stand dy farther down */
  function leap(dy) {
    var end = floor();
    dy = Math.max(-scrollY, Math.min(end - scrollY, dy));
    all.forEach(function (f) { if (!f.held && !f.kept && !f.place && place(f, f.el.getBoundingClientRect(), dy, end) > 0) f.kept = 1; });
    ask();
  }
  function goal(el) { leap(el.getBoundingClientRect().top); }
  addEventListener("scroll", ask, { passive: true });
  addEventListener("resize", ask, { passive: true });
  function opened() { opening = false; }
  ["wheel", "touchstart", "pointerdown", "keydown"].forEach(function (n) { addEventListener(n, opened, { capture: true, passive: true, once: true }); });
  addEventListener("load", function () { ask(); setTimeout(opened, 800); });
  addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest('a[href*="#"]');
    if (!a || a.pathname !== location.pathname || a.host !== location.host || a.hash.length < 2) return;
    try { a = document.getElementById(decodeURIComponent(a.hash.slice(1))); } catch (x) { a = null; }
    if (a) goal(a);
  }, true);
  addEventListener("keydown", function (e) {
    if ((e.key === "End" || (e.key === "ArrowDown" && e.metaKey)) && !e.defaultPrevented && !/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) leap(1e9);
  });
  if (still.addEventListener) still.addEventListener("change", ask);
  addEventListener("beforeprint", function () { printing = moved = true; run(); });
  addEventListener("afterprint", function () { printing = false; moved = true; run(); });
  return {
    follow: function (el, o) {
      var f = { el: el, set: o.set, at: o.at === undefined ? 0.5 : o.at, from: o.from === undefined ? 1.02 : o.from, to: o.to === undefined ? 0.52 : o.to,
        whole: o.whole, place: o.place, room: o.room, span: o.span || 0.63, v: 0, kept: 0, held: false };
      f.hold = function () { f.held = true; };
      f.asked = place(f, el.getBoundingClientRect(), 0, floor());
      /* a page that opens part way down was jumped to */
      if (scrollY > 0 && f.asked > 0 && !f.place) f.kept = 2;
      if (still.matches || printing || f.kept) f.asked = 1;
      all.push(f); give(f, f.asked);
      return f;
    },
    leap: goal,
    beside: function (f) { others.push(f); },
    /* the part of p between a and b, as 0 to 1, eased at both ends */
    part: function (p, a, b) { p = clamp((p - a) / (b - a)); return p * p * (3 - 2 * p); },
    /* a way with its own pace. Each stop is [p, value, speed]: the value runs
       smoothly from stop to stop and passes each at that speed, so a drawing
       can start and end gently, linger where its quantity crosses a line, and
       stand still for the last of its scroll */
    pace: function (stops) {
      return function (p) {
        var n = stops.length, i = 1, a = stops[0], b = stops[n - 1], w, t, q;
        if (p <= a[0]) return a[1];
        if (p >= b[0]) return b[1];
        while (p > stops[i][0]) i++;
        a = stops[i - 1]; b = stops[i]; w = b[0] - a[0]; t = (p - a[0]) / w; q = 1 - t;
        return a[1] * (1 + 2 * t) * q * q + b[1] * t * t * (3 - 2 * t) + w * (a[2] * t * q * q - b[2] * t * t * q);
      };
    },
    still: still
  };
})();

(function () {
  "use strict";

  var reduced = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* Single-key shortcuts (/, ?, g, j, k) can be turned off from the
     keyboard sheet. On unless the reader has said otherwise; the guarded
     read matches every other storage access in this file. */
  var SINGLES = "keys.singles";
  function singlesOn() {
    try { return localStorage.getItem(SINGLES) !== "off"; } catch (e) { return true; }
  }

  /* ---------------------------------------------------- theme -----
     Two named states, Obsidian and Archival light, as a group of two
     buttons: the pressed one is the theme in force, the other is the
     offer. On a first visit a soft light comes up behind it once and goes, so
     a reader learns the site has two faces; this browser remembers, and it
     never comes by itself again. The same light answers a pointer, the
     keyboard and a press (site.css), and none of it is there for a reader who
     asked for less motion. A switch is an exposure change: a
     view transition where the browser has one, a synchronised transition of
     the colour properties elsewhere, 220ms decelerating into the new state,
     and nothing moving once it has settled. */
  var themesel = document.getElementById("themesel");
  var picks = themesel ? [].slice.call(themesel.querySelectorAll(".tsel")) : [];
  function isDark() {
    var t = document.documentElement.getAttribute("data-theme");
    if (t) return t === "dark";
    return !!(window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches);
  }
  function paintTheme() {
    var dark = isDark();
    for (var i = 0; i < picks.length; i++) {
      var on = (picks[i].getAttribute("data-pick") === "dark") === dark;
      picks[i].setAttribute("aria-pressed", on ? "true" : "false");
    }
  }
  function setTheme(next) {
    document.documentElement.setAttribute("data-theme", next);
    /* Guarded: some embedded contexts throw on storage access, and the
       switch must still work when they do. */
    try { localStorage.setItem("theme", next); } catch (e) {}
    paintTheme();
  }
  var switching = 0;
  function switchTheme(next) {
    if (next === (isDark() ? "dark" : "light")) return;
    var root = document.documentElement;
    if (!reduced && typeof document.startViewTransition === "function") {
      document.startViewTransition(function () { setTheme(next); });
      return;
    }
    if (!reduced) {
      root.classList.add("theme-switching");
      clearTimeout(switching);
      switching = setTimeout(function () { root.classList.remove("theme-switching"); }, 260);
    }
    setTheme(next);
  }
  var glowing = 0;
  function glow(why, ms) {
    themesel.setAttribute("data-glow", why);
    clearTimeout(glowing);
    glowing = setTimeout(function () { themesel.removeAttribute("data-glow"); }, ms);
  }
  if (themesel) {
    for (var pi = 0; pi < picks.length; pi++) {
      picks[pi].addEventListener("click", function () { glow("press", 1200); switchTheme(this.getAttribute("data-pick")); });
    }
    paintTheme();
    if (window.matchMedia) {
      var mq = matchMedia("(prefers-color-scheme: dark)");
      if (mq.addEventListener) mq.addEventListener("change", paintTheme);
    }
    /* the pressed chip follows the attribute however it is set */
    new MutationObserver(paintTheme).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
    /* the first visit's one glow, and the flag that ends it. A page opened in
       a tab nobody is looking at waits until somebody does. */
    var greet = function () {
      if (document.hidden) return;
      document.removeEventListener("visibilitychange", greet);
      var SEEN = "theme.seen", first = false;
      try { first = !localStorage.getItem(SEEN); localStorage.setItem(SEEN, "1"); } catch (e) {}
      if (first) glow("first", 3200);
    };
    document.addEventListener("visibilitychange", greet);
    greet();
  }

  /* The year at the foot is the build's. A reader whose own calendar has gone
     on to a later one is shown theirs; it is never set back. */
  var fine = document.querySelector("footer.site .fine > span"), year = fine && fine.firstChild;
  if (year && year.nodeType === 3) {
    var printed = /\d{4}/.exec(year.data), now = new Date().getFullYear();
    if (printed && now > +printed[0]) year.data = year.data.replace(printed[0], now);
  }

  /* The flat library-filter block that used to sit here targeted a
     #list element no page has carried since the library moved to
     grouped sections; the grouped filter below is the live one, and
     both bound listeners to the same #q. Removed rather than kept as a
     trap for the next editor. */

  /* -------------------------------------------- command palette ----
     Search every piece from any page. Opened by the header button,
     by "/" and by Cmd or Ctrl + K. Fully keyboard operable, and it
     returns focus to whatever opened it. */
  var work = window.WORK || [];
  var pal = document.getElementById("cmdk");
  var input = document.getElementById("cmdk-input");
  var results = document.getElementById("cmdk-list");
  var openBtn = document.getElementById("searchbtn");
  if (pal && input && results && work.length) {
    var cur = 0, items = [];

    function score(it, t) {
      if (!t) return 1;
      var title = it.t.toLowerCase(), sub = (it.s || "").toLowerCase();
      var other = ((it.c || "") + " " + it.k + " " + (it.d || "")).toLowerCase();
      if (title.indexOf(t) === 0) return 100;
      if (title.indexOf(t) > -1) return 70;
      if (sub.indexOf(t) > -1) return 45;
      if (other.indexOf(t) > -1) return 30;
      /* every word of the query present somewhere */
      var all = title + " " + sub + " " + other, parts = t.split(/\s+/);
      for (var i = 0; i < parts.length; i++) if (all.indexOf(parts[i]) < 0) return 0;
      return 15;
    }
    function render() {
      var term = input.value.trim().toLowerCase();
      var t = term;
      var hits = work.map(function (it) { return { it: it, s: score(it, t) }; })
                     .filter(function (r) { return r.s > 0; })
                     .sort(function (a, b) { return b.s - a.s; })
                     .slice(0, 9);
      /* An empty box leads with what this reader opened last. These are
         marked as their own band rather than folded into the kind groups,
         where a recently opened tool would sink to the bottom. */
      var recentSet = {};
      if (!term) {
        var rec = readRecent();
        if (rec.length) {
          var byUrl = {};
          work.forEach(function (it) { byUrl[it.u] = it; });
          var lead = rec.map(function (u) { return byUrl[u]; }).filter(Boolean)
                        .map(function (it) { recentSet[it.u] = 1; return { it: it, s: 999 }; });
          hits = lead.concat(hits.filter(function (r) { return !recentSet[r.it.u]; })).slice(0, 9);
        }
      }
      results.textContent = "";
      if (!hits.length) {
        var empty = el("li", "cmdk-empty");
        empty.textContent = "Nothing matches that. Try a course code, or a word from a title.";
        results.appendChild(empty);
        items = [];
        return;
      }
      /* Built as nodes, not as a string of HTML. Titles and subtitles come from
         content/pieces.json, which is written by the editor, so an ampersand or
         an angle bracket typed into a title used to land in this markup
         unescaped. textContent cannot be talked into becoming an element. */
      /* Grouped by what the piece is, so nine results read as three short
         lists rather than one undifferentiated one. */
      var order = ["Essay", "Reference", "Tool"], n = 0;
      var bands = [["__recent", "Recently opened"], ["Essay", "Essays"],
                   ["Reference", "References"], ["Tool", "Tools"], ["", "Other"]];
      bands.forEach(function (pair) {
        var kind = pair[0];
        var band = hits.filter(function (r) {
          if (kind === "__recent") return recentSet[r.it.u];
          if (recentSet[r.it.u]) return false;          // already shown above
          return kind ? r.it.k === kind : order.indexOf(r.it.k) === -1;
        });
        if (!band.length) return;
        var head = el("li", "cmdk-group");
        head.setAttribute("role", "presentation");
        head.textContent = pair[1];
        results.appendChild(head);
        band.forEach(function (r) {
          var it = r.it;
          var li = el("li");
          li.setAttribute("role", "option");
          li.id = "cmdk-o" + n;
          li.setAttribute("aria-selected", n === 0 ? "true" : "false");
          if (n === 0) li.className = "on";
          n++;

          var a = el("a");
          a.setAttribute("href", it.u);

          var left = el("span");
          var t = el("span", "t");
          /* Nodes, never a string of HTML: the title is content the editor
             writes, so it is placed as text and only the matched run is
             wrapped. */
          markInto(t, it.t, term);
          left.appendChild(t);
          if (it.s) {
            var sub = el("span", "s");
            sub.appendChild(document.createTextNode(" \u2014 "));
            markInto(sub, it.s, term);
            left.appendChild(sub);
          }

          var right = el("span", "s");
          right.textContent = it.c ? it.c : it.d || "";

          a.appendChild(left);
          a.appendChild(right);
          li.appendChild(a);
          results.appendChild(li);
        });
      });
      items = [].slice.call(results.querySelectorAll("li[role=option]"));
      cur = 0;
      /* the combobox names its selection on every render, not only after
         an arrow key; an emptied list clears the stale reference */
      if (items.length) input.setAttribute("aria-activedescendant", items[0].id);
      else input.removeAttribute("aria-activedescendant");
    }

    /* Puts `text` into `host`, wrapping the first case-insensitive run of
       `needle` in a <mark>. Everything is a text node, so a title that
       contains an angle bracket stays a title. */
    function markInto(host, text, needle) {
      if (!needle) { host.appendChild(document.createTextNode(text)); return; }
      var i = text.toLowerCase().indexOf(needle);
      if (i < 0) { host.appendChild(document.createTextNode(text)); return; }
      host.appendChild(document.createTextNode(text.slice(0, i)));
      var m = document.createElement("mark");
      m.textContent = text.slice(i, i + needle.length);
      host.appendChild(m);
      host.appendChild(document.createTextNode(text.slice(i + needle.length)));
    }
    function el(tag, cls) {
      var n = document.createElement(tag);
      if (cls) n.className = cls;
      return n;
    }
    function move(d) {
      if (!items.length) return;
      items[cur].classList.remove("on");
      items[cur].setAttribute("aria-selected", "false");
      cur = (cur + d + items.length) % items.length;
      items[cur].classList.add("on");
      items[cur].setAttribute("aria-selected", "true");
      input.setAttribute("aria-activedescendant", items[cur].id);
      var a = items[cur], top = a.offsetTop, h = a.offsetHeight, box = results;
      if (top < box.scrollTop) box.scrollTop = top;
      else if (top + h > box.scrollTop + box.clientHeight) box.scrollTop = top + h - box.clientHeight;
    }
    /* What the reader opened last, so an empty box is a shortcut rather
       than an arbitrary first nine. Stored per browser, never sent
       anywhere, and the list falls back to the ordinary ranking if the
       browser refuses storage. */
    var RECENT = "portfolio.recent";
    function readRecent() {
      try { return JSON.parse(localStorage.getItem(RECENT) || "[]"); }
      catch (e) { return []; }
    }
    function noteRecent(u) {
      try {
        var r = readRecent().filter(function (x) { return x !== u; });
        r.unshift(u);
        localStorage.setItem(RECENT, JSON.stringify(r.slice(0, 5)));
      } catch (e) {}
    }
    results.addEventListener("click", function (e) {
      var a = e.target.closest("a[href]");
      if (a) noteRecent(a.getAttribute("href"));
    });

    /* A native dialog: showModal() traps focus, Escape closes it, and focus
       goes back to whatever opened it, all without a line here. The page
       behind it is inert while it is open, and CSS stops the scroll. */
    function open() {
      if (pal.open) return;
      pal.showModal();
      input.setAttribute("aria-expanded", "true");
      input.value = "";
      render();
      input.focus();
    }
    function close() { if (pal.open) pal.close(); }
    pal.addEventListener("close", function () { input.setAttribute("aria-expanded", "false"); });
    if (openBtn) openBtn.addEventListener("click", open);
    input.addEventListener("input", render);
    /* a click on the backdrop reaches the dialog element itself */
    pal.addEventListener("mousedown", function (e) { if (e.target === pal) close(); });
    pal.addEventListener("keydown", function (e) {
      if (e.key === "ArrowDown") { e.preventDefault(); move(1); }
      else if (e.key === "ArrowUp") { e.preventDefault(); move(-1); }
      else if (e.key === "Enter") {
        if (items.length) { e.preventDefault(); items[cur].querySelector("a").click(); }
      } else if (e.key === "Tab") {
        /* The dialog is modal, so focus stays inside it. Tab is given the
           useful meaning instead of none: it moves the selection. */
        e.preventDefault();
        move(e.shiftKey ? -1 : 1);
      }
    });
    results.addEventListener("mousemove", function (e) {
      var li = e.target.closest("li[role=option]");
      if (!li || !items.length) return;
      var n = items.indexOf(li);
      if (n > -1 && n !== cur) { move(n - cur); }
    });
    document.addEventListener("keydown", function (e) {
      var tag = (e.target.tagName || "").toLowerCase();
      var typing = tag === "input" || tag === "textarea" || e.target.isContentEditable;
      if ((e.key === "k" || e.key === "K") && (e.metaKey || e.ctrlKey)) {
        e.preventDefault(); pal.open ? close() : open();
      } else if (typing || pal.open || !singlesOn()) {
        /* single-key routes only: the modified Cmd/Ctrl+K above stays on */
      } else if (e.key === "/") {
        e.preventDefault(); open();
      } else if (e.key === "?") {
        e.preventDefault(); keys(true);
      } else if (e.key === "g" || e.key === "G") {
        /* g then a letter: the two-stroke jump every reader of a long site
           already knows from mail clients and code hosts. */
        goArmed = Date.now();
      } else if (!typing && !pal.open && goArmed && Date.now() - goArmed < 1200) {
        var to = { h: "index.html", r: "research.html", c: "coursework.html",
                   t: "tools.html", l: "library.html", a: "about.html" }[e.key.toLowerCase()];
        goArmed = 0;
        if (to) { e.preventDefault(); location.href = to; }
      }
    });
  }

  /* --------------------------------------------- the shortcuts sheet --
     The header already advertises "/" . Everything else was undiscoverable,
     which is the same as absent. */
  var goArmed = 0;
  /* The sheet is a native dialog: the modal trap, Escape and the return of
     focus are the browser's, and the Close button is a method="dialog"
     form submit, so closing needs no script at all. */
  function keys(on) {
    var sheet = document.getElementById("keysheet");
    if (!sheet) return;
    if (on) {
      if (!sheet.open) sheet.showModal();
      var c = sheet.querySelector(".close");
      if (c) c.focus();
    } else if (sheet.open) {
      sheet.close();
    }
  }
  (function () {
    var sheet = document.getElementById("keysheet");
    if (!sheet) return;
    sheet.addEventListener("click", function (e) { if (e.target === sheet) keys(false); });
    var opener = document.getElementById("keysbtn");
    if (opener) opener.addEventListener("click", function () { keys(true); });
    /* Single-key shortcuts can be turned off, for speech input and for
       anyone whose stray key press keeps opening things (WCAG 2.1.4).
       The choice stays in this browser, like the theme. */
    var toggle = document.getElementById("keysingles");
    if (toggle) {
      toggle.checked = singlesOn();
      toggle.addEventListener("change", function () {
        try { localStorage.setItem(SINGLES, toggle.checked ? "on" : "off"); } catch (e) {}
      });
    }
  })();

  /* --------------------------------------- grouped library lists --
     The library is split by what asked for the work, so the filter has
     to walk several lists and hide a whole group when nothing in it
     survives. Without this a filter leaves empty headers behind. */
  (function () {
    var groups = [].slice.call(document.querySelectorAll(".lgroup"));
    if (!groups.length) return;
    var qq = document.getElementById("q"),
        chipsEl = document.getElementById("chips"),
        surfEl = document.getElementById("chips-surface"),
        noteEl = document.getElementById("resultnote"),
        none = document.getElementById("noresults"),
        f = "all", fs = "all", total = 0;
    var sets = groups.map(function (g) {
      /* the head row and the subtotal are the statement's furniture, not
         pieces: never counted, and shown only while the list is whole */
      var r = [].slice.call(g.querySelectorAll("ol.index > li:not(.sr-head):not(.sr-sub)"));
      total += r.length;
      return { g: g, rows: r };
    });
    /* The standing readout in the hero. The filters already walk every row,
       so the shares are summed on the pass that is happening anyway rather
       than on a pass of their own; nothing is scheduled and nothing runs once
       the pointer stops, so the page still requests no frame while idle. The
       totals rendered by the build are the resting state and the denominator,
       which is what a reader with scripts off keeps. */
    var denomEl = document.querySelector(".denom");
    var TOT = {}, cell = {}, ofCell = {};
    if (denomEl) {
      ["n", "w", "f", "t"].forEach(function (k) {
        cell[k] = denomEl.querySelector('[data-d="' + k + '"]');
        ofCell[k] = denomEl.querySelector('[data-of="' + k + '"]');
        TOT[k] = cell[k] ? +String(cell[k].textContent).replace(/[^0-9]/g, "") : 0;
      });
    }
    var denomNote = denomEl && denomEl.querySelector(".denom-n");
    function num(li, a) { return +(li.getAttribute(a) || 0) || 0; }
    function readout(vis, whole) {
      var sum = { n: vis.length, w: 0, f: 0, t: 0 };
      vis.forEach(function (li) {
        sum.w += num(li, "data-words");
        sum.f += num(li, "data-figs");
        sum.t += num(li, "data-tabs");
      });
      if (!denomEl) return sum;
      ["n", "w", "f", "t"].forEach(function (k) {
        if (cell[k]) cell[k].textContent = sum[k].toLocaleString("en-CA");
        if (ofCell[k]) ofCell[k].textContent = whole ? "" : " of " + TOT[k].toLocaleString("en-CA");
      });
      if (denomNote) {
        denomNote.textContent = whole
          ? denomNote.getAttribute("data-rest")
          : (TOT.w ? (sum.w / TOT.w * 100).toFixed(1) + "% of the measured words" : "");
      }
      return sum;
    }

    function run() {
      var term = (qq && qq.value || "").trim().toLowerCase(), shown = 0, vis = [];
      sets.forEach(function (s) {
        var seen = 0;
        s.rows.forEach(function (li) {
          var ok = (f === "all" || li.getAttribute("data-kind") === f) &&
                   (fs === "all" || li.getAttribute("data-surface") === fs) &&
                   (!term || (li.getAttribute("data-search") || "").indexOf(term) > -1);
          li.hidden = !ok; if (ok) { seen++; vis.push(li); }
        });
        s.g.hidden = seen === 0; shown += seen;
        var whole = f === "all" && fs === "all" && !term;
        [].forEach.call(s.g.querySelectorAll(".sr-head,.sr-sub"), function (el) { el.hidden = !whole; });
      });
      var everything = f === "all" && fs === "all" && !term;
      var sum = readout(vis, everything);
      if (noteEl) {
        /* one live region for the whole control, so a filter is announced
           once and carries its own denominator rather than twice. The words
           clause is added only where the hero renders the totals to be a
           denominator; without it the line reads as it always did. */
        var whole = TOT.w ? ", " + TOT.w.toLocaleString("en-CA") + " words." : ".";
        var part = TOT.w ? ", " + sum.w.toLocaleString("en-CA") + " of " +
                           TOT.w.toLocaleString("en-CA") + " words." : ".";
        noteEl.textContent = shown === total
          ? "Showing all " + total + " pieces" + whole
          : shown === 0
            ? "Nothing matches" + (term ? ' "' + qq.value.trim() + '"' : " that filter") + "."
            : "Showing " + shown + " of " + total + " pieces" +
              (term ? ' matching "' + qq.value.trim() + '"' : "") + part;
      }
      if (none) none.hidden = shown !== 0;
    }
    if (qq) qq.addEventListener("input", run);
    function chipGroup(box, set) {
      if (!box) return;
      box.addEventListener("click", function (e) {
        var b = e.target.closest(".chip"); if (!b) return;
        set(b.getAttribute("data-f"));
        [].slice.call(box.querySelectorAll(".chip")).forEach(function (c) {
          c.setAttribute("aria-pressed", c === b ? "true" : "false");
        });
        run();
      });
    }
    chipGroup(chipsEl, function (v) { f = v; });
    chipGroup(surfEl, function (v) { fs = v; });

    /* A tag that looks like a filter should behave like one. Clicking one
       puts it in the search box, which is the control the reader already
       understands, rather than inventing a second filtering state. */
    groups.forEach(function (g) {
      g.addEventListener("click", function (e) {
        var tag = e.target.closest(".tag");
        if (!tag || !qq) return;
        e.preventDefault();
        var word = tag.textContent.trim();
        qq.value = (qq.value.trim().toLowerCase() === word.toLowerCase()) ? "" : word;
        run();
        qq.focus();
        qq.setSelectionRange(qq.value.length, qq.value.length);
      });
    });

    /* j and k walk the visible rows, matching the g-then-letter vocabulary
       the rest of the site uses. Enter opens whichever row is marked. */
    var here = -1;
    document.addEventListener("keydown", function (e) {
      var tag = (e.target.tagName || "").toLowerCase();
      if (tag === "input" || tag === "textarea" || e.target.isContentEditable) return;
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      if (!singlesOn()) return;
      var pal = document.getElementById("cmdk");
      if (pal && pal.open) return;
      var vis = [];
      sets.forEach(function (s) {
        s.rows.forEach(function (li) { if (!li.hidden) vis.push(li); });
      });
      if (!vis.length) return;
      if (e.key === "j" || e.key === "k") {
        e.preventDefault();
        if (here > -1 && vis[here]) vis[here].classList.remove("cursor");
        here = e.key === "j" ? Math.min(vis.length - 1, here + 1) : Math.max(0, here - 1);
        var li = vis[here];
        li.classList.add("cursor");
        var a = li.querySelector("a"); if (a) a.focus({ preventScroll: true });
        li.scrollIntoView({ block: "center", behavior: reduced ? "auto" : "smooth" });
      }
    });

    /* Reordering. The published order is a grouping, which is the right
       default and the wrong one for "what is the longest thing here".
       Sorting moves the rows inside their own group rather than across
       groups, so the split the page is built on survives the sort. */
    var sortEl = document.getElementById("sort");
    if (sortEl) {
      var original = sets.map(function (s) { return s.rows.slice(); });
      sortEl.addEventListener("change", function () {
        var mode = sortEl.value;
        sets.forEach(function (s, i) {
          var list = s.g.querySelector("ol.index");
          if (!list) return;
          var rows = original[i].slice();
          var n = function (li, a) { return +(li.getAttribute(a) || 0); };
          if (mode === "long")  rows.sort(function (a, b) { return n(b,"data-words") - n(a,"data-words"); });
          if (mode === "short") rows.sort(function (a, b) { return n(a,"data-words") - n(b,"data-words"); });
          if (mode === "figs")  rows.sort(function (a, b) { return n(b,"data-figs") - n(a,"data-figs"); });
          if (mode === "az")    rows.sort(function (a, b) {
            return (a.getAttribute("data-title") || "").localeCompare(b.getAttribute("data-title") || "");
          });
          var frag = document.createDocumentFragment();
          rows.forEach(function (li) { frag.appendChild(li); });
          list.appendChild(frag);
          /* a reordered list is no longer the statement: its head and its
             subtotal step aside, and come back with the published order */
          var head = list.querySelector(".sr-head"), sub = list.querySelector(".sr-sub");
          if (mode === "default") {
            if (head) list.insertBefore(head, list.firstChild);
            if (sub) list.appendChild(sub);
          }
          [head, sub].forEach(function (el) { if (el) el.hidden = mode !== "default"; });
          /* the leading numeral is a position in the list, so it is
             renumbered rather than travelling with its row */
          rows.forEach(function (li, k) {
            var num = li.querySelector(".num");
            if (num) num.textContent = (k + 1 < 10 ? "0" : "") + (k + 1);
          });
        });
      });
    }
  })();

  /* -------------------------------------------- the corpus readout --
     Every document in the drawing is a link carrying its own numbers.
     Pointing at one, or tabbing to it, fills the rail beside the figure
     and shows its share of the whole. */
  (function () {
    var fig = document.querySelector(".corpusfig");
    var box = document.getElementById("corpusread");
    if (!fig || !box) return;
    var rest = box.querySelector(".cf-rest"),
        out  = box.querySelector(".cf-out"),
        name = box.querySelector(".cf-name"),
        meta = box.querySelector(".cf-meta"),
        bar  = box.querySelector(".cf-bar i"),
        share = box.querySelector(".cf-share");
    var rows = [].slice.call(fig.querySelectorAll(".cf-row"));
    if (!rows.length) return;
    var widest = 0, total = 0;
    rows.forEach(function (r) {
      var w = +(r.getAttribute("data-w") || 0);
      total += w; if (w > widest) widest = w;
    });
    var hold = null;
    function show(r) {
      clearTimeout(hold);
      var w = +(r.getAttribute("data-w") || 0);
      var mins = +(r.getAttribute("data-m") || 0);
      var f = +(r.getAttribute("data-f") || 0), t = +(r.getAttribute("data-b") || 0);
      name.textContent = r.getAttribute("data-t") || "";
      var bits = [w.toLocaleString("en-CA") + " words"];
      if (mins) bits.push(mins + " min");
      if (f) bits.push(f + (f === 1 ? " figure" : " figures"));
      if (t) bits.push(t + (t === 1 ? " table" : " tables"));
      meta.textContent = bits.join("  ·  ");
      share.textContent = r.getAttribute("data-k") + "  ·  " + r.getAttribute("data-c") +
        "  ·  " + (w / total * 100).toFixed(1) + "% of the words drawn here";
      rest.hidden = true; out.hidden = false;
      /* Set directly rather than inside requestAnimationFrame: rAF does not
         run in a background tab, and a proportion bar that never arrives is
         worse than one that arrives without its transition. */
      if (bar) bar.style.width = (w / widest * 100).toFixed(1) + "%";
    }
    function clear() {
      /* a short hold, so crossing a gap between two rows does not make
         the rail flicker back to its resting state */
      hold = setTimeout(function () {
        out.hidden = true; rest.hidden = false;
        if (bar) bar.style.width = "0";
      }, 260);
    }
    rows.forEach(function (r) {
      var lift = function (on) {
        r.classList.toggle("cf-on", on);
        fig.classList.toggle("cf-lit", !!fig.querySelector(".cf-on"));
      };
      r.addEventListener("mouseenter", function () { lift(true); show(r); });
      r.addEventListener("focus", function () { lift(true); show(r); });
      r.addEventListener("mouseleave", function () { lift(false); clear(); });
      r.addEventListener("blur", function () { lift(false); clear(); });
    });
    function echoLens(v) {
      rows.forEach(function (r) {
        var roles = (r.getAttribute("data-roles") || "").split(/\s+/).filter(Boolean);
        var on = !v || v === "all" || roles.indexOf(v) >= 0;
        r.classList.toggle("cf-dim", !on);
        r.classList.toggle("cf-lit", on && v && v !== "all");
      });
    }
    echoLens(document.documentElement.getAttribute("data-lens") || "all");
    document.addEventListener("lenschange", function (e) { echoLens(e.detail); });
  })();

  /* --------------------------------------------- linkable sections --
     Every band on these pages is worth pointing someone at. The heading
     gets an anchor that appears on hover or focus, gives the section an id
     if the build did not, and copies the address rather than only moving
     to it. */
  (function () {
    var heads = [].slice.call(document.querySelectorAll(".band .sechead h2, .hero .sechead h2"));
    if (!heads.length) return;
    /* one polite live region for the copy confirmations, because the CSS
       pseudo-content the anchor flashes is not reliably announced */
    var live = document.createElement("span");
    live.className = "sr";
    live.setAttribute("aria-live", "polite");
    document.body.appendChild(live);
    heads.forEach(function (h) {
      var sec = h.closest("section");
      if (!sec) return;
      if (!sec.id) {
        sec.id = (h.textContent || "section").toLowerCase()
          .replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 40);
      }
      var a = document.createElement("a");
      a.className = "anchor";
      a.href = "#" + sec.id;
      a.setAttribute("aria-label", "Link to this section: " + (h.textContent || "").trim());
      a.innerHTML = "&#167;";
      a.addEventListener("click", function () {
        /* the link navigates as a link promises to; the copy is the extra,
           and it is announced rather than only flashed */
        if (!navigator.clipboard) return;
        var url = location.href.split("#")[0] + "#" + sec.id;
        navigator.clipboard.writeText(url).then(function () {
          a.classList.add("copied");
          live.textContent = "";
          setTimeout(function () { live.textContent = "Link copied"; }, 30);
          setTimeout(function () { a.classList.remove("copied"); }, 1400);
        }, function () {});
      });
      h.appendChild(a);
    });
  })();

  /* ------------------------------------ a title keeps its place --
     When a link opens a piece, the title on this page is named just before
     the page is swapped out, and the piece's own title carries the same name,
     so the browser moves one into the other. On the way back the title that
     was pressed takes the name again, if it is on the screen, and the piece's
     title returns to it. A converted note loads this file too and its own title
     carries the name already, so nothing is named there. Browsers without
     cross-page transitions never fire the events, and a reader who asked for
     less motion gets no transition at all. */
  (function () {
    var last = null;
    addEventListener("click", function (e) { last = e.target.closest && e.target.closest("a[href]"); }, true);
    /* the drawing of a piece goes with it: the plate here and the one in the
       head of the piece are the same drawing (build/heads.py), so it moves to
       its new place. Only where it is on the screen, and only to a head that
       will be: a link to a section leaves it here. */
    function carry(e, url) {
      var file = (url || "").split("?")[0].split("/").pop();
      if (!/^[\w-]+\.html$/.test(file)) return;
      var fig = document.querySelector('[data-plate="' + file.slice(0, -5) + '"]'), art = fig && (fig.querySelector(".pl-art") || fig);
      var box = art && art.getBoundingClientRect();
      if (!box || box.bottom <= 0 || box.top >= innerHeight) return;
      art.style.viewTransitionName = "piece-plate";
      e.viewTransition.finished.then(function () { art.style.viewTransitionName = ""; }, function () { art.style.viewTransitionName = ""; });
    }
    addEventListener("pageswap", function (e) {
      var act = e.activation;
      if (!e.viewTransition || reduced || document.getElementById("__title") || !act || act.navigationType === "traverse" || !act.entry) return;
      carry(e, act.entry.url);
    });
    addEventListener("pagereveal", function (e) {
      var act = window.navigation && navigation.activation;
      if (!e.viewTransition || reduced || document.getElementById("__title") || !act || act.navigationType !== "traverse" || !act.from) return;
      carry(e, (act.from.url || "").split("#")[0]);
    });
    addEventListener("pageswap", function (e) {
      if (!e.viewTransition || !last || reduced || document.getElementById("__title")) return;
      var row = last.querySelector(".sx-t,.rp-t") || (last.closest("h3,.res,.item,.priority-title,.support-title-card") && last);
      if (!row || row.getBoundingClientRect().bottom < 0) return;
      row.style.viewTransitionName = "piece-title";
      e.viewTransition.finished.then(function () { row.style.viewTransitionName = ""; }, function () {});
    });
    addEventListener("pagereveal", function (e) {
      if (!e.viewTransition || reduced || document.getElementById("__title")) return;
      var act = window.navigation && navigation.activation;
      if (!act || act.navigationType !== "traverse" || !act.from || !act.from.url) return;
      var file = act.from.url.split(/[?#]/)[0].split("/").pop();
      if (!file) return;
      var links = document.querySelectorAll('a[href^="' + file + '"]'), row = null;
      for (var i = 0; i < links.length && !row; i++) {
        var a = links[i], t = a.querySelector(".sx-t,.rp-t") || (a.closest("h3,.res,.item,.priority-title,.support-title-card") && a);
        var box = t && t.getBoundingClientRect();
        if (box && box.width && box.bottom > 0 && box.top < innerHeight) row = t;
      }
      if (!row) return;
      row.style.viewTransitionName = "piece-title";
      e.viewTransition.finished.then(function () { row.style.viewTransitionName = ""; }, function () {});
    });
  })();

  /* ------------------------------------------------ back to the top --
     Only on pages long enough to need it, and only once the reader has
     gone far enough that the header is out of reach. */
  (function () {
    if (document.documentElement.scrollHeight < 3400) return;
    if (document.querySelector(".docbar")) return;   // documents carry their own
    var b = document.createElement("button");
    var foot = document.querySelector("footer.site .fine");
    b.className = "totop"; b.type = "button";
    b.innerHTML = '<span aria-hidden="true">&#8593;</span> Top';
    b.setAttribute("aria-label", "Back to the top of the page");
    b.addEventListener("click", function () {
      window.scrollTo({ top: 0, behavior: reduced ? "auto" : "smooth" });
      var skip = document.querySelector("h1");
      if (skip) { skip.setAttribute("tabindex", "-1"); skip.focus({ preventScroll: true }); }
    });
    document.body.appendChild(b);
    function run() {
      /* and never over the last line of the footer, which has its own links */
      var on = (window.scrollY || document.documentElement.scrollTop) > 900 && !(foot && foot.getBoundingClientRect().top < innerHeight);
      return function () { b.classList.toggle("on", on); };
    }
    window.hand.beside(run);
    run()();
  })();

})();

  /* --------------------------------------- a number you can open --
     Every counted number on a generated page is a <data> element carrying
     its raw value, the id of the definition it was counted under and, when
     it belongs to one piece, that piece. Pointing at it or pressing it
     opens the definition, the file it was measured from, the script and
     the record. The data is the build's, printed into #defs; the text is
     the colophon's; the dialog is the browser's. With scripts off the
     number is plain text and the colophon holds the definitions. */
  (function () {
    var box = document.getElementById("defs"), dlg = document.getElementById("prov");
    if (!box || !dlg || !dlg.showModal) return;
    var D; try { D = JSON.parse(box.textContent); } catch (e) { return; }
    var nums = [].slice.call(document.querySelectorAll("data.m"));
    if (!nums.length) return;
    var kEl = document.getElementById("prov-k"), hEl = document.getElementById("prov-h"),
        defEl = document.getElementById("prov-def"), srcEl = document.getElementById("prov-src"),
        lnEl = document.getElementById("prov-links");
    var openedNum = null;
    function fmt(v) { var x = Number(v); return isFinite(x) ? x.toLocaleString("en-CA") : String(v); }
    function a(href, text) { var l = document.createElement("a"); l.href = href; l.textContent = text; return l; }
    function open(el) {
      openedNum = el;
      var kind = el.getAttribute("data-m"), of = el.getAttribute("data-of"), val = el.getAttribute("value");
      var def = D.defs[kind]; if (!def) return;
      var piece = of && D.pieces[of];
      kEl.textContent = def.t;
      hEl.textContent = fmt(val) + (kind === "mins" ? " minutes" : " " + def.t.toLowerCase());
      defEl.textContent = def.d;
      srcEl.textContent = "";
      lnEl.textContent = "";
      var meas = D.meas;
      if (piece) {
        srcEl.appendChild(document.createTextNode("Measured from "));
        srcEl.appendChild(a(piece.u, piece.t));
        srcEl.appendChild(document.createTextNode(" in a headless browser by " + meas.tool + ", and held in " + meas.record + " (digest " + meas.digest + ")" +
          (kind === "mins" ? ", then divided by the rate the definition states." : ".")));
      } else if (kind === "pieces") {
        srcEl.textContent = "Counted from content/pieces.json: " + fmt(val) + " listed entries, each with a file behind it, checked on every build.";
      } else {
        srcEl.textContent = "The sum over the " + meas.pieces + " listed pieces of what " + meas.tool + " measured for each, held in " + meas.record + " (digest " + meas.digest + "); the " + meas.transcripts + " transcripts are measured there too but not summed here.";
      }
        lnEl.appendChild(a("colophon.html#def-" + kind, "The definition on the colophon"));
      lnEl.appendChild(document.createTextNode(" · "));
      lnEl.appendChild(a(meas.record, "The record"));
      lnEl.appendChild(document.createTextNode(" · "));
      lnEl.appendChild(a(meas.tool, "The script"));
      var reBtn = document.getElementById("prov-reperform"), reOut = document.getElementById("prov-re");
      var canRe = !!(el.closest && el.closest("#statement tr.total") &&
        document.querySelector("#statement tr.sub data.m"));
      if (reBtn) reBtn.hidden = !canRe;
      if (reOut) { reOut.textContent = ""; }
      [].forEach.call(document.querySelectorAll("#statement .ticked"), function (n) { n.classList.remove("ticked"); });
      dlg.showModal();
    }
    function reperform(kind, printed) {
      var rows = [].slice.call(document.querySelectorAll("#statement tr.sub"));
      if (!rows.length) return;
      var sum = 0, n = 0, addends = [];
      rows.forEach(function (row) {
        var cell = row.querySelector('data.m[data-m="' + kind + '"]');
        if (!cell) return;
        var v = Number(cell.getAttribute("value"));
        if (!isFinite(v)) return;
        sum += v; n++;
        addends.push(fmt(v));
        cell.classList.add("ticked");
        if (cell.parentNode) cell.parentNode.classList.add("ticked");
      });
      var tot = document.querySelector('#statement tr.total data.m[data-m="' + kind + '"]');
      if (tot) {
        tot.classList.add("ticked");
        if (tot.parentNode) tot.parentNode.classList.add("ticked");
      }
      var out = document.getElementById("prov-re");
      if (!out) return;
      var arith = addends.join(" + ") + " = " + fmt(sum);
      if (n && Math.abs(sum - Number(printed)) < 1e-6) {
        out.textContent = arith + ". Footed: the printed total agrees.";
      } else {
        out.textContent = "Exception: " + arith + ", and the printed total is " + fmt(printed) + ".";
      }
    }
    /* the totals join the Tab order; a number inside a row opens with a
       pointer only, so a keyboard reader is not made to stop at every figure
       of every row (the home page would gain over a hundred stops), and what
       its dialog would add is the row's own link and the definition the
       colophon lists */
    nums.forEach(function (el) {
      var total = !el.hasAttribute("data-of");
      el.setAttribute("title", "What was counted, and where");
      el.addEventListener("click", function (e) { e.preventDefault(); e.stopPropagation(); open(el); });
      if (!total) return;
      el.setAttribute("tabindex", "0");
      el.setAttribute("role", "button");
      el.setAttribute("aria-haspopup", "dialog");
      el.addEventListener("keydown", function (e) {
        if (e.key === "Enter" || e.key === " ") { e.preventDefault(); open(el); }
      });
    });
    var reBtn = document.getElementById("prov-reperform");
    if (reBtn) reBtn.addEventListener("click", function (e) {
      e.preventDefault(); e.stopPropagation();
      var k = openedNum ? openedNum.getAttribute("data-m") : "words";
      var printed = openedNum ? openedNum.getAttribute("value") : null;
      if (printed == null) {
        var tot = document.querySelector('#statement tr.total data.m[data-m="' + k + '"]');
        printed = tot ? tot.getAttribute("value") : "0";
      }
      reperform(k, printed);
    });
  })();

  /* --------------------------------------------- the atlas, in miniature
     The same sphere the atlas page draws, at a size where it is a picture
     rather than an instrument: no labels, no hit testing, no second copy of
     the headings. Only the positions and the encoding travel, two decimals
     each, because that is all a small radius can show.

     Mark area follows the apportioned word weight, as it does on the atlas,
     and the sphere idles at zero frames, as the atlas does. The two used
     to disagree: the atlas said in its first wall label that size carries
     level, and the home page drew all 1,247 marks the same size directly
     underneath a paragraph making the same claim. The ratios below are the
     atlas's own (atlas.js:448, `0.75 + (4 - level) * 0.3`), scaled so that
     an ordinary third-level heading lands on the 0.7px radius this teaser
     already used and nothing else has to move. */
  /* The lens. The roles are plain links to their exhibits, so they work with
     no script; this remembers the one chosen, writes it into the address
     without a history entry, and tells the sphere. A ?lens= in the address
     chooses on arrival and stays at the top of the page, so an application
     can link to the site as its reader should see it. */
  (function () {
    var box = document.getElementById("lens");
    if (!box) return;
    var rows = [].slice.call(box.querySelectorAll("a[data-role]"));
    var back = document.getElementById("lens-all");
    function validLens(v) {
      for (var i = 0; i < rows.length; i++) if (rows[i].getAttribute("data-role") === v) return v;
      return "all";
    }
    function show(v) {
      box.setAttribute("data-current", v);
      rows.forEach(function (a) {
        if (a.getAttribute("data-role") === v) a.setAttribute("aria-current", "true"); else a.removeAttribute("aria-current");
      });
      if (back) back.hidden = v === "all";
      document.documentElement.setAttribute("data-lens", v);
      try { sessionStorage.setItem("lens", v); } catch (e) {}
    }
    function choose(v) {
      show(v);
      window.__atlasUrl.write({ lens: v });
      document.dispatchEvent(new CustomEvent("lenschange", { detail: v }));
    }
    var first = "all";
    try {
      first = validLens(new URLSearchParams(location.search).get("lens") || sessionStorage.getItem("lens"));
    } catch (e) {}
    show(first);
    box.__choose = function (v) { choose(validLens(v)); };
    rows.forEach(function (a) { a.addEventListener("click", function () { choose(a.getAttribute("data-role")); }); });
    if (back) back.addEventListener("click", function () { choose("all"); rows[0].focus({ preventScroll: true }); });
  })();

  /* The hire brief on selected.html. One brief per lens is written into the
     page and only Everything shows without a script; a ?lens= naming a role
     shows that role's brief instead. If the role declares a review order, the
     cards in each console are set in that order and renumbered by their new
     position. Runs on arrival and again when the role strip switches the
     role; the cards are always sorted from their written order. Nothing
     animates. */
  (function () {
    var briefs = document.querySelectorAll(".hirebrief[data-lens]");
    if (!briefs.length) return;
    var order = {};
    try { order = JSON.parse((document.getElementById("review-order") || {}).textContent || "{}"); } catch (e) {}
    var decks = [].map.call(document.querySelectorAll(".primary-grid, .support-grid"), function (grid) {
      var cards = [].slice.call(grid.querySelectorAll(":scope > article[data-piece]"));
      return { grid: grid, cards: cards,
               nums: cards.map(function (c) { var n = c.querySelector(".num"); return n ? n.textContent : ""; }) };
    });
    function apply(q) {
      var hit = null, all = null;
      for (var i = 0; i < briefs.length; i++) {
        if (briefs[i].getAttribute("data-lens") === q) hit = briefs[i];
        if (briefs[i].getAttribute("data-lens") === "all") all = briefs[i];
      }
      hit = hit || all;
      if (!hit) return;
      for (var j = 0; j < briefs.length; j++) briefs[j].hidden = briefs[j] !== hit;
      var want = Object.prototype.hasOwnProperty.call(order, q) ? (order[q] || []) : [];
      decks.forEach(function (d) {
        var rank = function (c) { var k = want.indexOf(c.getAttribute("data-piece")); return k < 0 ? want.length : k; };
        var sorted = d.cards.map(function (c, k) { return [c, k]; })
          .sort(function (a, b) { return (rank(a[0]) - rank(b[0])) || (a[1] - b[1]); });
        for (var m = 0; m < sorted.length; m++) {
          var card = sorted[m][0];
          d.grid.appendChild(card);
          var num = card.querySelector(".num");
          if (num && d.nums[m]) num.textContent = d.nums[m];
        }
      });
    }
    var q = null;
    try {
      q = new URLSearchParams(location.search).get("lens") || sessionStorage.getItem("lens");
      if (q && q !== "all" && !document.querySelector('.hirebrief[data-lens="' + q.replace(/"/g, "") + '"]')) q = "all";
    } catch (e) {}
    if (q && q !== "all") apply(q);
    document.addEventListener("lenschange", function (e) { apply(e.detail || "all"); });
  })();

  /* Single shared URL composer (hrefFor) & continuous Passage navigation.
     - Canonical role allowlist prevents persist() from dropping a carried role
       on standalone article pages that omit #lens-roles / #ctx-roles / radios.
     - Always composes relative paths (index.html, atlas.html, resume.html, etc.)
       so deployments work identically at root / and any subpath /sub/.
     - Preserves exact fragments verbatim (all 53 trailing-hyphen fragments and
       259 digit-first IDs, resolved via getElementById, never querySelector). */
  (function () {
    var KEEP = /^(index|atlas|library|resume|about|selected|colophon)\.html$/;
    var PIECE = ".exhibit a, .bcn-set a, #statement tr[data-piece] th a, .hb-first a, a[href='resume.html']";
    var ROLES_CANON = { tax: "Tax", audit: "Audit", fpa: "FP&A", data: "Data" };
    function declared() {
      var roles = {};
      try {
        var raw = (document.getElementById("lens-roles") || document.getElementById("ctx-roles") || {}).textContent;
        if (raw) roles = JSON.parse(raw);
      } catch (e) {}
      return roles;
    }
    function validLens(v) {
      if (!v || v === "all") return "all";
      if (Object.prototype.hasOwnProperty.call(declared(), v)) return v;
      if (Object.prototype.hasOwnProperty.call(ROLES_CANON, v)) return v;
      return "all";
    }
    function lensNow() {
      var box = document.getElementById("lens");
      if (box) {
        if (box.hasAttribute("data-current")) return validLens(box.getAttribute("data-current"));
      }
      var brief = document.querySelector(".hirebrief:not([hidden])");
      if (brief && brief.getAttribute("data-lens")) return validLens(brief.getAttribute("data-lens"));
      try {
        var q = new URLSearchParams(location.search).get("lens");
        if (q) return validLens(q);
        return validLens(sessionStorage.getItem("lens") || "all");
      } catch (e) { return "all"; }
    }
    function orientNow() {
      var host = document.getElementById("atlasmini") || document.getElementById("acanvas");
      var yaw = host && host.getAttribute("data-yaw");
      var pitch = host && host.getAttribute("data-pitch");
      var zoom = host && host.getAttribute("data-zoom");
      var view = host && host.getAttribute("data-view");
      try {
        if (!yaw) yaw = sessionStorage.getItem("sphere.yaw");
        if (!pitch) pitch = sessionStorage.getItem("sphere.pitch");
        if (!zoom) zoom = sessionStorage.getItem("sphere.zoom");
        if (!view) view = sessionStorage.getItem("atlas.view");
      } catch (e) {}
      return { yaw: yaw, pitch: pitch, zoom: zoom, view: view };
    }
    /* Single canonical URL composer: target is a relative href (with optional
       query and exact #fragment); state may specify lens, yaw, pitch, zoom,
       view, mark, owner, doc, sel, own, sample, compare. Never writes / paths. */
    function hrefFor(target, state) {
      var raw = String(target || "index.html");
      if (/^(mailto:|tel:|javascript:|#)/i.test(raw)) return raw;
      var hashIdx = raw.indexOf("#");
      var frag = hashIdx >= 0 ? raw.slice(hashIdx) : "";
      var beforeHash = hashIdx >= 0 ? raw.slice(0, hashIdx) : raw;
      var url;
      try { url = new URL(beforeHash, location.href); } catch (e) { return raw; }
      if (url.origin !== location.origin) return raw;
      var file = url.pathname.split("/").pop() || "index.html";
      var st = state || {};
      var lens = st.lens !== undefined ? validLens(st.lens) : lensNow();
      var U = window.__atlasUrl;
      U.apply(url.searchParams, { lens: lens });
      if (file === "atlas.html") {
        var patch = {};
        for (var k in st) if (Object.prototype.hasOwnProperty.call(st, k) && k !== "lens") patch[k] = st[k];
        if ("mark" in patch) { patch.sel = patch.mark; delete patch.mark; }
        if ("owner" in patch) { patch.own = patch.owner; delete patch.owner; }
        U.apply(url.searchParams, patch);
      } else {
        U.strip(url.searchParams);
      }
      return file + url.search + frag;
    }
    window.__hrefFor = hrefFor;

    function persist() {
      var v = lensNow(), o = orientNow();
      try {
        sessionStorage.setItem("lens", v && v !== "all" ? v : "all");
        if (o.yaw) sessionStorage.setItem("sphere.yaw", o.yaw);
        if (o.pitch) sessionStorage.setItem("sphere.pitch", o.pitch);
        if (o.zoom) sessionStorage.setItem("sphere.zoom", o.zoom);
      } catch (e) {}
      document.documentElement.setAttribute("data-lens", v);
      return { v: v, o: o };
    }
    function sameDocument(link) {
      var raw = link.getAttribute("href") || "";
      if (raw.charAt(0) === "#") return true;
      try {
        var url = new URL(link.href, location.href);
        return url.origin === location.origin && url.pathname === location.pathname && url.search === location.search;
      } catch (e) { return false; }
    }
    function carryAll() {
      var st = persist();
      document.querySelectorAll("a[href]").forEach(function (link) {
        if (link.hasAttribute("data-ctx") || link.hasAttribute("data-passage-fixed")) return;
        if (sameDocument(link)) return;
        var raw = link.getAttribute("href") || "";
        if (raw.charAt(0) === "/" || raw.indexOf("://") >= 0) return;
        var url;
        try { url = new URL(link.href, location.href); } catch (e) { return; }
        if (url.origin !== location.origin) return;
        var path = url.pathname.split("/").pop() || "index.html";
        if (!KEEP.test(path)) return;
        link.setAttribute("href", hrefFor(raw, {
          lens: st.v,
          yaw: path === "atlas.html" ? st.o.yaw : null,
          pitch: path === "atlas.html" ? st.o.pitch : null,
          zoom: path === "atlas.html" ? st.o.zoom : null,
          view: path === "atlas.html" ? st.o.view : null
        }));
      });
    }
    function carryPiece(event) {
      var link = event.target && event.target.closest && event.target.closest(PIECE);
      if (!link || sameDocument(link)) return;
      if (link.origin !== location.origin) return;
      var role = lensNow();
      if (!role || role === "all") return;
      var original = link.getAttribute("href");
      link.setAttribute("href", hrefFor(original, { lens: role }));
      setTimeout(function () { link.setAttribute("href", original); }, 0);
    }

    /* Safe exact fragment landing via getElementById (handles all 259
       digit-first IDs and all 53 trailing-hyphen IDs without querySelector).
       A reader who comes back or reloads has a place of their own, and the
       browser keeps it; one who follows an address on the same page is taken
       there by the browser. So the page is moved here only when it is first
       opened at an address, or when a drawer had to be opened to show it. */
    var came = performance.getEntriesByType && performance.getEntriesByType("navigation")[0];
    var returning = !!came && (came.type === "reload" || came.type === "back_forward");
    function resolveFragment(changed) {
      if (!location.hash || location.hash.length < 2) return;
      var id = location.hash.slice(1);
      try { id = decodeURIComponent(id); } catch (e) {}
      var target = document.getElementById(id);
      if (!target) return;
      var anc = target.parentElement, opened = false;
      while (anc) {
        if (anc.tagName === "DETAILS" && !anc.open) { anc.open = true; opened = true; }
        anc = anc.parentElement;
      }
      if (changed ? !opened : returning) return;
      try { target.scrollIntoView({ behavior: "auto", block: "start" }); } catch (e) {}
    }

    /* Calm Passage return-journey strip on destination pieces opened from Atlas */
    function mountPassageReturn() {
      var pageFile = (location.pathname.split("/").pop() || "index.html");
      if (pageFile === "atlas.html" || pageFile === "index.html") return;
      var raw = null;
      try { raw = sessionStorage.getItem("atlas.return"); } catch (e) {}
      if (!raw) return;
      var ret;
      try { ret = JSON.parse(raw); } catch (e) { return; }
      if (!ret || !ret.docUrl) return;
      var destFile = String(ret.docUrl).split("#")[0].split("?")[0].split("/").pop();
      if (destFile && destFile !== pageFile) return;
      if (document.getElementById("passage-return")) return;
      var activeRole = lensNow();
      var U = window.__atlasUrl;
      var backHref = hrefFor("atlas.html", U.fromReturn(ret, activeRole));
      var nav = document.createElement("nav");
      nav.id = "passage-return";
      nav.className = "passage-ret";
      nav.setAttribute("aria-label", "Return to Atlas mark");
      var info = document.createElement("span");
      info.className = "passage-ret-info";
      info.textContent = U.label(ret, activeRole);
      var acts = document.createElement("span");
      acts.className = "passage-ret-acts";
      var backA = document.createElement("a");
      backA.className = "passage-ret-link";
      backA.setAttribute("data-passage-fixed", "1");
      backA.href = backHref;
      backA.textContent = "\u2190 Return to exact Atlas mark";
      var dismiss = document.createElement("button");
      dismiss.type = "button";
      dismiss.className = "passage-ret-x";
      dismiss.setAttribute("aria-label", "Dismiss Atlas return bar");
      dismiss.textContent = "\u00d7";
      dismiss.addEventListener("click", function () {
        try { sessionStorage.removeItem("atlas.return"); } catch (e) {}
        nav.remove();
      });
      acts.appendChild(backA);
      acts.appendChild(dismiss);
      nav.appendChild(info);
      nav.appendChild(acts);
      var host = document.querySelector("main") || document.body;
      host.insertBefore(nav, host.firstChild);
    }

    persist();
    carryAll();
    resolveFragment();
    mountPassageReturn();
    document.addEventListener("lenschange", carryAll);
    document.addEventListener("click", function (e) {
      var a = e.target && e.target.closest && e.target.closest("a[href]");
      if (!a) return;
      if (sameDocument(a)) return;
      carryAll();
      carryPiece(e);
    }, true);
    document.addEventListener("auxclick", carryPiece);
    document.addEventListener("contextmenu", carryPiece);
    addEventListener("hashchange", resolveFragment);
    addEventListener("pagehide", persist);
    addEventListener("pageshow", function (e) {
      if (!e.persisted) return;
      persist();
      carryAll();
    });
  })();

  /* The carried role, said once under the header of Work, Selected, Resume
     and About: which role, what it means on this page, a switch, a clear,
     and the way back to the home sphere and the Atlas, which the carry above
     addresses with the same role and face. The build writes the strip hidden;
     this only chooses what it shows. A switch rewrites the address in place,
     adds no history entry, and tells the page. Nothing animates. */
  (function () {
    var strip = document.getElementById("ctx");
    if (!strip) return;
    var roles = {};
    try { roles = JSON.parse((document.getElementById("ctx-roles") || {}).textContent || "{}"); } catch (e) {}
    var name = document.getElementById("ctx-role");
    var fos = strip.querySelectorAll(".ctx-fo");
    var sw = strip.querySelectorAll("[data-ctx]");
    var rows = [].slice.call(document.querySelectorAll(".lgroup ol.index > li"));
    function current() {
      try {
        var q = new URLSearchParams(location.search).get("lens");
        if (q) return Object.prototype.hasOwnProperty.call(roles, q) ? q : "all";
        var stored = sessionStorage.getItem("lens");
        return stored && Object.prototype.hasOwnProperty.call(roles, stored) ? stored : "all";
      } catch (e) { return "all"; }
    }
    function show(v) {
      var r = Object.prototype.hasOwnProperty.call(roles, v) ? roles[v] : null;
      strip.hidden = !r;
      document.documentElement.setAttribute("data-lens", r ? v : "all");
      if (name) name.textContent = r ? r.label : "";
      for (var i = 0; i < fos.length; i++) fos[i].hidden = fos[i].getAttribute("data-lens") !== v;
      for (var j = 0; j < sw.length; j++) {
        if (sw[j].getAttribute("data-ctx") === v) sw[j].setAttribute("aria-current", "true");
        else sw[j].removeAttribute("aria-current");
      }
      var want = {};
      if (r) r.urls.forEach(function (u) { want[u] = 1; });
      rows.forEach(function (li) {
        var a = li.querySelector("h3 a[href]");
        li.classList.toggle("is-role", !!(r && a && want[a.getAttribute("href")]));
      });
    }
    strip.addEventListener("click", function (e) {
      var a = e.target.closest && e.target.closest("[data-ctx]");
      if (!a) return;
      e.preventDefault();
      var v = a.getAttribute("data-ctx");
      try { sessionStorage.setItem("lens", v === "all" ? "all" : v); } catch (e2) {}
      window.__atlasUrl.write({ lens: v });
      show(v);
      document.dispatchEvent(new CustomEvent("lenschange", { detail: v }));
      /* Clear hides the strip, so focus goes to the page's first heading
         rather than to a control that is no longer there. */
      if (v === "all") {
        var h = document.querySelector("main h1");
        if (h) { h.setAttribute("tabindex", "-1"); h.focus({ preventScroll: true }); }
      }
    });
    show(current());
    addEventListener("pageshow", function (e) { if (e.persisted) show(current()); });
  })();

  /* globe: drawn from here. build/cards.js takes this globe for the link
     preview, and a change between the two marks redraws that picture. */
  (function () {
    var host = document.getElementById("atlasmini");
    if (!host || !host.getAttribute("data-pts")) return;
    /* Every visual channel this sphere draws, by the id its key entry carries
       on the Atlas page, which is this sphere's key; check 27 holds the two
       lists to each other. A channel drawn here and not listed there fails
       the build, and so does a key entry nothing draws. */
    var CHANNELS = ["ind", "cou", "per", "too", "shr", "vis", "lnk", "dsc", "zon", "aut", "lns", "bcn", "cnt"];

    /* This block sits outside the file's main closure, so it reads the motion
       preference for itself rather than borrowing a variable that is not in
       scope here. */
    var reduced = window.matchMedia &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    /* The fourth field is the kind letter, optionally followed by the
       heading level. A missing digit means level 3, which is what 743 of
       the points are, so the common case costs nothing on the wire. */
    var raw = host.getAttribute("data-pts").split(";");
    var pts = [];
    for (var i = 0; i < raw.length; i++) {
      var f = raw[i].split(",");
      if (f.length < 4) continue;
      var mark = f[3];
      var band = mark.length > 1 ? +mark.charAt(1) : 0;
      if (!(band >= 0 && band <= 9)) band = 0;
      var P = { x: +f[0], y: +f[1], z: +f[2], k: mark.charAt(0), b: band };
      /* the atlas stands its six tool marks off the sphere; the teaser
         makes the same claim about the same points */
      if (P.k === "t") { P.x *= 1.13; P.y *= 1.13; P.z *= 1.13; }
      pts.push(P);
    }
    if (pts.length < 8) return;

    /* The connective layer, from the same harvest the Atlas draws: the
       documents with their centroids, which document each mark belongs to,
       and the links between documents that edges() found in prose. Without
       it the sphere still draws; with it, pointing at a mark draws the
       chords its document records, as the Atlas does, on demand. */
    var docs = [], own = [], lk = [];
    /* the two parallels that bound the origins' zones, as y, from the build */
    var zonesY = (host.getAttribute("data-zones") || "").split(",").map(Number)
      .filter(function (v) { return isFinite(v) && v > -1 && v < 1; });
    try {
      var dj = JSON.parse(document.getElementById("atlasmini-docs").textContent);
      docs = dj.docs || [];
      (dj.own || "").split(",").forEach(function (tok) {
        var m = tok.split("*"), i = +m[0], n = m.length > 1 ? +m[1] : 1;
        for (var r = 0; r < n; r++) own.push(i);
      });
      docs.forEach(function (d) { d.lk = []; d.marks = 0; });
      for (var oi = 0; oi < own.length && oi < pts.length; oi++) {
        if (docs[own[oi]]) docs[own[oi]].marks++;
      }
      (dj.lk || []).forEach(function (e) {
        var a = docs[e[0]], b = docs[e[1]];
        if (!a || !b || a === b) return;
        var have = null, li;
        for (li = 0; li < a.lk.length; li++) if (a.lk[li].g === b) { have = a.lk[li]; break; }
        if (have) have.out = true; else a.lk.push({ g: b, out: true, into: false });
        var back = null;
        for (li = 0; li < b.lk.length; li++) if (b.lk[li].g === a) { back = b.lk[li]; break; }
        if (back) back.into = true; else b.lk.push({ g: a, out: false, into: true });
      });
    } catch (e) { docs = []; own = []; }
    if (own.length !== pts.length) { docs = []; own = []; }
    /* what each piece is called and the one sentence it is known by: its
       recorded finding where the build sends one, and its own second line
       where there is none, which the page already carries for its search */
    var second = {}, longest = 1;
    (window.WORK || []).forEach(function (w) { second[w.u] = w.s; });
    docs.forEach(function (d) { longest = Math.max(longest, d.w || 0); });
    docs.forEach(function (d) {
      var l = Math.sqrt(d.p[0] * d.p[0] + d.p[1] * d.p[1] + d.p[2] * d.p[2]) || 1, say = d.f || second[d.u] || d.k || "";
      d.c = [d.p[0] / l, d.p[1] / l, d.p[2] / l];
      /* a pole has no longitude: its line stands at the foot when it is faced */
      d.lon = Math.abs(d.c[1]) > 0.999 ? null : Math.atan2(d.c[0], d.c[2]);
      d.long = Math.sqrt((d.w || 0) / longest);
      d.n = d.n || d.t;
      d.say = say && !/[.?!]$/.test(say) ? say + "." : say;
    });
    /* The lens channel: which documents the reader's chosen role lights.
       null is Everything, and draws the sphere exactly as before. */
    var lensLit = null, lensRoles = {}, lensFirst = -1;
    try { lensRoles = JSON.parse((document.getElementById("lens-roles") || {}).textContent || "{}"); } catch (e) {}
    /* Each document by its address, and the first of its marks, which the
       placement puts at the centre of its disc: what a link elsewhere on the
       page hands to the hover path to point at that document. */
    var docAt = {}, firstMark = [];
    docs.forEach(function (d, i) { docAt[d.u] = i; });
    for (var fm = 0; fm < own.length; fm++) if (firstMark[own[fm]] === undefined) firstMark[own[fm]] = fm;
    /* The beacons: the chosen role's pieces to open first, as links the build
       laid over the sphere (one set per role, hidden). The chosen set is shown
       and placed after each paint; the caption above the key names what is
       lit. Everything shows neither. */
    var bcnLayer = document.getElementById("atlasmini-bcn");
    var bcnSets = bcnLayer ? bcnLayer.querySelectorAll(".bcn-set") : [];
    var lensCaps = document.querySelectorAll(".stage-globe .lens-cap");
    var flagLinks = document.querySelectorAll(".exhibit .ex-more a");
    var bcn = [], bcnW = 0, bcnH = 0, bcnPlaced = -1, bcnV = null;
    /* Beacons stand only where the sphere stands beside the text, at 64rem
       and wider. On a phone the globe is scrolled below the first screen
       (the role picker and its Open first list come first), so the numbered
       list there is the only one, and nothing is laid over the sphere. */
    var bcnWide = window.matchMedia ? window.matchMedia("(min-width:64rem)") : null;
    var curLens = "all";
    var wrap = host.closest(".descent-globe");
    function isExpanded() {
      return !!(wrap && wrap.classList.contains("sphere-expanded"));
    }
    function isHorizon() {
      return host.getAttribute("data-horizon") === "1" && window.innerWidth < 1024 && !isExpanded();
    }
    function setBeacons(v) {
      bcnV = v;
      for (var ci = 0; ci < lensCaps.length; ci++) {
        lensCaps[ci].hidden = !lensLit || lensCaps[ci].getAttribute("data-lens") !== v;
      }
      bcn = []; bcnW = bcnH = 0;
      if (!bcnLayer) return;
      var allow = !isHorizon() && railState !== "railed" && (window.innerWidth >= 1024 || isExpanded());
      for (var si = 0; si < bcnSets.length; si++) {
        var on = allow && !!lensLit && bcnSets[si].getAttribute("data-lens") === v;
        bcnSets[si].hidden = !on;
        if (!on) continue;
        var as = bcnSets[si].querySelectorAll("a.bcn");
        for (var ai = 0; ai < as.length; ai++) {
          var dI = docAt[as[ai].getAttribute("href")];
          if (dI === undefined) { as[ai].hidden = true; continue; }
          var a0 = as[ai];
          bcn.push({ el: a0, doc: dI, w: 0, h: 0, far: null, slot: null });
        }
      }
      bcnLayer.hidden = !bcn.length;
      if (!bcn.length) { host.removeAttribute("data-beacons"); bcnPlaced = -1; }
    }
    function setLens(v) {
      curLens = v || "all";
      var urls = v && v !== "all" && Object.prototype.hasOwnProperty.call(lensRoles, v) ? lensRoles[v] : null;
      lensFirst = -1;
      if (!urls || !docs.length) { lensLit = null; }
      else {
        var want = {};
        for (var li = 0; li < urls.length; li++) want[urls[li]] = true;
        lensLit = docs.map(function (d) { return !!want[d.u]; });
        /* the role's own piece, which the sphere comes to rest facing: the
           one its scene is about, or the first it names */
        for (var rd = 0; rd < rowsD.length; rd++) if (rowsD[rd].role === v) lensFirst = rowsD[rd].doc;
        for (var lj = 0; lj < urls.length && lensFirst < 0; lj++) {
          for (var lk2 = 0; lk2 < docs.length; lk2++) if (docs[lk2].u === urls[lj]) { lensFirst = lk2; break; }
        }
      }
      host.setAttribute("data-lens-lit", lensLit ? lensLit.filter(Boolean).length : "all");
      setBeacons(v);
    }
    var card = document.getElementById("atlasmini-card");
    var cardT = card && card.querySelector(".gc-t"), cardD = card && card.querySelector(".gc-d");
    /* A fine pointer hovers, and the card beside it names the piece; a finger
       turns the globe, or taps a piece, and the piece comes to it. */
    var fine = !!(window.matchMedia && window.matchMedia("(pointer:fine)").matches);

    /* atlas.js draws 0.55 + 0.028 * sqrt(words) plus a depth term. The
       payload carries sqrt(words) quantised to ten bands of 13, so the
       teaser draws the same rule at the band's centre, scaled by 0.55 for
       a sphere a third the size. */
    var BAND_R = [];
    for (var bi = 0; bi < 10; bi++) BAND_R.push(0.55 * (0.55 + 0.028 * (13 * bi + 6.5)));

    var cv = document.createElement("canvas");
    cv.setAttribute("aria-hidden", "true");
    host.appendChild(cv);
    var ctx = cv.getContext && cv.getContext("2d");
    if (!ctx) return;
    /* what the keyboard and a reader who hears the page hold the globe by:
       a round place over it, which takes no press of its own */
    var knob = document.createElement("div");
    knob.id = "globe-hold";
    if (docs.length) host.appendChild(knob);

    var C = {}, DK = false;
    function colours() {
      var s = getComputedStyle(document.documentElement);
      C.i = s.getPropertyValue("--accent").trim() || "#14509b";
      C.c = s.getPropertyValue("--ink-3").trim() || "#66635a";
      C.t = s.getPropertyValue("--tool").trim() || "#0f6b58";
      C.r = s.getPropertyValue("--rule").trim() || "#ddd9cf";
      C.e = s.getPropertyValue("--edge").trim() || "#8a847c";
      C.p = s.getPropertyValue("--paper").trim() || "#faf9f6";
      C.k = s.getPropertyValue("--ink").trim() || "#16150f";
      /* the second accent: a link the prose records, and nothing else */
      C.l = s.getPropertyValue("--link").trim() || C.k;
      DK = dark();
    }
    function dark() {
      var h = C.p.replace("#", "");
      if (h.length === 3) h = h[0] + h[0];
      return parseInt(h.slice(0, 2), 16) < 128;
    }
    colours();
    new MutationObserver(function () { colours(); _cc = {}; corTo = null; corFrom = null; corT0 = 0; paint(); })
      .observe(document.documentElement,
        { attributes: true, attributeFilter: ["data-theme"] });

    function rgba(hex, a) {
      var h = hex.replace("#", "");
      if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
      var n = parseInt(h, 16);
      return "rgba(" + ((n >> 16) & 255) + "," + ((n >> 8) & 255) + "," +
        (n & 255) + "," + a.toFixed(3) + ")";
    }

    var W = 0, H = 0, dpr = 1, R = 0, S = 1, yaw = 0.5, pitch = 0.3;
    /* the piece the scene being read is about; -1 above the first scene */
    var curDoc = -1;
    /* the camera may tip to just short of the pole: the placement puts real
       documents there (the lattice's first point is the pole itself), and a
       camera that cannot face them cannot keep the descent's promise */
    var PITCH_MAX = Math.PI / 2 - 0.002;
    /* The light: a halo outside the limb, the way the Atlas page's
       silhouette is drawn, and a broader, fainter one on the ground behind.
       Both sit outside the disc on purpose: a gradient laid over the marks
       would darken the ground every mark is measured against. Lighting,
       not data; data-light="off" removes it. */
    var lit = host.getAttribute("data-light") !== "off";
    function size() {
      /* the room the page gives it, not the size it is seen at: on its way
         between the first screen and the rail it is scaled as a picture, and
         measuring that picture left it small when the reader came back up */
      dpr = Math.min(2, window.devicePixelRatio || 1);
      W = Math.max(160, host.clientWidth);
      H = Math.max(120, host.clientHeight);
      cv.width = Math.round(W * dpr);
      cv.height = Math.round(H * dpr);
      cv.style.width = W + "px";
      cv.style.height = H + "px";
      if (host.getAttribute("data-horizon") === "1" && window.innerWidth < 1024) {
        R = Math.max(W * 0.56, H * 1.24);
      } else {
        var fill = +host.getAttribute("data-fill") || 0.395;
        /* on a phone the crown of the ring reaches both edges of the window */
        R = Math.min(W, H) * (W < 530 ? 0.44 : fill);
      }
      S = Math.max(0.88, R / 154);
      knob.style.width = knob.style.height = Math.round(Math.min(W, H, 2 * (R * 1.112 + 24))) - 6 + "px";
    }
    /* Precomputed scalar-field contour decoder. Marched lazily in
       requestIdleCallback AFTER first paint so first paint never blocks on
       contour geometry. Contours encode mark density, not word count. */
    var contourLines = null;
    function marchContours() {
      var el = document.getElementById("atlasmini-field");
      if (!el) return;
      var t0 = performance.now();
      var payload;
      try { payload = JSON.parse(el.textContent); } catch (e) { return; }
      if (!payload || !payload.d) return;
      var n = payload.n | 0, m = payload.m | 0, sc = payload.scale || 15;
      var bin = atob(payload.d);
      var vals = new Float32Array((m + 1) * (n + 1));
      var px = new Float32Array((m + 1) * (n + 1));
      var py = new Float32Array((m + 1) * (n + 1));
      var pz = new Float32Array((m + 1) * (n + 1));
      var idx = 0, tau = Math.PI * 2;
      for (var j = 0; j <= m; j++) {
        var lat = Math.PI * (j / m - 0.5), cl = Math.cos(lat), sl = Math.sin(lat);
        var acc = 0, rowOff = j * (n + 1);
        for (var i = 0; i < n; i++) {
          acc = (acc + bin.charCodeAt(idx++)) & 255;
          var ang = tau * i / n;
          vals[rowOff + i] = acc / sc;
          px[rowOff + i] = cl * Math.sin(ang);
          py[rowOff + i] = sl;
          pz[rowOff + i] = cl * Math.cos(ang);
        }
        vals[rowOff + n] = vals[rowOff];
        px[rowOff + n] = px[rowOff];
        py[rowOff + n] = py[rowOff];
        pz[rowOff + n] = pz[rowOff];
      }
      var segs = [];
      for (var lv = 0; lv < 18; lv++) segs.push([]);
      var cIdx = [0, 0, 0, 0];
      for (j = 0; j < m; j++) {
        var r0 = j * (n + 1), r1 = (j + 1) * (n + 1);
        for (i = 0; i < n; i++) {
          cIdx[0] = r0 + i; cIdx[1] = r1 + i; cIdx[2] = r1 + i + 1; cIdx[3] = r0 + i + 1;
          var v0 = vals[cIdx[0]], v1 = vals[cIdx[1]], v2 = vals[cIdx[2]], v3 = vals[cIdx[3]];
          var vmin = Math.min(v0, v1, v2, v3), vmax = Math.max(v0, v1, v2, v3);
          var lo = Math.max(1, Math.ceil(vmin)), hi = Math.min(17, Math.floor(vmax));
          for (var level = lo; level <= hi; level++) {
            var arr = segs[level];
            var cross = [];
            for (var k = 0; k < 4; k++) {
              var ia = cIdx[k], ib = cIdx[(k + 1) & 3];
              var va = vals[ia], vb = vals[ib];
              if ((va < level) === (vb < level)) continue;
              var f = (level - va) / (vb - va);
              cross.push([px[ia] + f * (px[ib] - px[ia]),
                          py[ia] + f * (py[ib] - py[ia]),
                          pz[ia] + f * (pz[ib] - pz[ia])]);
            }
            if (cross.length === 4) {
              /* a saddle: the corners alternate about the level, and the
                 cell's centre value decides which pairs join. Above it, the
                 high corners 0 and 2 connect through the centre and the
                 crossings pair around corners 1 and 3; below, around 0 and 2. */
              var hi0 = v0 >= level, centre = (v0 + v1 + v2 + v3) / 4 >= level;
              if (hi0 === centre) cross = [cross[0], cross[1], cross[2], cross[3]];
              else cross = [cross[3], cross[0], cross[1], cross[2]];
            } else if (cross.length !== 2) continue;
            for (var cq = 0; cq < cross.length; cq++) arr.push(cross[cq][0], cross[cq][1], cross[cq][2]);
          }
        }
      }
      contourLines = segs.map(function (a) { return new Float32Array(a); });
      host.setAttribute("data-contours-ms", (performance.now() - t0).toFixed(2));
      paint();
    }

    /* The depth alpha is quantised to twelve steps and the colour strings
       cached, because building 1,247 rgba strings per frame was most of the
       frame, and a twelfth of the alpha range is invisible at this size. */
    var _cc = {};
    function tone(k, q) {
      var key = k + q;
      var s = _cc[key];
      if (s) return s;
      /* on paper the far side needs a higher floor than on the dark ground,
         or the back of the sphere reads as empty */
      var a = DK ? 0.08 + 0.72 * (q / 12) : 0.18 + 0.66 * (q / 12);
      s = k === "c" ? rgba(C.c, a)
        : k === "t" ? rgba(C.t, a)
        : k === "p" ? rgba(C.i, a * 0.55)
        : k === "a" ? rgba(C.k, Math.min(1, a + 0.2))
        : rgba(C.i, a);
      return (_cc[key] = s);
    }
    /* A lit mark on the near side, at the full strength of its own colour.
       The personal marks keep a share of the accent so they stay apart from
       the independent work; 0.7 is the least share that holds 3:1 against
       the globe's ground (paper under the cool light and the limb shading)
       in the light face, where it measures 3.25:1 (4.25:1 in the dark). */
    var LIT_A = { i: 1, a: 1, c: 1, t: 1, p: 0.7 };
    function litTone(k) {
      var key = "L" + k;
      var s = _cc[key];
      if (s) return s;
      var a = LIT_A[k] || 1;
      s = k === "c" ? rgba(C.c, a) : k === "t" ? rgba(C.t, a) : k === "a" ? rgba(C.k, a) : rgba(C.i, a);
      return (_cc[key] = s);
    }
    /* Every mark's screen position and depth from the last paint, kept so a
       pointer can be matched to a mark without projecting the sphere again. */
    var SX = new Float32Array(pts.length), SY = new Float32Array(pts.length),
        SZ = new Float32Array(pts.length), SG = new Float32Array(pts.length);
    var cx = 0, cy = 0, _cy1 = 1, _sy1 = 0, _cp1 = 1, _sp1 = 0;
    /* The glass. The piece that faces the reader is drawn larger, as under a
       watchmaker's glass: its marks spread, its contours open and the lines
       round it make room, and it closes as it leaves the middle. GL is how
       far the glass is open (0 is not at all), GX to GZ the piece's own
       middle, which never moves, and GS the sine of the glass's edge, past
       which nothing is changed. A place at s of the way out goes to
       s(1 + GL(1 - s)^2): steepest at the middle, level at the edge, and
       never folded over for any GL under 3. */
    var GL = 0, GX = 0, GY = 0, GZ = 1, GS = 0.4, GC = 0.92;
    var gk = 1, gkey = 0;
    function glassOver(d, k) {
      var c = docs[d].c, s;
      gkey = k;
      if (!(k > 0.001)) { GL = 0; return; }
      GX = c[0]; GY = c[1]; GZ = c[2];
      GS = Math.sin(Math.max(0.32, Math.min(0.5, docs[d].r * 2.2))); GC = Math.sqrt(1 - GS * GS);
      /* a small piece is opened further than a large one */
      s = Math.sin(docs[d].r) / GS;
      GL = k * Math.max(1.25, Math.min(2, (0.45 / s - 1) / ((1 - s) * (1 - s))));
    }
    /* a place on the unit sphere, as the glass shows it */
    function bend(x, y, z) {
      gk = 1;
      var d = x * GX + y * GY + z * GZ;
      if (!GL || d <= GC) return null;
      var q = Math.sqrt(Math.max(0, 1 - d * d)), t = 1 - q / GS;
      gk = 1 + GL * t * t;
      var e = Math.sqrt(Math.max(0, 1 - q * q * gk * gk));
      return [GX * e + (x - d * GX) * gk, GY * e + (y - d * GY) * gk, GZ * e + (z - d * GZ) * gk];
    }
    /* and the place that is shown there: the same sum, solved back */
    function unbend(v) {
      var d = v[0] * GX + v[1] * GY + v[2] * GZ;
      if (!GL || d <= GC) return v;
      var to = Math.sqrt(Math.max(0, 1 - d * d)) / GS, s = to / (1 + GL), i, t;
      if (to < 1e-6) return v;
      for (i = 0; i < 12; i++) { t = 1 - s; s -= (s * (1 + GL * t * t) - to) / (1 + GL * t * (1 - 3 * s)); }
      var k = s / to, e = Math.sqrt(Math.max(0, 1 - s * s * GS * GS));
      return [GX * e + (v[0] - d * GX) * k, GY * e + (v[1] - d * GY) * k, GZ * e + (v[2] - d * GZ) * k];
    }
    function project(v) {
      var b = bend(v[0], v[1], v[2]) || v;
      var x1 = b[0] * _cy1 + b[2] * _sy1;
      var z1 = -b[0] * _sy1 + b[2] * _cy1;
      var y2 = b[1] * _cp1 - z1 * _sp1;
      var z2 = b[1] * _sp1 + z1 * _cp1;
      return [cx + x1 * R, cy - y2 * R, z2];
    }
    function nrm(v) {
      var l = Math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) || 1;
      return [v[0] / l, v[1] / l, v[2] / l];
    }
    /* A chord between two documents the corpus links: the great circle
       between their centroids, with a tick at 0.72 of the way toward the
       document being linked, so a mutual pair reads as one chord ticked at
       both ends. The Atlas draws the same chord the same way. */
    function chordTick(A, B, om, so, t) {
      var k1 = Math.sin((1 - t) * om) / so, k2 = Math.sin(t * om) / so;
      var k3 = Math.sin((1 - t - 0.02) * om) / so, k4 = Math.sin((t + 0.02) * om) / so;
      var s = project([A[0] * k1 + B[0] * k2, A[1] * k1 + B[1] * k2, A[2] * k1 + B[2] * k2]);
      if (s[2] < -0.02) return;
      var s2 = project([A[0] * k3 + B[0] * k4, A[1] * k3 + B[1] * k4, A[2] * k3 + B[2] * k4]);
      var dx = s2[0] - s[0], dy = s2[1] - s[1];
      var dl = Math.sqrt(dx * dx + dy * dy) || 1;
      var px = -dy / dl * 4 * Math.max(1, S * 0.8), py = dx / dl * 4 * Math.max(1, S * 0.8);
      ctx.beginPath();
      ctx.moveTo(s[0] - px, s[1] - py); ctx.lineTo(s[0] + px, s[1] + py);
      ctx.strokeStyle = rgba(C.l, 0.95);
      ctx.lineWidth = 1.2;
      ctx.stroke();
    }
    function drawChord(a, b, tickAB, tickBA, prog) {
      var A = a.c, B = b.c;
      var dot = Math.max(-1, Math.min(1, A[0] * B[0] + A[1] * B[1] + A[2] * B[2]));
      var om = Math.acos(dot), so = Math.sin(om) || 1e-6;
      var upto = prog === undefined ? 48 : Math.round(48 * Math.max(0, Math.min(1, prog)));
      var started = false, seen = false, i, t, k1, k2, s;
      /* the halo under the line, then the line, each drawn to the same point */
      for (var pass = 0; pass < 2; pass++) {
        ctx.strokeStyle = pass ? rgba(C.l, 0.92) : rgba(C.l, DK ? 0.16 : 0.2);
        ctx.lineWidth = pass ? 1.35 : 4.5;
        started = false;
        ctx.beginPath();
        for (i = 0; i <= upto; i++) {
          t = i / 48;
          k1 = Math.sin((1 - t) * om) / so; k2 = Math.sin(t * om) / so;
          s = project([A[0] * k1 + B[0] * k2, A[1] * k1 + B[1] * k2, A[2] * k1 + B[2] * k2]);
          if (s[2] < -0.02) { started = false; continue; }
          seen = true;
          if (!started) { ctx.moveTo(s[0], s[1]); started = true; }
          else ctx.lineTo(s[0], s[1]);
        }
        ctx.stroke();
      }
      /* far-side chords: dashed, quieter, so a link that runs behind the
         sphere is still a recorded relationship rather than a missing one */
      ctx.save();
      ctx.setLineDash([2, 4]);
      ctx.strokeStyle = rgba(C.l, DK ? 0.22 : 0.2);
      ctx.lineWidth = 1;
      started = false;
      ctx.beginPath();
      for (i = 0; i <= upto; i++) {
        t = i / 48;
        k1 = Math.sin((1 - t) * om) / so; k2 = Math.sin(t * om) / so;
        s = project([A[0] * k1 + B[0] * k2, A[1] * k1 + B[1] * k2, A[2] * k1 + B[2] * k2]);
        if (s[2] >= -0.02) { started = false; continue; }
        seen = true;
        if (!started) { ctx.moveTo(s[0], s[1]); started = true; }
        else ctx.lineTo(s[0], s[1]);
      }
      ctx.stroke();
      ctx.restore();
      if (upto >= 48) {
        if (tickAB) chordTick(A, B, om, so, 0.72);
        if (tickBA) chordTick(A, B, om, so, 0.28);
      }
      return seen;
    }
    /* One curve for everything that settles here: the response of a
       critically damped spring, 1 - (1 + wt) e^(-wt). No overshoot, zero
       velocity at the start, and it decelerates into the end state the way
       a weight settles rather than the way a panel slides. w = 17 brings
       even a half-turn home inside springStep's thresholds in about 610ms,
       leaving room for the scroll and paint before the 700ms bound. */
    function damped(t, w) { if (t <= 0) return 0; var x = w * t; return 1 - (1 + x) * Math.exp(-x); }
    var SPRING_W = 17, CHORD_W = 30;
    var chordT0 = 0, corT0 = 0;
    /* The light behind the sphere: one quiet ground glow and one limb halo in
       the site's one blue, the same whatever document is faced. */
    var corOrigin = "none", corFrom = null, corTo = null, COR_MS = 240;
    function hexRgb(h) { h = h.replace("#", ""); if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2]; var n = parseInt(h, 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; }
    function rgbaArr(c, a) { return "rgba(" + Math.round(c[0]) + "," + Math.round(c[1]) + "," + Math.round(c[2]) + "," + a.toFixed(3) + ")"; }
    function coronaPair(origin) {
      var tab = DK ? ["#8fb6ee", "#6f93cc"] : ["#5b7fb3", "#6a8cbd"];
      return [hexRgb(tab[0]), hexRgb(tab[1])];
    }
    /* A change of origin crossfades over COR_MS and then stops asking for
       frames: the tween is finite, so the idle count stays at zero. */
    function setCorona(origin) {
      if (origin === corOrigin) return;
      var from = coronaNow();
      corOrigin = origin;
      corTo = coronaPair(origin);
      if (reduced) { corFrom = null; corT0 = 0; }
      else { corFrom = from; corT0 = performance.now(); }
      host.setAttribute("data-corona", origin);
    }
    function coronaNow() {
      var to = corTo || coronaPair(corOrigin);
      if (!corT0 || !corFrom) return to;
      var lin = (performance.now() - corT0) / COR_MS;
      if (lin >= 1) { corT0 = 0; corFrom = null; return to; }
      var p = lin * lin * (3 - 2 * lin);
      return [[corFrom[0][0] + (to[0][0] - corFrom[0][0]) * p, corFrom[0][1] + (to[0][1] - corFrom[0][1]) * p, corFrom[0][2] + (to[0][2] - corFrom[0][2]) * p],
              [corFrom[1][0] + (to[1][0] - corFrom[1][0]) * p, corFrom[1][1] + (to[1][1] - corFrom[1][1]) * p, corFrom[1][2] + (to[1][2] - corFrom[1][2]) * p]];
    }
    /* A small circle on the sphere: a document's disc, or a zone parallel
       (a disc about the pole). Only the part facing the viewer is drawn. */
    function ring(c, rad, colour, alpha, width, dash) {
      var up = Math.abs(c[1]) > 0.9 ? [1, 0, 0] : [0, 1, 0];
      var e1 = nrm([up[1] * c[2] - up[2] * c[1], up[2] * c[0] - up[0] * c[2], up[0] * c[1] - up[1] * c[0]]);
      var e2 = nrm([c[1] * e1[2] - c[2] * e1[1], c[2] * e1[0] - c[0] * e1[2], c[0] * e1[1] - c[1] * e1[0]]);
      var ca = Math.cos(rad), sa = Math.sin(rad), n = rad > 0.5 ? 96 : 48;
      var started = false, seen = false;
      if (dash) ctx.setLineDash(dash);
      ctx.strokeStyle = rgba(colour, alpha);
      ctx.lineWidth = width;
      ctx.beginPath();
      for (var i = 0; i <= n; i++) {
        var th = i / n * Math.PI * 2, cp = Math.cos(th), sp = Math.sin(th);
        var s = project([c[0] * ca + (e1[0] * cp + e2[0] * sp) * sa,
                         c[1] * ca + (e1[1] * cp + e2[1] * sp) * sa,
                         c[2] * ca + (e1[2] * cp + e2[2] * sp) * sa]);
        if (s[2] < -0.02) { started = false; continue; }
        seen = true;
        if (!started) { ctx.moveTo(s[0], s[1]); started = true; }
        else ctx.lineTo(s[0], s[1]);
      }
      ctx.stroke();
      if (dash) ctx.setLineDash([]);
      return seen;
    }
    /* A sparse frame stays on the instrument at rest. Twelve six-pixel
       registrations establish bearing, the equator establishes attitude,
       and the two real poles receive five-pixel crosshairs only when they
       face the reader. All three are projections of the current camera. */
    function drawReferenceFrame() {
      ring([0, 1, 0], Math.PI / 2, C.e, DK ? 0.42 : 0.5, 1);
      ctx.save();
      ctx.strokeStyle = C.e;
      ctx.lineWidth = 1;
      for (var i = 0; i < 12; i++) {
        var a = i * Math.PI / 6, ca = Math.cos(a), sa = Math.sin(a);
        ctx.beginPath();
        ctx.moveTo(cx + ca * (R - 6), cy + sa * (R - 6));
        ctx.lineTo(cx + ca * R, cy + sa * R);
        ctx.stroke();
      }
      for (var pole = -1; pole <= 1; pole += 2) {
        var s = project([0, pole, 0]);
        if (s[2] < 0.02) continue;
        ctx.beginPath();
        ctx.moveTo(s[0] - 5, s[1]); ctx.lineTo(s[0] + 5, s[1]);
        ctx.moveTo(s[0], s[1] - 5); ctx.lineTo(s[0], s[1] + 5);
        ctx.stroke();
      }
      ctx.restore();
    }
    /* The selected mark reports its screen coordinates to the limb. The
       four short ticks are the endpoints of those two measured axes, not
       decorative compass marks. A hover change calls paint once. */
    function drawTargetAxes(i, hd) {
      if (i < 0 || !pts[i]) return;
      var p = pts[i], s = project([p.x, p.y, p.z]);
      var dx = s[0] - cx, dy = s[1] - cy;
      if (s[2] <= 0 || dx * dx + dy * dy >= R * R) return;
      var xSpan = Math.sqrt(Math.max(0, R * R - dy * dy));
      var ySpan = Math.sqrt(Math.max(0, R * R - dx * dx));
      var depth = (s[2] + 1) / 2;
      var rad = (BAND_R[p.b] + 1.5 * depth) * S;
      if (hd >= 0 && own[i] === hd) rad += 0.6 * S;
      rad += 6.9;
      var left = cx - xSpan, right = cx + xSpan;
      var top = cy - ySpan, bottom = cy + ySpan;
      ctx.save();
      ctx.strokeStyle = rgba(C.k, DK ? 0.34 : 0.28);
      ctx.lineWidth = 1;
      ctx.setLineDash([2, 4]);
      ctx.beginPath();
      if (s[0] - rad > left) { ctx.moveTo(left, s[1]); ctx.lineTo(s[0] - rad, s[1]); }
      if (s[0] + rad < right) { ctx.moveTo(s[0] + rad, s[1]); ctx.lineTo(right, s[1]); }
      if (s[1] - rad > top) { ctx.moveTo(s[0], top); ctx.lineTo(s[0], s[1] - rad); }
      if (s[1] + rad < bottom) { ctx.moveTo(s[0], s[1] + rad); ctx.lineTo(s[0], bottom); }
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.strokeStyle = C.e;
      ctx.beginPath();
      ctx.moveTo(left, s[1] - 3); ctx.lineTo(left, s[1] + 3);
      ctx.moveTo(right, s[1] - 3); ctx.lineTo(right, s[1] + 3);
      ctx.moveTo(s[0] - 3, top); ctx.lineTo(s[0] + 3, top);
      ctx.moveTo(s[0] - 3, bottom); ctx.lineTo(s[0] + 3, bottom);
      ctx.stroke();
      ctx.restore();
    }
    var hover = -1;
    /* The ring round the globe. Each line on it is a piece, standing at the
       piece's own longitude and as long as the piece has words, so the ring
       turns with the globe and the piece that faces the reader has its line
       at the foot, over its name. Between the two circles a stroke stands at
       every five degrees, and a longer one at every thirty. */
    var RS_K = 1.092, RO_K = 1.112, RN_OFF = 15;
    function indexInk() { return C.i; }
    /* how near the reader's way of facing a piece's longitude is: 0 at the foot */
    function drawRing(isDark, small, hd, k) {
      var metal = isDark ? "#b9bbc1" : "#66635a", deg = Math.PI / 180, i, a, d, sa, ca, len;
      var Ri = R * 1.03, Rs = R * RS_K, Ro = R * RO_K, out = small ? Ri + 2 : Ro + 3.5, most = small ? R * 1.132 - out - 1 : 17;
      ctx.lineCap = "butt";
      ctx.strokeStyle = rgba(metal, isDark ? 0.3 : 0.36); ctx.lineWidth = 0.7;
      ctx.beginPath(); ctx.arc(cx, cy, Ri, 0, Math.PI * 2); ctx.stroke();
      if (!small) {
        ctx.beginPath(); ctx.arc(cx, cy, Ro, 0, Math.PI * 2); ctx.stroke();
        for (var long = 0; long < 2; long++) {
          ctx.strokeStyle = rgba(metal, long ? 0.85 : isDark ? 0.42 : 0.5); ctx.lineWidth = long ? 1 : 0.7;
          ctx.beginPath();
          for (i = 0; i < 180; i++) {
            if ((i % 15 === 0) !== !!long) continue;
            a = i * 2 * deg + yaw; sa = Math.sin(a); ca = Math.cos(a); len = long ? R * (RO_K - 1.036) : i % 5 ? 3 : 6;
            ctx.moveTo(cx + sa * Ro, cy + ca * Ro); ctx.lineTo(cx + sa * (Ro - len), cy + ca * (Ro - len));
          }
          ctx.stroke();
        }
      }
      for (var pass = 0; pass < 3; pass++) {
        ctx.strokeStyle = pass === 2 ? C.i : pass ? rgba(lensLit ? C.i : metal, isDark ? 0.9 : 0.85) : rgba(metal, lensLit ? 0.3 : 0.62);
        ctx.lineWidth = pass === 2 ? 2 : pass ? 1.3 : 1;
        ctx.beginPath();
        for (i = 0; i < docs.length; i++) {
          d = docs[i];
          if ((i === hd ? 2 : lensLit && lensLit[i] ? 1 : 0) !== pass) continue;
          if (d.lon === null && pass < 2) continue;
          a = d.lon === null ? 0 : d.lon + yaw; sa = Math.sin(a); ca = Math.cos(a);
          len = 3 + (most - 3) * d.long + (pass === 2 && !small ? 5 * k : 0);
          ctx.moveTo(cx + sa * out, cy + ca * out); ctx.lineTo(cx + sa * (out + len), cy + ca * (out + len));
        }
        ctx.stroke();
      }
    }
    function drawGraticuleLines(isDark) {
      var brass = isDark ? "#b9bbc1" : "#66635a";
      var ice = isDark ? "#a9c4ee" : "#3d5f8f";
      var tau = Math.PI * 2;
      function curve(fn, col, w, a) {
        ctx.beginPath();
        var go = false;
        for (var i = 0; i <= 96; i++) {
          var s = project(fn(tau * i / 96));
          if (s[2] < 0) go = false;
          else { if (go) ctx.lineTo(s[0], s[1]); else ctx.moveTo(s[0], s[1]); go = true; }
        }
        ctx.strokeStyle = rgba(col, a);
        ctx.lineWidth = w;
        ctx.stroke();
      }
      /* a 30-degree graticule, the coordinates the bezel's degrees refer
         to, kept under the contours */
      for (var m = 0; m < 6; m++) {
        var a0 = m * Math.PI / 6, ca = Math.cos(a0), sa = Math.sin(a0);
        curve(function (t) { return [Math.cos(t) * sa, Math.sin(t), Math.cos(t) * ca]; },
              ice, m % 3 ? 0.5 : 0.75, m % 3 ? (isDark ? 0.17 : 0.2) : (isDark ? 0.26 : 0.3));
      }
      for (var p = -2; p <= 2; p++) {
        var lat = p * Math.PI / 6, cl = Math.cos(lat), sl = Math.sin(lat);
        curve(function (t) { return [cl * Math.sin(t), sl, cl * Math.cos(t)]; },
              p === 0 ? brass : ice, p === 0 ? 0.9 : 0.5, p === 0 ? 0.68 : (isDark ? 0.2 : 0.24));
      }
    }
    function drawDensityContours(isDark, small) {
      if (!contourLines) return;
      var metal = isDark ? "#b9bbc1" : "#66635a";
      var ice = isDark ? "#a9c4ee" : "#3d5f8f";
      var step = turning() && small ? 2 : 1;
      var dim = lensLit ? 0.46 : 0.6;
      for (var k = 1; k < contourLines.length; k += step) {
        var a = contourLines[k];
        if (!a || !a.length) continue;
        ctx.beginPath();
        for (var j = 0; j < a.length; j += 6) {
          var x0 = a[j], y0 = a[j + 1], v0 = a[j + 2], x1 = a[j + 3], y1 = a[j + 4], v1 = a[j + 5], b;
          var zr = v0 * _cy1 - x0 * _sy1, z0 = y0 * _sp1 + zr * _cp1;
          if (z0 < 0) continue;
          if (GL) {
            if (x0 * GX + y0 * GY + v0 * GZ > GC && (b = bend(x0, y0, v0))) { x0 = b[0]; y0 = b[1]; v0 = b[2]; zr = v0 * _cy1 - x0 * _sy1; }
            if (x1 * GX + y1 * GY + v1 * GZ > GC && (b = bend(x1, y1, v1))) { x1 = b[0]; y1 = b[1]; v1 = b[2]; }
          }
          var zs = v1 * _cy1 - x1 * _sy1;
          if (y1 * _sp1 + zs * _cp1 < -0.05) continue;
          ctx.moveTo(cx + (x0 * _cy1 + v0 * _sy1) * R, cy - (y0 * _cp1 - zr * _sp1) * R);
          ctx.lineTo(cx + (x1 * _cy1 + v1 * _sy1) * R, cy - (y1 * _cp1 - zs * _sp1) * R);
        }
        ctx.strokeStyle = rgba(k > 12 ? metal : ice, Math.min(1, dim * (0.22 + 0.018 * k) * (isDark ? 1 : 1.3)));
        ctx.lineWidth = k % 4 === 0 ? 0.98 : 0.68;
        ctx.stroke();
      }
    }
    /* The needle: from the piece that faces the reader to the foot of the
       ring, and on to its name under the globe. It is faintest where one
       piece gives way to the next, so each name comes with a click. */
    function drawNeedle(d, k, L) {
      var s = project(docs[d].c), ex = cx, ey = Math.min(H, cy + R * RO_K + (W < 530 ? 0 : 36));
      if (s[2] <= 0) return;
      var ux = ex - s[0], uy = ey - s[1], ul = Math.sqrt(ux * ux + uy * uy) || 1;
      ctx.strokeStyle = rgba(C.i, 0.25 + 0.7 * k);
      ctx.lineWidth = 1.15;
      ctx.beginPath();
      ctx.moveTo(s[0] + ux / ul * 6.5, s[1] + uy / ul * 6.5); ctx.lineTo(ex, ey);
      ctx.stroke();
      if (L) lampStroke(L, ctx.createLinearGradient(s[0], s[1], ex + ux * 0.1, ey + uy * 0.1), L.n, 5, 2);
      ctx.beginPath(); ctx.arc(s[0], s[1], 6.5, 0, Math.PI * 2);
      ctx.lineWidth = 1.3; ctx.stroke();
    }
    /* Which piece faces the reader: the one whose middle is nearest the
       middle of the globe, out of the chosen role's if a role is chosen.
       open is how fully it does: 1 when it stands in the middle, 0 where it
       is exactly as near as the next one, so one piece has closed before the
       next opens. It is a sum of where the globe stands and nothing else. */
    var faced = -1, open = 0;
    function face() {
      var ax = -Math.sin(yaw) * Math.cos(pitch), ay = Math.sin(pitch), az = Math.cos(yaw) * Math.cos(pitch);
      var a = -2, b = -2, at = -1;
      for (var i = 0; i < docs.length; i++) {
        if (lensLit && !lensLit[i]) continue;
        var c = docs[i].c, d = c[0] * ax + c[1] * ay + c[2] * az;
        if (d > a) { b = a; a = d; at = i; } else if (d > b) b = d;
      }
      faced = at;
      if (at < 0) { open = 0; return; }
      a = Math.acos(Math.min(1, a)); b = b < -1 ? Math.PI : Math.acos(Math.min(1, b));
      var o = (b - a) / Math.max(1e-6, b + a);
      if (a > 0.5) o *= Math.max(0, 1 - (a - 0.5) / 0.4);
      open = o * o * (3 - 2 * o);
    }
    /* The light. When the reader has turned the globe and it settles, light
       wells up from the piece it came to: from the piece's own point, out along
       its strokes to the rim of its circle and down the needle to its name, and
       dies away. Round the piece it falls on the globe as a lamp does on paper,
       and the air round the globe takes a little of it. It is a tint laid over
       what is drawn anyway, so that when it is gone the picture is the one that
       was there before. A second and a third in all, the first of it while the
       globe is still coming to rest. The next
       turn, or a scroll, puts it out in a tenth of a second.
         lamp  the piece that is lit, since when, where the page stood then, and
               since when it is being put out
         edge  while the globe runs on after the hand: which way, and how fast */
    var LAMP_MS = 1300, LAMP_LEAD = 0.22, DIM_MS = 120, lamp = null, edge = null, alone = false;
    function ease(v) { v = v < 0 ? 0 : v > 1 ? 1 : v; return v * v * (3 - 2 * v); }
    function strike(d) {
      var b = host.getBoundingClientRect();
      if (!lit || !docs[d] || b.bottom < 80 || b.top > innerHeight - 80) return;
      lamp = { d: d, t: performance.now(), y: scrollY, off: 0 };
      burn();
    }
    function dim() { if (lamp && !lamp.off) lamp.off = performance.now(); }
    /* the light as it stands: where its piece is drawn, how far out the rim is,
       how strong it is, and how far along the strokes and the needle it has run */
    function lampNow(isDark) {
      var t = performance.now(), u = (t - lamp.t) / LAMP_MS, a, c = docs[lamp.d].c, w = Math.max(0.06, docs[lamp.d].r || 0);
      a = ease(u / 0.24) * (1 - ease((u - 0.4) / 0.6)) * (lamp.off ? 1 - ease((t - lamp.off) / DIM_MS) : 1);
      if (!(a > 0.004)) return null;
      var up = Math.abs(c[1]) > 0.9 ? [1, 0, 0] : [0, 1, 0], s = project(c);
      if (s[2] < 0.1) return null;
      var e = nrm([up[1] * c[2] - up[2] * c[1], up[2] * c[0] - up[0] * c[2], up[0] * c[1] - up[1] * c[0]]), cw = Math.cos(w), sw = Math.sin(w);
      var q = project([c[0] * cw + e[0] * sw, c[1] * cw + e[1] * sw, c[2] * cw + e[2] * sw]), v = 1 - Math.min(1, u / 0.52);
      return { x: s[0], y: s[1], r: Math.max(12, Math.sqrt((q[0] - s[0]) * (q[0] - s[0]) + (q[1] - s[1]) * (q[1] - s[1]))),
               w: w, a: a, f: 1 - v * v * v, n: ease((u - 0.1) / 0.5), ink: isDark ? "#cfe0fb" : "#2f74d6", tint: isDark ? 0.3 : 0.27, pool: isDark ? 0.34 : 0.3 };
    }
    /* a stroke of light: strongest at its head, f of the way along, and paler
       behind it. The path is there already; a wide pale line and a narrow one
       are laid on it, and nothing is blurred. */
    function lampStroke(L, g, f, wide, narrow) {
      f = Math.max(0.01, f) * 0.9;
      g.addColorStop(0, rgba(L.ink, 0.35 * L.a)); g.addColorStop(f, rgba(L.ink, L.a)); g.addColorStop(Math.min(1, f + 0.1), rgba(L.ink, 0));
      ctx.save();
      ctx.lineJoin = ctx.lineCap = "round"; ctx.strokeStyle = g;
      ctx.globalAlpha = 0.24; ctx.lineWidth = wide; ctx.stroke();
      ctx.globalAlpha = 0.9; ctx.lineWidth = narrow; ctx.stroke();
      ctx.restore();
    }
    /* on the piece's ground, under its marks, and on the rim once it is there */
    function lampGround(L) {
      /* the pool: as wide as two fifths of the globe at least, and never off it */
      var p = Math.max(L.r * 2.6, R * 0.42) * (0.6 + 0.4 * L.f), o = ctx.createRadialGradient(L.x, L.y, 0, L.x, L.y, p), k = L.pool * L.a;
      o.addColorStop(0, rgba(L.ink, k)); o.addColorStop(0.3, rgba(L.ink, 0.6 * k)); o.addColorStop(0.6, rgba(L.ink, 0.22 * k)); o.addColorStop(1, rgba(L.ink, 0));
      ctx.save(); ctx.beginPath(); ctx.arc(cx, cy, R, 0, Math.PI * 2); ctx.clip();
      ctx.fillStyle = o; ctx.beginPath(); ctx.arc(L.x, L.y, p, 0, Math.PI * 2); ctx.fill(); ctx.restore();
      var far = Math.max(1, L.r * L.f), g = ctx.createRadialGradient(L.x, L.y, 0, L.x, L.y, far), rim = ease((L.f - 0.8) / 0.2) * L.a;
      g.addColorStop(0, rgba(L.ink, L.tint * L.a)); g.addColorStop(0.5, rgba(L.ink, 0.55 * L.tint * L.a));
      g.addColorStop(0.82, rgba(L.ink, 0.26 * L.tint * L.a)); g.addColorStop(1, rgba(L.ink, 0));
      ctx.fillStyle = g;
      ctx.beginPath(); ctx.arc(L.x, L.y, far, 0, Math.PI * 2); ctx.fill();
      if (rim > 0.01) { ring(docs[lamp.d].c, L.w, L.ink, 0.2 * rim, 6); ring(docs[lamp.d].c, L.w, L.ink, 0.8 * rim, 1.8); }
    }
    /* while the globe runs on, a faint light on the edge it is turning
       towards: the sliver between the limb and a circle set a little back. It
       goes with the speed, so it is gone when the globe stands. */
    function drawEdge(isDark) {
      var k = 0.35 * R, r0 = Math.sqrt(R * R + k * k), th = Math.atan2(edge.y, edge.x), b = Math.atan2(R, k);
      var x = cx - Math.cos(th) * k, y = cy - Math.sin(th) * k, g = ctx.createRadialGradient(x, y, r0, x, y, R + k);
      g.addColorStop(0, rgba(isDark ? "#cfe0fb" : "#2f74d6", 0)); g.addColorStop(1, rgba(isDark ? "#cfe0fb" : "#2f74d6", edge.a * (isDark ? 0.24 : 0.2)));
      ctx.fillStyle = g;
      ctx.beginPath(); ctx.arc(cx, cy, R, th - Math.PI / 2, th + Math.PI / 2); ctx.arc(x, y, r0, th + b, th - b, true); ctx.closePath(); ctx.fill();
    }
    function paint() {
      var horiz = isHorizon();
      cx = W / 2;
      cy = horiz ? (R * 1.13 + 12) : (H / 2);
      _cy1 = Math.cos(yaw); _sy1 = Math.sin(yaw);
      _cp1 = Math.cos(pitch); _sp1 = Math.sin(pitch);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, W, H);
      var isDark = dark();
      var small = W < 530;
      var ice = isDark ? "#a9c4ee" : "#3d5f8f";
      var cool = isDark ? "#5f7fb0" : "#5577a3";
      var sea = isDark ? "#141b28" : "#dde4ee";
      /* a scene's own piece while its scene is read, and otherwise the piece
         that faces the reader; a mark under the pointer comes before both */
      face();
      var scene = curDoc >= 0 && !mine, at = scene ? curDoc : faced;
      var hd = hover >= 0 && own.length ? own[hover] : at;
      var lk = hd === at && !scene ? open : 1;
      if (shut) shutNow();
      else if (faced >= 0) glassOver(faced, glass * open);
      else GL = 0;
      name(at);
      /* 1. The ring, a line to each piece */
      if (docs.length) drawRing(isDark, small, hd, lk);
      /* 2. Layered atmosphere halo to 1.13r */
      var cor = coronaNow(), L = lamp ? lampNow(isDark) : null, air = L ? L.a : 0;
      if (lit) {
        var ga = ctx.createRadialGradient(cx, cy, 0, cx, cy, R * 1.13);
        ga.addColorStop(0, sea);
        ga.addColorStop(0.884, rgbaArr(cor[0], isDark ? 0.1 + 0.2 * air : 0.12 + 0.18 * air));
        ga.addColorStop(0.93, rgbaArr(cor[1], 0.05 + 0.13 * air));
        ga.addColorStop(1, rgbaArr(cor[1], 0));
        ctx.fillStyle = ga;
        ctx.beginPath();
        ctx.arc(cx, cy, R * 1.13, 0, Math.PI * 2);
        ctx.fill();
        /* 3. Sphere body radial gradient */
        var gb = ctx.createRadialGradient(cx - R * 0.32, cy - R * 0.48, 0, cx - R * 0.32, cy - R * 0.48, R * 1.55);
        if (isDark) {
          gb.addColorStop(0, "#27334a");
          gb.addColorStop(0.42, "#161d2b");
          gb.addColorStop(0.84, "#0c1017");
          gb.addColorStop(1, "#1a2335");
        } else {
          gb.addColorStop(0, "#fffefb");
          gb.addColorStop(0.56, "#eeeae0");
          gb.addColorStop(0.88, "#dfe3ea");
          gb.addColorStop(1, "#bcc7d6");
        }
        ctx.fillStyle = gb;
        ctx.beginPath();
        ctx.arc(cx, cy, R, 0, Math.PI * 2);
        ctx.fill();
      }
      var chordP = 1;
      if (chordT0) {
        var cp = damped((performance.now() - chordT0) / 1000, CHORD_W);
        if (cp >= 0.995) { cp = 1; chordT0 = 0; }
        if (hd === curDoc && scene) chordP = cp;
      }
      /* 4. Clipped interior: back marks (0.24 alpha), graticule, zone parallels,
            density contours, discs, chords, wavefront, near marks, rim shade */
      ctx.save();
      ctx.beginPath();
      ctx.arc(cx, cy, R, 0, Math.PI * 2);
      ctx.clip();

      /* Back-hemisphere marks at 0.24 alpha */
      ctx.strokeStyle = rgba(ice, 0.24);
      ctx.lineWidth = 0.65;
      ctx.beginPath();
      for (var bi = 0; bi < pts.length; bi++) {
        var bp = pts[bi], px = bp.x, py = bp.y, pz = bp.z, bb = GL && bp.k !== "t" ? bend(px, py, pz) : null;
        SG[bi] = bb ? gk : 1;
        if (bb) { px = bb[0]; py = bb[1]; pz = bb[2]; }
        var bx1 = px * _cy1 + pz * _sy1;
        var bz1 = -px * _sy1 + pz * _cy1;
        var by2 = py * _cp1 - bz1 * _sp1;
        var bz2 = py * _sp1 + bz1 * _cp1;
        var bsx = cx + bx1 * R, bsy = cy - by2 * R;
        SX[bi] = bsx; SY[bi] = bsy; SZ[bi] = bz2;
        if (bz2 < 0) {
          ctx.moveTo(bsx + 1, bsy);
          ctx.arc(bsx, bsy, 1, 0, Math.PI * 2);
        }
      }
      ctx.stroke();

      drawGraticuleLines(isDark);
      drawTargetAxes(hover, hd);
      for (var zi = 0; zi < zonesY.length; zi++) {
        ring([0, 1, 0], Math.acos(zonesY[zi]), isDark ? "#b9bbc1" : "#66635a", isDark ? 0.55 : 0.48, 0.9, [3, 4]);
      }
      drawDensityContours(isDark, small);

      for (var di = 0; di < docs.length; di++) {
        var dd = docs[di];
        if (!(dd.r > 0) || di === hd) continue;
        if (lensLit && lensLit[di]) {
          ring(dd.c, dd.r, C.i, isDark ? 0.22 : 0.18, 4.2);
          ring(dd.c, dd.r, C.i, isDark ? 0.68 : 0.55, 1.2);
        }
        else ring(dd.c, dd.r, C.k, lensLit ? (isDark ? 0.08 : 0.07) : (isDark ? 0.16 : 0.13), 0.9);
      }
      if (hd >= 0 && docs[hd] && docs[hd].r > 0) {
        ring(docs[hd].c, docs[hd].r, C.l, (isDark ? 0.16 : 0.13) * lk, 5);
        ring(docs[hd].c, docs[hd].r, C.l, 0.2 + 0.68 * lk, 1.1);
      }
      if (L) lampGround(L);
      var drawn = 0;
      /* the links of the piece that faces the reader reach out as it opens */
      if (hd === at && !scene) chordP = lk;
      if (hd >= 0 && docs[hd] && chordP > 0.03) {
        var D = docs[hd];
        for (var lc = 0; lc < D.lk.length; lc++) {
          if (drawChord(D, D.lk[lc].g, D.lk[lc].out, D.lk[lc].into, chordP)) drawn++;
        }
      } else if (lensLit && hd < 0) {
        for (var ci = 0; ci < docs.length; ci++) {
          if (!lensLit[ci]) continue;
          var LD = docs[ci];
          for (var lj = 0; lj < LD.lk.length; lj++) {
            var other = LD.lk[lj].g, oi = docs.indexOf(other);
            if (oi > ci && lensLit[oi]) {
              if (drawChord(LD, other, LD.lk[lj].out, LD.lk[lj].into, 1)) drawn++;
            }
          }
        }
      }
      if (hd >= 0 || lensLit) host.setAttribute("data-chords", drawn); else host.removeAttribute("data-chords");
      var waveP = 1, waveC = null;
      if (waveT0) {
        waveP = reducedM ? 1 : Math.min(1, (performance.now() - waveT0) / 480);
        if (waveP >= 1) waveT0 = 0;
        if (lensFirst >= 0 && docs[lensFirst]) waveC = docs[lensFirst].c;
      }
      if (waveC && waveP < 1) {
        ring(waveC, waveP * Math.PI, C.i, isDark ? 0.58 : 0.52, 1.15);
      }

      /* The thread: one line through the piece's sections in the order they
         are read, the first at its middle and the last at its rim. It is
         drawn out as the piece opens and taken in as it closes. */
      if (hd >= 0 && firstMark[hd] !== undefined && docs[hd].marks > 2 && lk > 0.02) {
        var m0 = firstMark[hd], ml = (docs[hd].marks - 1) * lk, mi, mf;
        ctx.beginPath();
        ctx.moveTo(SX[m0], SY[m0]);
        for (mi = 1; mi <= Math.ceil(ml); mi++) {
          mf = Math.min(1, ml - mi + 1);
          if (SZ[m0 + mi] < 0 || SZ[m0 + mi - 1] < 0) { ctx.moveTo(SX[m0 + mi], SY[m0 + mi]); continue; }
          ctx.lineTo(SX[m0 + mi - 1] + (SX[m0 + mi] - SX[m0 + mi - 1]) * mf, SY[m0 + mi - 1] + (SY[m0 + mi] - SY[m0 + mi - 1]) * mf);
        }
        ctx.strokeStyle = rgba(C.i, (isDark ? 0.62 : 0.55) / (1 + docs[hd].marks / 90));
        ctx.lineWidth = 0.8;
        ctx.stroke();
        if (L && hd === lamp.d) lampStroke(L, ctx.createRadialGradient(L.x, L.y, 0, L.x, L.y, L.r * 1.1), L.f, 4.5, 1.7);
      }

      /* Near-hemisphere marks (and live visible mark count) */
      var inView = 0;
      for (var i = 0; i < pts.length; i++) {
        var z2 = SZ[i];
        if (z2 < 0) continue;
        var p = pts[i], sx = SX[i], sy = SY[i];
        if (sx >= 0 && sx <= W && sy >= 0 && sy <= H) inView++;
        var t = (z2 + 1) / 2;
        var q = (t * 12) | 0;
        var rad = (BAND_R[p.b] + 1.5 * t) * S * (1 + (SG[i] - 1) * 0.2);
        var kin = hd >= 0 && own[i] === hd, full = false;
        if (lensLit) {
          if (lensLit[own[i]]) {
            if (waveC && waveP < 1) {
              var pv = nrm([p.x, p.y, p.z]);
              var ang = Math.acos(Math.max(-1, Math.min(1, pv[0] * waveC[0] + pv[1] * waveC[1] + pv[2] * waveC[2])));
              if (ang > waveP * Math.PI) { q = Math.max(0, ((q / 4) | 0) - 1); rad *= 0.8; }
              else { q = Math.min(12, q + 3); full = true; }
            } else { q = Math.min(12, q + 3); full = true; }
          }
          else { q = Math.max(0, ((q / 4) | 0) - 1); rad *= 0.8; }
        }
        if (kin) { q = Math.min(12, q + Math.round(4 * lk)); rad += 0.6 * S * lk; }
        if (i === hover) rad += 2.4;
        var foreshort = Math.max(0.22, Math.abs(z2));
        var rot = Math.atan2(sy - cy, sx - cx);
        ctx.beginPath();
        ctx.ellipse(sx, sy, rad, rad * foreshort, rot, 0, Math.PI * 2);
        if (p.k === "c") {
          ctx.strokeStyle = full ? litTone("c") : tone("c", q);
          ctx.lineWidth = Math.max(1, 0.9 * S);
          ctx.stroke();
        } else {
          ctx.fillStyle = full ? litTone(p.k) : tone(p.k, q);
          ctx.fill();
        }
        if (kin && hover >= 0) {
          ctx.beginPath();
          ctx.ellipse(sx, sy, rad + 2.2, (rad + 2.2) * foreshort, rot, 0, Math.PI * 2);
          ctx.strokeStyle = rgba(C.l, (0.28 + 0.35 * t) * lk); ctx.lineWidth = 1; ctx.stroke();
        }
        if (i === hover) {
          ctx.beginPath();
          ctx.ellipse(sx, sy, rad + 4.5, (rad + 4.5) * foreshort, rot, 0, Math.PI * 2);
          ctx.strokeStyle = C.k; ctx.lineWidth = 1; ctx.stroke();
        }
      }

      /* Document centres: a point of the accent's own light */
      var brassCore = isDark ? "#b2ccf5" : "#14509b";
      for (var si2 = 0; si2 < docs.length; si2++) {
        var sd = docs[si2];
        var isStarLit = lensLit ? !!lensLit[si2] : (sd.r > 0.14 || si2 === hd);
        if (!isStarLit && si2 !== hd) continue;
        var sp = project(sd.c);
        if (sp[2] <= 0.04) continue;
        var haloR = (si2 === hd ? 11 : lensLit ? 7.5 : 5) * Math.max(0.75, S);
        var gh = ctx.createRadialGradient(sp[0], sp[1], 0, sp[0], sp[1], haloR);
        gh.addColorStop(0, rgba(brassCore, isDark ? (si2 === hd ? 0.7 : lensLit ? 0.4 : 0.2) : (si2 === hd ? 0.46 : lensLit ? 0.3 : 0.16)));
        gh.addColorStop(0.38, rgba(brassCore, isDark ? 0.18 : 0.12));
        gh.addColorStop(1, rgba(brassCore, 0));
        ctx.fillStyle = gh;
        ctx.beginPath();
        ctx.arc(sp[0], sp[1], haloR, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = isDark ? "#f3f3f0" : "#0d3a73";
        ctx.beginPath();
        ctx.arc(sp[0], sp[1], si2 === hd ? 2.1 : 1.3, 0, Math.PI * 2);
        ctx.fill();
      }

      /* Rim shade 0.84r..r inside clip */
      var gr = ctx.createRadialGradient(cx, cy, 0, cx, cy, R);
      gr.addColorStop(0, rgba(cool, 0));
      gr.addColorStop(0.84, rgba(cool, 0));
      gr.addColorStop(0.975, rgba(ice, 0.05));
      gr.addColorStop(1, rgba(ice, 0.16));
      ctx.fillStyle = gr;
      ctx.beginPath();
      ctx.arc(cx, cy, R, 0, Math.PI * 2);
      ctx.fill();
      if (edge && lit) drawEdge(isDark);
      ctx.restore();

      /* 5. Crisp limb stroke at r + hairline at r+2 */
      ctx.strokeStyle = rgba(ice, 0.62);
      ctx.lineWidth = 1;
      ctx.beginPath(); ctx.arc(cx, cy, R, 0, Math.PI * 2); ctx.stroke();
      ctx.strokeStyle = rgba(ice, 0.28);
      ctx.lineWidth = 0.5;
      ctx.beginPath(); ctx.arc(cx, cy, R + 2, 0, Math.PI * 2); ctx.stroke();

      /* 6. The needle, from the piece that faces the reader to its name */
      if (at >= 0 && !scene) drawNeedle(at, open, L && at === lamp.d ? L : null);
      /* the light alone has moved: the globe stands where it last said it does */
      if (alone) return;

      host.setAttribute("data-inview", String(inView));
      /* on its way to the rail the labels are hidden (site.css), and finding them their places is the
         longest sum here: it waits until the globe is back on the first screen */
      if (!turning() && railState !== "railing") placeBeacons();
      host.setAttribute("data-yaw", yaw.toFixed(3));
      host.setAttribute("data-pitch", pitch.toFixed(3));
      if (host.__moved) host.__moved();
    }
    /* The beacons, placed after the paint that just happened. Each label
       sits in the plate's open margin, clear of the ring and of the needle,
       and is joined to its document by an elbow leader: a radial limb from
       the mark out past the ring, then a run to a short shelf at the
       label's edge. Every order of the labels is tried, each
       placed at the nearest free slot whose leader crosses no other leader
       or label, and the shortest total wins; a label keeps its slot while
       it is still nearly the best, so a turning sphere does not shuffle
       them. A document on the far side is named at the limb, with a tick
       across the rim and a dashed leader. Nothing here schedules a frame. */
    /* the role section in view, as the scroll last found it; -1 is none */
    var curEx = -1;
    /* P1-2 cross-gutter tie-out leader: SVG overlay on .home linking
       the active ledger row's figure to the finding mark on the sphere. Drawn
       only on lens change, settle, resize and scroll (zero idle rAF). */
    function placeBeacons() {
      if (!bcn.length) return;
      var k, b;
      var op = bcnLayer.offsetParent;
      if (op) {
        var hr = host.getBoundingClientRect(), or = op.getBoundingClientRect();
        bcnLayer.style.top = Math.round(hr.top - or.top) + "px";
        bcnLayer.style.left = Math.round(hr.left - or.left) + "px";
        bcnLayer.style.marginLeft = "0px";
      }
      if (bcnW !== W || bcnH !== H) {
        bcnLayer.style.width = W + "px"; bcnLayer.style.height = H + "px";
        for (k = 0; k < bcn.length; k++) { bcn[k].w = bcn[k].el.offsetWidth || 28; bcn[k].h = bcn[k].el.offsetHeight || 24; }
        bcnW = W; bcnH = H;
      }
      var Ro = R * RO_K, Rb = Ro + RN_OFF + 7, Rclear = Ro + 22, M = 4, STEP = 8, SHELF = 10;
      var deg = Math.PI / 180;
      var brassL = indexInk();
      /* the needle runs from the foot of the ring down to the name */
      function bearingBlocked(t) { return Math.abs(((t % 360) + 360) % 360 - 180) < 9; }
      var obst = [{ x: cx - 6, y: cy + Ro, w: 12, h: Math.max(1, H - cy - Ro) }];
      /* and the name stands a little way up into the plate */
      if (W >= 530) obst.push({ x: cx - 250, y: H - 30, w: 500, h: 40 });
      function boxClear(x, y, w, h) {
        if (x < M - 0.5 || y < M - 0.5 || x + w > W - M + 0.5 || y + h > H - M + 0.5) return false;
        var nx = Math.max(x, Math.min(cx, x + w)), ny = Math.max(y, Math.min(cy, y + h));
        if ((nx - cx) * (nx - cx) + (ny - cy) * (ny - cy) < Rclear * Rclear) return false;
        for (var oi = 0; oi < obst.length; oi++) {
          var o = obst[oi];
          if (x < o.x + o.w + 3 && x + w + 3 > o.x && y < o.y + o.h + 3 && y + h + 3 > o.y) return false;
        }
        return true;
      }
      function segDist(p, q) {
        var vx = q[0] - p[0], vy = q[1] - p[1], l2 = vx * vx + vy * vy || 1;
        var tt = Math.max(0, Math.min(1, ((cx - p[0]) * vx + (cy - p[1]) * vy) / l2));
        return Math.hypot(p[0] + vx * tt - cx, p[1] + vy * tt - cy);
      }
      function cross(a, b2, c, d) {
        function o(p, q, r) { return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]); }
        return o(a, b2, c) * o(a, b2, d) < 0 && o(c, d, a) * o(c, d, b2) < 0;
      }
      function segHitsBox(p, q, bx) {
        var x0 = bx.x - 2, y0 = bx.y - 2, x1 = bx.x + bx.w + 2, y1 = bx.y + bx.h + 2;
        if (Math.max(p[0], q[0]) < x0 || Math.min(p[0], q[0]) > x1 || Math.max(p[1], q[1]) < y0 || Math.min(p[1], q[1]) > y1) return false;
        if (p[0] > x0 && p[0] < x1 && p[1] > y0 && p[1] < y1) return true;
        var c4 = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
        for (var e = 0; e < 4; e++) if (cross(p, q, c4[e], c4[(e + 1) & 3])) return true;
        return false;
      }
      /* the anchor and the break outside the numerals for each beacon */
      var geo = [];
      for (k = 0; k < bcn.length; k++) {
        b = bcn[k];
        var s = project(docs[b.doc].c);
        var dx = s[0] - cx, dy = s[1] - cy, far = s[2] < 0;
        var t = dx * dx + dy * dy > 1 ? (Math.atan2(dx, -dy) / deg + 360) % 360 : 315;
        var ax = far ? cx + Math.sin(t * deg) * R : s[0], ay = far ? cy - Math.cos(t * deg) * R : s[1];
        /* the bearings the limb may leave the bezel on: the mark's own when
           it is clear, else the nearest clear one each way, and one more
           a few degrees on, so two marks at one bearing can part */
        var opts = [];
        if (!bearingBlocked(t)) opts.push(t);
        for (var sgn = -1; sgn <= 1; sgn += 2) {
          for (var st = 1; st < 40; st++) {
            if (!bearingBlocked(t + sgn * st)) {
              opts.push(t + sgn * st);
              if (!bearingBlocked(t + sgn * (st + 5))) opts.push(t + sgn * (st + 5));
              break;
            }
          }
        }
        geo.push({ a: [ax, ay], far: far, t: t, dirs: opts.map(function (tb) { return [Math.sin(tb * deg), -Math.cos(tb * deg)]; }) });
      }
      /* the fallback for a label no near bearing can reach: a limb that
         stays within thirty degrees of the mark so it never slashes across the disc */
      var geoWide = geo.map(function (g) {
        var wide = [];
        for (var wd = -30; wd <= 30; wd += 3) if (!bearingBlocked(g.t + wd)) wide.push([Math.sin((g.t + wd) * deg), -Math.cos((g.t + wd) * deg)]);
        return { a: g.a, far: g.far, t: g.t, dirs: wide };
      });
      /* the slots: every position along the plate's four edges, and its corners */
      function slots(w, h) {
        var out = [], x, y;
        for (x = M; x <= W - w - M; x += STEP) { out.push([x, M]); out.push([x, H - h - M]); }
        out.push([W - w - M, M]); out.push([W - w - M, H - h - M]);
        for (y = M + STEP; y <= H - h - M; y += STEP) { out.push([M, y]); out.push([W - w - M, y]); }
        out.push([M, H - h - M]);
        /* tall expanded dialog: extra rows in the open bands above and below the bezel */
        if (H > W * 1.05) {
          var rowStep = Math.max(STEP, Math.floor((W - w - 2 * M) / 3));
          var yTop2 = M + h + 6;
          var yBot2 = H - 2 * h - M - 6;
          for (x = M; x <= W - w - M; x += rowStep) {
            out.push([x, M]);
            out.push([x, H - h - M]);
            if (yTop2 + h < cy - R) out.push([x, yTop2]);
            if (yBot2 > cy + R) out.push([x, yBot2]);
          }
          out.push([W - w - M, M]);
          out.push([W - w - M, H - h - M]);
        }
        return out.filter(function (c) { return boxClear(c[0], c[1], w, h); });
      }
      /* the leader to a label: the radial limb, extended if it must be
         before the label can be seen past the ring, then a run to a short
         shelf meeting the label square on, at its side or at its foot */
      function route(g, x, y, w, h) {
        var best = null;
        for (var di = 0; di < g.dirs.length; di++) {
          var r1 = routeVia(g, g.dirs[di][0], g.dirs[di][1], x, y, w, h);
          if (r1 && (!best || r1.len < best.len)) best = r1;
        }
        return best;
      }
      function routeVia(g, dirx, diry, x, y, w, h) {
        var best = null, p0 = [cx + dirx * Rb, cy + diry * Rb];
        var ends = [];
        var right = x + w / 2 >= cx;
        var sideX = right ? x : x + w, sideSh = right ? -SHELF : SHELF;
        ends.push([[sideX, y + h / 2], [sideSh, 0]]);
        if (y + h < cy) ends.push([[sideX, y + Math.min(10, h * 0.3)], [sideSh, 0]]);
        else if (y > cy) ends.push([[sideX, y + Math.max(h - 10, h * 0.7)], [sideSh, 0]]);
        var fx = Math.max(x + 10, Math.min(x + w - 10, p0[0]));
        if (y + h < cy) ends.push([[fx, y + h], [0, SHELF]]);
        else if (y > cy) ends.push([[fx, y], [0, -SHELF]]);
        var angDiff = Math.abs(((Math.atan2(dirx, -diry) / deg - g.t) % 360 + 540) % 360 - 180);
        for (var ext = 0; ext <= 44; ext += 10) {
          var p = [cx + dirx * (Rb + ext), cy + diry * (Rb + ext)];
          if (p[0] < M || p[0] > W - M || p[1] < M || p[1] > H - M) break;
          for (var ei = 0; ei < ends.length; ei++) {
            var e = ends[ei][0], sh = [e[0] + ends[ei][1][0], e[1] + ends[ei][1][1]];
            if (segDist(p, sh) < Ro + 4 || segDist(sh, e) < Ro + 4) continue;
            var bad = false;
            for (var oi = 0; oi < obst.length && !bad; oi++) {
              if (segHitsBox(p, sh, obst[oi]) || segHitsBox(sh, e, obst[oi])) bad = true;
              if (ext && segHitsBox(p0, p, obst[oi])) bad = true;
            }
            if (bad) continue;
            if (segHitsBox(p, sh, { x: x + 3, y: y + 3, w: w - 6, h: h - 6 })) continue;
            /* a limb that leans off its mark's own bearing costs more, keeping limbs radial */
            var len = Math.hypot(p[0] - g.a[0], p[1] - g.a[1]) + Math.hypot(sh[0] - p[0], sh[1] - p[1]) + SHELF
              + 3.2 * angDiff;
            if (!best || len < best.len) best = { segs: [[g.a, p], [p, sh], [sh, e]], len: len };
          }
          if (best) break;
        }
        return best;
      }
      var cand = bcn.map(function (bb) { return slots(bb.w, bb.h); });
      var orders = [[0]];
      for (k = 1; k < bcn.length; k++) {
        var nx2 = [];
        for (var oi = 0; oi < orders.length; oi++) for (var at = 0; at <= k; at++) {
          var o2 = orders[oi].slice(); o2.splice(at, 0, k); nx2.push(o2);
        }
        orders = nx2.length > 120 ? [orders[0].concat([k])] : nx2;
      }
      var bestPlan = null, bestCost = Infinity;
      for (var oj = 0; oj < orders.length; oj++) {
        var plan = [], cost = 0;
        for (var oq = 0; oq < orders[oj].length; oq++) {
          var bi = orders[oj][oq], bb = bcn[bi], pick = null, pickCost = Infinity;
          for (var tier = 0; tier < 2 && !pick; tier++) {
          var gg = tier ? geoWide[bi] : geo[bi];
          for (var ci = 0; ci < cand[bi].length; ci++) {
            var cx0 = cand[bi][ci][0], cy0 = cand[bi][ci][1];
            var box = { x: cx0, y: cy0, w: bb.w, h: bb.h }, clash = false, pj;
            for (pj = 0; pj < plan.length && !clash; pj++) {
              var ob = plan[pj].box;
              if (cx0 < ob.x + ob.w + 6 && cx0 + bb.w + 6 > ob.x && cy0 < ob.y + ob.h + 6 && cy0 + bb.h + 6 > ob.y) clash = true;
            }
            if (clash) continue;
            var rt = route(gg, cx0, cy0, bb.w, bb.h);
            if (!rt) continue;
            for (pj = 0; pj < plan.length && !clash; pj++) {
              for (var s1 = 0; s1 < 3 && !clash; s1++) {
                if (segHitsBox(rt.segs[s1][0], rt.segs[s1][1], plan[pj].box) && s1 > 0) clash = true;
                if (segHitsBox(plan[pj].segs[s1][0], plan[pj].segs[s1][1], box) && s1 > 0) clash = true;
                for (var s2 = 0; s2 < 3 && !clash; s2++) if (cross(rt.segs[s1][0], rt.segs[s1][1], plan[pj].segs[s2][0], plan[pj].segs[s2][1])) clash = true;
              }
            }
            for (pj = 0; pj < plan.length && !clash; pj++) {
              if (Math.hypot(rt.segs[0][1][0] - plan[pj].segs[0][1][0], rt.segs[0][1][1] - plan[pj].segs[0][1][1]) < 14) clash = true;
            }
            if (clash) continue;
            var c1 = rt.len - (bb.slot && Math.abs(bb.slot[0] - cx0) < STEP * 1.5 && Math.abs(bb.slot[1] - cy0) < STEP * 1.5 ? 40 : 0);
            if (c1 < pickCost) { pickCost = c1; pick = { box: box, segs: rt.segs, bi: bi }; }
          }
          }
          if (!pick) { cost += 5000; continue; }
          plan.push(pick); cost += pickCost;
        }
        if (cost < bestCost) { bestCost = cost; bestPlan = plan; }
      }
      bestPlan = bestPlan || [];
      /* a label no clean leader can reach still takes a free slot in the
         margin, with the shortest leader that reaches it */
      for (k = 0; k < bcn.length; k++) {
        var have = false;
        for (var ph = 0; ph < bestPlan.length; ph++) if (bestPlan[ph].bi === k) have = true;
        if (have) continue;
        var fb = null, fbl = Infinity, gw = geoWide[k];
        for (var fi = 0; fi < cand[k].length; fi++) {
          var fx0 = cand[k][fi][0], fy0 = cand[k][fi][1], free = true;
          for (var fp = 0; fp < bestPlan.length && free; fp++) {
            var fo = bestPlan[fp].box;
            if (fx0 < fo.x + fo.w + 6 && fx0 + bcn[k].w + 6 > fo.x && fy0 < fo.y + fo.h + 6 && fy0 + bcn[k].h + 6 > fo.y) free = false;
          }
          if (!free) continue;
          var fr = route(gw, fx0, fy0, bcn[k].w, bcn[k].h);
          var fl = fr ? fr.len : 1e4 + Math.hypot(fx0 - geo[k].a[0], fy0 - geo[k].a[1]);
          if (fr) for (var fq = 0; fq < bestPlan.length; fq++) {
            var os = bestPlan[fq].segs;
            if (!os) continue;
            for (var f1 = 0; f1 < 3; f1++) for (var f2 = 0; f2 < 3; f2++) if (cross(fr.segs[f1][0], fr.segs[f1][1], os[f2][0], os[f2][1])) fl += 3000;
          }
          if (fl < fbl) { fbl = fl; fb = { box: { x: fx0, y: fy0, w: bcn[k].w, h: bcn[k].h }, segs: fr ? fr.segs : null, bi: k }; }
        }
        if (fb) bestPlan.push(fb);
      }
      var n = 0;
      ctx.save();
      for (k = 0; k < bcn.length; k++) {
        b = bcn[k];
        var pl = null;
        for (var pk = 0; pk < bestPlan.length; pk++) if (bestPlan[pk].bi === k) pl = bestPlan[pk];
        if (!pl) {
          /* No clean leader reached a slot. Keep the label inside the plate,
             off every label already placed, and clear of the disc when a
             clear band exists. A shared corner stacks the labels. */
          var taken = [];
          for (var tb = 0; tb < bestPlan.length; tb++) taken.push(bestPlan[tb].box);
          for (var tk = 0; tk < k; tk++) {
            if (bcn[tk].slot) taken.push({ x: bcn[tk].slot[0], y: bcn[tk].slot[1], w: bcn[tk].w, h: bcn[tk].h });
          }
          var fx = M, fyPick = null;
          for (var pass = 0; pass < 2 && fyPick == null; pass++) {
            var xs = [M, Math.max(M, W - b.w - M)];
            for (var xi = 0; xi < xs.length && fyPick == null; xi++) {
              for (var yy = M; yy <= H - b.h - M + 0.5; yy += 6) {
                var clashT = false;
                for (var ti = 0; ti < taken.length && !clashT; ti++) {
                  var ob = taken[ti];
                  if (xs[xi] < ob.x + ob.w + 6 && xs[xi] + b.w + 6 > ob.x && yy < ob.y + ob.h + 6 && yy + b.h + 6 > ob.y) clashT = true;
                }
                if (clashT) continue;
                if (pass === 0 && !boxClear(xs[xi], yy, b.w, b.h)) continue;
                if (xs[xi] < M - 0.5 || yy < M - 0.5 || xs[xi] + b.w > W - M + 0.5 || yy + b.h > H - M + 0.5) continue;
                fx = xs[xi]; fyPick = yy; break;
              }
            }
          }
          if (fyPick == null) fyPick = Math.min(H - b.h - M, M + k * (b.h + 6));
          b.slot = [fx, fyPick];
          b.el.style.transform = "translate(" + Math.round(fx) + "px," + Math.round(fyPick) + "px)";
          continue;
        }
        b.slot = [pl.box.x, pl.box.y];
        var g2 = geo[k];
        b.el.style.transform = "translate(" + Math.round(pl.box.x) + "px," + Math.round(pl.box.y) + "px)";
        if (!pl.segs) continue;
        ctx.strokeStyle = rgba(brassL, DK ? 0.85 : 0.8);
        ctx.lineWidth = 0.95;
        if (g2.far) ctx.setLineDash([2, 3]);
        ctx.beginPath();
        ctx.moveTo(pl.segs[0][0][0], pl.segs[0][0][1]);
        for (var sg = 0; sg < 3; sg++) ctx.lineTo(pl.segs[sg][1][0], pl.segs[sg][1][1]);
        ctx.stroke();
        ctx.setLineDash([]);
        ctx.beginPath();
        if (g2.far) {
          var tx = Math.cos(g2.t * deg) * 4, ty = Math.sin(g2.t * deg) * 4;
          ctx.moveTo(g2.a[0] - tx, g2.a[1] - ty); ctx.lineTo(g2.a[0] + tx, g2.a[1] + ty);
          ctx.strokeStyle = brassL; ctx.lineWidth = 1.4; ctx.stroke();
        } else {
          ctx.arc(g2.a[0], g2.a[1], 2.5, 0, Math.PI * 2);
          ctx.fillStyle = brassL; ctx.fill();
        }
        b.el.style.transform = "translate(" + Math.round(pl.box.x) + "px," + Math.round(pl.box.y) + "px)";
        if (b.far !== g2.far) { b.far = g2.far; b.el.classList.toggle("far", g2.far); b.el.setAttribute("data-far", g2.far ? "1" : "0"); }
        n++;
      }
      ctx.restore();
      if (n !== bcnPlaced) { bcnPlaced = n; host.setAttribute("data-beacons", n); }
    }
    /* the nearest front-facing mark within reach of the pointer */
    function hit(mx, my) {
      var best = -1, bd = 16 * 16;
      for (var i = 0; i < pts.length; i++) {
        if (SZ[i] <= 0) continue;
        var dx = SX[i] - mx, dy = SY[i] - my, d = dx * dx + dy * dy;
        if (d < bd) { bd = d; best = i; }
      }
      return best;
    }
    function placeCard() {
      if (!card || hover < 0) return;
      var w = card.offsetWidth || 240, h = card.offsetHeight || 50;
      var x = SX[hover] + 16, y = SY[hover] - h / 2;
      if (x + w > W - 4) x = SX[hover] - w - 16;
      /* never off the box: a mark near the limb puts the card beside the
         sphere on whichever side has room, clamped inside the canvas */
      x = Math.max(4, Math.min(W - w - 4, x));
      y = Math.max(4, Math.min(H - h - 4, y));
      card.style.transform = "translate(" + Math.round(x) + "px," + Math.round(y) + "px)";
    }
    /* Pointing at a lit document rules its row in the lens card, and lights
       its beacon: both say which of the pieces to open first is pointed at. */
    function markRow(hd) {
      var u = hd >= 0 && lensLit && lensLit[hd] && docs[hd] ? docs[hd].u : null, r, want;
      for (r = 0; r < flagLinks.length; r++) {
        want = flagLinks[r].getAttribute("href") === u;
        var li = flagLinks[r].parentNode;
        if (li.classList.contains("on") !== want) li.classList.toggle("on", want);
      }
      for (r = 0; r < bcn.length; r++) {
        want = bcn[r].doc === hd && u !== null;
        if (bcn[r].el.classList.contains("on") !== want) bcn[r].el.classList.toggle("on", want);
      }
    }
    function setHover(i) {
      if (i === hover) { if (card && i >= 0) card.hidden = false; return; }
      hover = i;
      var hd = i >= 0 && own.length ? own[i] : -1;
      markRow(hd < 0 || !docs[hd] ? -1 : hd);
      if (hd < 0 || !docs[hd]) {
        hover = -1;
        if (card) card.hidden = true;
        host.removeAttribute("data-doc");
        host.style.cursor = fine ? "grab" : "";
        paint();
        return;
      }
      var D = docs[hd];
      if (cardT) { cardT.textContent = D.n; if (D.u) cardT.setAttribute("href", D.u); }
      if (cardD) cardD.textContent = D.card || D.say;
      if (card) card.hidden = false;
      host.setAttribute("data-doc", D.t);
      host.style.cursor = "pointer";
      if (corT0) kick(); else paint();
      placeCard();
    }

    /* The other way: hovering or focusing a piece to open first, in the lens
       card or as a beacon, points at its document through the same hover
       path a mark under the pointer takes, so its disc and chords are drawn
       and its card shows; leaving it lets go. One paint per change. */
    function bindPoint(a) {
      var d = docAt[a.getAttribute("href")];
      if (d === undefined || firstMark[d] === undefined) return;
      var on = function () { if (!turning()) setHover(firstMark[d]); };
      var off = function () { if (hover >= 0 && own[hover] === d) setHover(-1); };
      a.addEventListener("mouseenter", on); a.addEventListener("mouseleave", off);
      a.addEventListener("focus", on); a.addEventListener("blur", off);
    }
    if (docs.length) {
      for (var fl = 0; fl < flagLinks.length; fl++) bindPoint(flagLinks[fl]);
      if (bcnLayer) { var bl = bcnLayer.querySelectorAll("a.bcn"); for (var bj = 0; bj < bl.length; bj++) bindPoint(bl[bj]); }
    }

    /* Idle contract, the same one the Atlas keeps: the sphere paints once
       when the main thread is free and then draws nothing until the reader
       turns it, points at it, chooses a role or scrolls to another scene.
       Each of those ends, and with it the frames; the light a turn ends in is
       the last of them, and is out within a second.

       The globe in the hand. The place the reader takes hold of stays under
       the hand. Let go, the globe runs on at the hand's own speed, slows,
       and comes to rest on a piece: the one nearest to where it was going
       anyway, chosen at that moment, so there is one movement and it never
       turns back. The piece is named under the globe, with what it says and
       a way to open it. */
    var raf = 0, asked = false, lastT = 0, movedT = 0;
    /* grip: what the hand holds. flight: the one movement after it. shut: the
       glass that closes while either begins. mine: the reader has turned the
       globe away from the scene being read. waits: a finger that has touched
       the globe and has not yet said whether it turns it or scrolls the page */
    var grip = null, flight = null, shut = null, SHUT_MS = 150, glass = 1, mine = false, waits = null, preview = null, landing = false;
    function turning() { return !!flight || !!(grip && grip.moved); }
    /* the camera's spring, which the scenes use: the target the descent
       sets, the velocity it carries, and whether it is still settling. The
       step is the exact solution of a critically damped spring over dt, so
       it is stable at any frame rate and never overshoots. */
    var sYawT = null, sPitchT = null, sVy = 0, sVp = 0, springOn = false;
    var waveT0 = 0;
    /* at rest means under a third of a pixel at the limb, and moving slower
       than the eye can follow; finer than that only buys idle frames */
    var REST_X = 1.5e-3, REST_V = 2e-2;
    function springStep(dt) {
      var e = Math.exp(-SPRING_W * dt), settled = true;
      var x = yaw - sYawT, b = sVy + SPRING_W * x;
      var nx = (x + b * dt) * e, nv = (b - SPRING_W * (x + b * dt)) * e;
      yaw = sYawT + nx; sVy = nv;
      if (Math.abs(nx) > REST_X || Math.abs(nv) > REST_V) settled = false;
      x = pitch - sPitchT; b = sVp + SPRING_W * x;
      nx = (x + b * dt) * e; nv = (b - SPRING_W * (x + b * dt)) * e;
      pitch = Math.max(-PITCH_MAX, Math.min(PITCH_MAX, sPitchT + nx)); sVp = nv;
      if (Math.abs(nx) > REST_X || Math.abs(nv) > REST_V) settled = false;
      if (settled) { yaw = sYawT; pitch = sPitchT; sVy = sVp = 0; springOn = false; }
    }
    /* burn asks for a frame for the light; kick asks for one in which the globe
       itself, or anything drawn on it, may change */
    function burn() { if (!raf) raf = requestAnimationFrame(frame); }
    function kick() { asked = true; burn(); }
    function clamp(v, lo, hi) { return v < lo ? lo : v > hi ? hi : v; }

    /* ---- what the hand holds ----
       The place under the pointer is a place on the globe; the turn that puts
       it back under the pointer is worked out from the two, each time, so
       nothing adds up and nothing drifts. Yaw is an arcsine of how far out
       the pointer is, and past .93 of the way to the limb, where the arcsine
       runs away, the turn goes on at a steady rate instead: the pointer may
       leave the globe and the globe still answers. */
    var EDGE = 0.93;
    function reach(u) {
      var a = Math.abs(u);
      if (a <= EDGE) return Math.asin(u);
      var s0 = 1 / Math.sqrt(1 - EDGE * EDGE), d = a - EDGE, q = 0.16;
      return (u < 0 ? -1 : 1) * (Math.asin(EDGE) + 1.1 * d + (s0 - 1.1) * q * (1 - Math.exp(-d / q)));
    }
    /* the poles give way and come back: up to the pole the globe follows the
       hand exactly, past it less and less, and never more than .22 */
    var GIVE = 0.22;
    function soft(p) {
      var o = Math.abs(p) - PITCH_MAX;
      return o <= 0 ? p : (p < 0 ? -1 : 1) * (PITCH_MAX + GIVE * (1 - Math.exp(-o / GIVE)));
    }
    function unsoft(p) {
      var o = Math.abs(p) - PITCH_MAX;
      return o <= 0 ? p : (p < 0 ? -1 : 1) * (PITCH_MAX - GIVE * Math.log(Math.max(1e-3, 1 - o / GIVE)));
    }
    /* the turn that brings the place w to X, Y (in radii, up is positive);
       side says whether w stands before the axis or behind it, over a pole */
    function turnFor(w, X, Y, side) {
      var h = Math.sqrt(w[0] * w[0] + w[2] * w[2]), a = reach(X / Math.max(0.3, h));
      var u = clamp(X / Math.max(0.3, h), -EDGE, EDGE), z = side * h * Math.sqrt(1 - u * u);
      return { yaw: (side > 0 ? a : Math.PI - a) - Math.atan2(w[0], w[2]),
               pitch: Math.atan2(w[1], z) - reach(Y / Math.max(0.3, Math.sqrt(w[1] * w[1] + z * z))) };
    }
    /* the place on the front of the globe drawn at X, Y */
    function under(X, Y) {
      var r = Math.sqrt(X * X + Y * Y), k = r > 0.985 ? 0.985 / r : 1, x = X * k, y = Y * k;
      var z = Math.sqrt(1 - x * x - y * y), cp = Math.cos(pitch), sp = Math.sin(pitch), c = Math.cos(yaw), s = Math.sin(yaw);
      var z1 = z * cp - y * sp;
      return [x * c - z1 * s, y * cp + z * sp, x * s + z1 * c];
    }
    function spot(e) { var r = cv.getBoundingClientRect(), k = W / Math.max(1, r.width); return [((e.clientX - r.left) * k - cx) / R, -((e.clientY - r.top) * k - cy) / R]; }
    function closeGlass() {
      if (GL > 0 && !shut && faced >= 0) shut = { d: faced, k: gkey, t: performance.now() };
      glass = 0;
      dim();
    }
    function shutNow() { glassOver(shut.d, shut.k * clamp(1 - (performance.now() - shut.t) / SHUT_MS, 0, 1)); }
    function take(e) {
      var m = spot(e), w = under(m[0], m[1]), side, t;
      if (shut) shutNow();
      flight = null; springOn = false; sVy = sVp = 0; waits = null;
      closeGlass();
      side = -w[0] * Math.sin(yaw) + w[2] * Math.cos(yaw) < 0 ? -1 : 1;
      t = turnFor(w, m[0], m[1], side);
      grip = { id: e.pointerId, w: unbend(w), side: side, at: m, dy: shortest(0, yaw - t.yaw), dp: unsoft(pitch) - t.pitch,
               x: e.clientX, y: e.clientY, moved: false, past: [[e.timeStamp, yaw, pitch]] };
      movedT = 0;
      try { cv.setPointerCapture(e.pointerId); } catch (x) {}
      host.style.cursor = "grabbing";
      kick();
    }
    function follow() {
      if (shut) shutNow(); else GL = 0;
      var t = turnFor(bend(grip.w[0], grip.w[1], grip.w[2]) || grip.w, grip.at[0], grip.at[1], grip.side);
      yaw = shortest(yaw, t.yaw + grip.dy);
      pitch = soft(t.pitch + grip.dp);
    }
    /* how fast the hand was turning it: how far it went in the last 90
       thousandths of a second before letting go, by the events' own times, so
       a mouse that reports twice as often throws no harder. The last report
       stands for 35 of them; after that a hand that rests is a hand at rest,
       and in 125 nothing of the speed is left. */
    function handSpeed(now) {
      var p = grip.past, n = p.length, last = p[n - 1], end, from, i, a, k;
      if (n < 2) return [0, 0];
      end = last[0] + Math.max(0, now - last[0] - 35); from = Math.max(p[0][0], end - 90);
      if (from >= last[0] || end - from < 8) return [0, 0];
      for (i = n - 2; i > 0 && p[i][0] > from; i--);
      a = p[i]; k = clamp((from - a[0]) / Math.max(1e-6, p[i + 1][0] - a[0]), 0, 1);
      return [1, 2].map(function (c) { return (last[c] - a[c] - (p[i + 1][c] - a[c]) * k) / (end - from) * 1000; });
    }

    /* ---- the one movement ----
       Speeds are in radians a second, sideways ones measured where the
       reader looks, so a turn near a pole is not taken for a fast one. A
       throw left to itself would run a third of a second's worth of its
       speed. Of the pieces that lie ahead, near enough to be reached without
       speeding up and far enough not to be passed, the globe goes to the one
       nearest to that place, on a cubic that leaves at the hand's speed and
       arrives with none. Its time is three times the way over the speed,
       which makes it lose speed evenly all the way. Under SLOW the hand has
       all but stopped, and the globe settles on the piece nearest to it. */
    var GLIDE = 3, FAST = 9, SLOW = 0.5, LONGEST = 1.7, SHORTEST = 0.36;
    var seen = {};
    function faceOf(d, y) {
      var c = docs[d].c, h = Math.sqrt(c[0] * c[0] + c[2] * c[2]);
      /* A piece at a pole is faced whichever way the globe is turned, so the
         globe never spins to reach it. It stands a hair off the pole, so how
         far up or down brings it to the middle depends on that way, and may
         be a hair past the pole. */
      if (h < 0.03) return { yaw: y, pitch: Math.atan2(c[1], c[2] * Math.cos(y) - c[0] * Math.sin(y)) };
      return { yaw: shortest(y, Math.atan2(-c[0], c[2])), pitch: clamp(Math.atan2(c[1], h), -PITCH_MAX, PITCH_MAX) };
    }
    function apart(y, p, d) {
      var c = docs[d].c;
      return Math.acos(clamp((-c[0] * Math.sin(y) + c[2] * Math.cos(y)) * Math.cos(p) + c[1] * Math.sin(p), -1, 1));
    }
    function nearestTo(y, p, every) {
      var best = -1, most = 9, i, a;
      for (i = 0; i < docs.length; i++) if (every || !lensLit || lensLit[i]) { a = apart(y, p, i); if (a < most) { most = a; best = i; } }
      return best;
    }
    function aim(vy, vp, fresh) {
      var c = Math.max(0.05, Math.cos(pitch)), v = Math.sqrt(vy * vy * c * c + vp * vp), k = v > FAST ? FAST / v : 1;
      vy *= k; vp *= k; v *= k;
      /* no faster towards a pole than what is left of the way to it allows */
      var room = vp > 0 ? PITCH_MAX - pitch : PITCH_MAX + pitch;
      if (vp * vp > vy * vy * c * c && Math.abs(vp) * SHORTEST / 3 > room) { k = Math.max(0, room) * 3 / SHORTEST / Math.abs(vp); vy *= k; vp *= k; v *= k; }
      var ey = yaw + vy / GLIDE, ep = clamp(pitch + vp / GLIDE, -PITCH_MAX, PITCH_MAX), i, n, f, dy, dp, on, cost;
      if (v >= SLOW) for (var wide = 0; wide < 2; wide++) {
        var best = null, most = 99;
        for (i = 0; i < docs.length; i++) {
          if (lensLit && !lensLit[i]) continue;
          for (n = wide ? -1 : 0; n <= (wide ? 1 : 0); n++) {
            f = faceOf(i, ey); dy = f.yaw - yaw + n * Math.PI * 2; dp = f.pitch - pitch;
            on = (dy * vy * c * c + dp * vp) / v;
            if (on < v * SHORTEST / 3 || (!wide && on > v * LONGEST / 1.5)) continue;
            cost = wide ? Math.sqrt(dy * dy * c * c + dp * dp) : apart(ey, ep, i) + (fresh && seen[i] ? 0.6 : 0);
            if (cost < most) { most = cost; best = { d: i, dy: dy, dp: dp, vy: vy, vp: vp, T: clamp(3 * on / v, SHORTEST, LONGEST) }; }
          }
        }
        if (best) return best;
      }
      i = nearestTo(ey, ep); f = faceOf(i, yaw); dy = f.yaw - yaw; dp = f.pitch - pitch;
      return { d: i, dy: dy, dp: dp, vy: vy, vp: vp, T: 0.36 + 0.3 * Math.min(1, Math.sqrt(dy * dy * c * c + dp * dp)) };
    }
    /* go: to a piece, by a throw's own aim or, without one, straight there */
    function go(d, a, how) {
      if (d < 0) return;
      if (hover >= 0) setHover(-1);
      how = how || {};
      if (!a) {
        var f = faceOf(d, yaw), c = Math.max(0.3, Math.cos(pitch)), dy = f.yaw - yaw, dp = f.pitch - pitch;
        a = { d: d, dy: dy, dp: dp, vy: 0, vp: 0, T: 0.42 + 0.33 * Math.min(1, Math.sqrt(dy * dy * c * c + dp * dp) / 1.6) };
      }
      springOn = false; sVy = sVp = 0; sYawT = null;
      if (curDoc >= 0) mine = true;
      if (!how.look) homeDoc = d;
      if (reduced) {
        yaw += a.dy; pitch += a.dp; flight = null; shut = null; glass = 1;
        paint(); rest(d, how.say);
        return;
      }
      closeGlass();
      flight = { d: d, y: yaw, p: pitch, dy: a.dy, dp: a.dp, vy: a.vy, vp: a.vp, T: a.T, s: 0, say: how.say };
      kick();
    }
    function letGo(vy, vp, how) { if (docs.length) { var a = aim(vy, vp, how && how.fresh); go(a.d, a, how); } }
    function fly(dt) {
      var f = flight, s = f.s = Math.min(1, f.s + dt / f.T), h = s * s * (3 - 2 * s), g = f.T * s * (1 - s) * (1 - s), o = (s - 0.45) / 0.55;
      yaw = f.y + f.dy * h + f.vy * g; pitch = f.p + f.dp * h + f.vp * g;
      glass = o > 0 ? o * o * (3 - 2 * o) : 0;
      /* the same cubic's speed, as the reader sees the near side go: right, and down */
      var c = Math.cos(pitch), vy = (f.dy * 6 * s / f.T + f.vy * (1 - 3 * s)) * (1 - s) * c, vp = (f.dp * 6 * s / f.T + f.vp * (1 - 3 * s)) * (1 - s);
      var a = Math.min(1, Math.sqrt(vy * vy + vp * vp) / 5) * ease(s / 0.25);
      edge = a > 0.02 ? { x: vy, y: vp, a: a } : null;
      if (s >= 1) { flight = null; glass = 1; return f; }
      return null;
    }
    function frame(now) {
      raf = 0;
      /* nothing but the light: the globe is drawn again as it stands, and not
         another word is said to the page */
      if (lamp && !lamp.off && Math.abs(scrollY - lamp.y) > 2) dim();
      if (lamp && (performance.now() - lamp.t >= LAMP_MS || (lamp.off && performance.now() - lamp.off >= DIM_MS))) lamp = null;
      if (!asked) {
        alone = true; paint(); alone = false;
        if (lamp) burn();
        return;
      }
      asked = false; edge = null;
      /* A late frame may not carry the sphere through the part of the turn
         nobody saw: it resumes from where it was last drawn, and the turn
         stays one motion. */
      var dt = lastT ? clamp((now - lastT) / 1000, 0, 0.034) : 0.016, came = null, to = curDoc >= 0 && !mine ? 0 : 1;
      lastT = now;
      if (shut && performance.now() - shut.t >= SHUT_MS) shut = null;
      if (grip) follow();
      else if (flight) { landing = true; came = fly(dt); }
      else if (!waits) {
        if (springOn) springStep(dt);
        glass = reduced ? to : glass + (to - glass) * (1 - Math.exp(-14 * dt));
        if (Math.abs(to - glass) < 0.01) glass = to;
      }
      var f = flight || came;
      if (f && !f.lit && (1 - f.s) * f.T <= LAMP_LEAD) { f.lit = true; strike(f.d); }
      paint();
      landing = false;
      /* one more frame while anything is still settling; none once it has */
      if (shut || flight || chordT0 || corT0 || waveT0 || (!grip && !waits && (springOn || glass !== to))) kick();
      else { lastT = 0; if (!grip && !waits) rest(came ? came.d : -1, came && came.say); }
      if (lamp) burn();
    }

    /* ---- the name under the globe ----
       While the globe turns the name is the piece that faces the reader at
       that moment, and changes as they pass. At rest the sentence and the way
       in stand under it. The name is also what the globe says it is set to,
       for a reader who hears the page, and that changes only at rest. */
    var plate = document.getElementById("globe-plate"), pName = plate && plate.querySelector(".gp-name"), pSay = plate && plate.querySelector(".gp-say");
    var pOpen = plate && plate.querySelector(".gp-open"), pNext = plate && plate.querySelector(".gp-next"), said = document.getElementById("globe-said");
    var facingEl = wrap && wrap.querySelector(".facing"), atlasLink = document.getElementById("horizon-atlas-link");
    var named = -2, stood = null, homeDoc = -1;
    function name(d) {
      var still = !turning();
      if (still !== stood) { stood = still; if (wrap) wrap.classList.toggle("globe-turning", !still); }
      if (d === named) return;
      named = d;
      var D = docs[d];
      if (!D) { host.removeAttribute("data-facing"); if (facingEl) facingEl.textContent = ""; return; }
      host.setAttribute("data-facing", D.t);
      if (pName) { pName.textContent = D.n; pSay.textContent = D.say; pOpen.href = D.u; pOpen.setAttribute("aria-label", "Open " + D.n); }
      if (facingEl) {
        facingEl.textContent = "Facing ";
        var b = document.createElement("b"); b.textContent = D.n; facingEl.appendChild(b);
      }
    }
    /* in the order they stand round the globe, for the control's own number */
    var round = docs.map(function (d, i) { return i; }).sort(function (a, b) { return docs[a].lon - docs[b].lon; });
    function mayFace() { return round.filter(function (i) { return !lensLit || lensLit[i]; }); }
    function rest(d, aloud) {
      var in_ = mayFace(), D = docs[named], q;
      knob.setAttribute("aria-valuemax", in_.length); knob.setAttribute("aria-valuenow", in_.indexOf(named) + 1 || 1);
      if (D) knob.setAttribute("aria-valuetext", D.n);
      if (d >= 0) { seen[d] = 1; if (in_.every(function (i) { return seen[i]; })) { seen = {}; seen[d] = 1; } host.setAttribute("data-landed", docs[d].u); }
      if (aloud && said && D) said.textContent = D.n + ". " + D.say;
      if (atlasLink) { q = window.__atlasUrl.apply(new URLSearchParams(), { lens: curLens, yaw: yaw.toFixed(3), pitch: pitch.toFixed(3) }); atlasLink.href = "atlas.html?" + q; }
      /* a scene's face is where the page is, not the sphere's home */
      if (curDoc < 0 && !preview) try {
        sessionStorage.setItem("sphere.yaw", yaw.toFixed(3)); sessionStorage.setItem("sphere.pitch", pitch.toFixed(3));
      } catch (e) {}
    }
    /* the line that says it can be turned goes once it has been, for good */
    function turned() {
      if (!plate || plate.classList.contains("known")) return;
      plate.classList.add("known");
      nextSays();
      try { localStorage.setItem("globe.turned", "1"); } catch (e) {}
    }
    var ROLE = {};
    [].forEach.call(document.querySelectorAll("#lens .pick[data-role]"), function (a) { var l = a.querySelector(".ls-role"); ROLE[a.getAttribute("data-role")] = l ? l.textContent : ""; });
    function nextSays() {
      if (pNext) pNext.textContent = !plate.classList.contains("known") ? "Turn the globe" : "Another " + (ROLE[curLens] ? ROLE[curLens] + " " : "") + "piece";
    }
    try { if (plate && localStorage.getItem("globe.turned")) plate.classList.add("known"); } catch (e) {}

    /* The box is sized by CSS before this deferred script runs, so the first
       layout can paint the complete instrument without a delayed swap. */
    function bootTeaser() {
      /* It opens on Flagged in Hindsight, the piece the first role is about */
      homeDoc = docAt["flagged-in-hindsight.html"];
      if (homeDoc === undefined) homeDoc = docs.length ? 0 : -1;
      if (homeDoc >= 0) { var f = faceOf(homeDoc, yaw); yaw = f.yaw; pitch = f.pitch; }
      host.setAttribute("data-corona", "none"); size(); paint();
      host.setAttribute("data-yaw", yaw.toFixed(3));
      host.setAttribute("data-pitch", pitch.toFixed(3));
      if (window.requestIdleCallback) requestIdleCallback(marchContours, { timeout: 900 });
      else setTimeout(marchContours, 60);
    }
    bootTeaser();
    /* The ground behind the page (build/undersky/) is the side of this globe
       that faces away, laid flat round it, so it has to know which way the
       globe faces and where its edge is. It asks here, and is told when either
       changes. It can read and nothing more. held says the ground is to go
       with the globe at once: while the hand has it, and all through the one
       movement after, so the two stay one body. A scene's own slow turn it
       catches up with. */
    host.__face = function () { return { yaw: yaw, pitch: pitch, r: R / W, y: cy / H, small: W < 530, held: !!grip || !!flight || landing }; };
    /* Expose a clean resize/mode hook for layout switches */
    host.__repaint = function () { size(); setBeacons(curLens); paint(); };
    var t0;
    window.addEventListener("resize", function () {
      clearTimeout(t0);
      t0 = setTimeout(function () {
        if (isExpanded() && !window.matchMedia("(max-width: 63.99rem)").matches) setExpanded(false);
        size();
        if (isExpanded()) setBeacons(curLens);
        paint();
      }, 140);
    });
    var expBtn = document.getElementById("sphere-expand-btn");
    var closeBtn = document.getElementById("sphere-close-btn");
    var expHead = document.getElementById("sphere-exp-head");
    var expHint = document.getElementById("sphere-exp-hint");
    var inerted = [];
    var sphereOpener = null;
    function setExpanded(on, opener) {
      if (!wrap) return;
      var next = !!on;
      if (isExpanded() === next) return;
      if (next) sphereOpener = opener || document.activeElement;
      wrap.classList.toggle("sphere-expanded", next);
      document.documentElement.classList.toggle("sphere-modal-open", next);
      if (expHead) expHead.hidden = !next;
      if (expHint) expHint.hidden = !next;
      if (expBtn) {
        expBtn.setAttribute("aria-expanded", String(next));
        /* one close control while open: the head's Done */
        expBtn.hidden = next;
      }
      /* open, the inspector is a modal dialog: everything outside it is
         inert, so focus and the reading cursor stay inside until it closes */
      if (next) {
        wrap.setAttribute("role", "dialog");
        wrap.setAttribute("aria-modal", "true");
        wrap.setAttribute("aria-label", "Celestial index, expanded sphere");
        inerted = [];
        for (var el = wrap; el && el !== document.body; el = el.parentElement) {
          var sib = el.parentElement ? el.parentElement.children : [];
          for (var si = 0; si < sib.length; si++) {
            if (sib[si] !== el && !sib[si].inert && sib[si].tagName !== "SCRIPT") { sib[si].inert = true; inerted.push(sib[si]); }
          }
        }
      } else {
        wrap.removeAttribute("role"); wrap.removeAttribute("aria-modal"); wrap.removeAttribute("aria-label");
        for (var ii = 0; ii < inerted.length; ii++) inerted[ii].inert = false;
        inerted = [];
      }
      if (!next && hover >= 0) setHover(-1);
      size();
      setBeacons(curLens);
      paint();
      if (next) {
        requestAnimationFrame(function () {
          if (!isExpanded()) return;
          size();
          bcnW = bcnH = 0;
          setBeacons(curLens);
          paint();
        });
      }
      if (next && closeBtn) closeBtn.focus();
      else if (!next && sphereOpener && sphereOpener.isConnected) {
        var restore = sphereOpener;
        sphereOpener = null;
        restore.focus({ preventScroll: true });
      }
    }
    if (expBtn) expBtn.addEventListener("click", function () {
      var opener = expBtn.__sphereOpener || expBtn;
      expBtn.__sphereOpener = null;
      setExpanded(!isExpanded(), opener);
    });
    if (closeBtn) closeBtn.addEventListener("click", function () { setExpanded(false); });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && isExpanded()) setExpanded(false);
      if (e.key === "Tab" && isExpanded()) {
        var fs = [].filter.call(wrap.querySelectorAll("a[href],button,[tabindex]:not([tabindex='-1'])"),
          function (f) { return !f.hidden && f.offsetParent !== null; });
        if (!fs.length) return;
        var first = fs[0], last = fs[fs.length - 1], at = document.activeElement;
        if (e.shiftKey && (at === first || !wrap.contains(at))) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && (at === last || !wrap.contains(at))) { e.preventDefault(); first.focus(); }
      }
    });
    /* A mouse takes the globe at once. A finger waits: the page's own scroll
       comes first, and only a movement of eight pixels that is clearly
       sideways turns the globe. Anything else is left to the page and is
       never touched. A finger on a globe that is still turning stops it, as
       it would a real one. */
    cv.addEventListener("pointerdown", function (e) {
      if (grip || !docs.length || (e.pointerType === "mouse" && e.button !== 0)) return;
      if (e.pointerType !== "touch" || isExpanded()) { take(e); return; }
      movedT = 0;
      waits = { id: e.pointerId, x: e.clientX, y: e.clientY, caught: !!flight };
      if (flight) dim();
      flight = null;
    });
    cv.addEventListener("pointermove", function (e) {
      if (waits && e.pointerId === waits.id) {
        var ax = Math.abs(e.clientX - waits.x), ay = Math.abs(e.clientY - waits.y);
        movedT = Math.max(movedT, ax + ay);
        if (ax < 8 && ay < 8) return;
        if (ax > 1.2 * ay) { take(e); movedT = 9; grip.moved = true; } else drop();
        return;
      }
      if (!grip) {
        if (e.pointerType === "touch" || !fine || !docs.length || flight) return;
        var rr = cv.getBoundingClientRect(), k = W / Math.max(1, rr.width);
        setHover(hit((e.clientX - rr.left) * k, (e.clientY - rr.top) * k));
        return;
      }
      if (e.pointerId !== grip.id) return;
      movedT += Math.abs(e.clientX - grip.x) + Math.abs(e.clientY - grip.y);
      grip.x = e.clientX; grip.y = e.clientY; grip.at = spot(e);
      if (movedT > 3 && !grip.moved) { grip.moved = true; if (hover >= 0) setHover(-1); }
      follow();
      grip.past.push([e.timeStamp, yaw, pitch]);
      if (grip.past.length > 64) grip.past.shift();
      kick();
    });
    /* the finger was the page's after all: a globe it stopped settles */
    function drop() { var w = waits; waits = null; if (w && w.caught) letGo(0, 0); else if (springOn || shut || glass !== 1) kick(); }
    function release(e, thrown) {
      if (waits && e.pointerId === waits.id) { drop(); return; }
      if (!grip || e.pointerId !== grip.id) return;
      var v = thrown && movedT > 8 ? handSpeed(e.timeStamp) : [0, 0], far = movedT > 8;
      grip = null; host.style.cursor = fine ? "grab" : "";
      try { cv.releasePointerCapture(e.pointerId); } catch (x) {}
      letGo(v[0], v[1], { say: far });
      if (far) turned();
    }
    cv.addEventListener("pointerup", function (e) { release(e, true); });
    cv.addEventListener("pointercancel", function (e) { release(e, false); });
    cv.addEventListener("lostpointercapture", function (e) { if (grip && e.pointerId === grip.id) release(e, false); });
    if (fine) {
      /* leaving the canvas for the card keeps the card, so its link can be reached */
      cv.addEventListener("pointerleave", function (e) {
        if (grip) return;
        if (e.relatedTarget && card && card.contains(e.relatedTarget)) return;
        setHover(-1);
      });
      if (card) card.addEventListener("pointerleave", function (e) {
        if (e.relatedTarget === cv) return;
        setHover(-1);
      });
    }

    /* The keys. The globe is one control, a slider set to a piece: an arrow
       goes to the next piece that way, as the reader sees them, Home and End
       to the first and the last round the globe, and Enter opens the piece. */
    function toward(dx, dy) {
      var from = flight ? flight.d : named, f = faceOf(from, yaw), y = f.yaw, p = f.pitch, best = -1;
      var ex = [Math.cos(y), 0, Math.sin(y)], up = [Math.sin(y) * Math.sin(p), Math.cos(p), -Math.cos(y) * Math.sin(p)];
      for (var half = 0.6; half > -0.1 && best < 0; half -= 0.3) {
        for (var i = 0, most = 99; i < docs.length; i++) {
          if (i === from || (lensLit && !lensLit[i])) continue;
          var c = docs[i].c, X = c[0] * ex[0] + c[2] * ex[2], Y = c[0] * up[0] + c[1] * up[1] + c[2] * up[2], l = Math.sqrt(X * X + Y * Y) || 1e-6;
          var on = (X * dx + Y * dy) / l;
          if (on < half) continue;
          var a = apart(y, p, i) * (1 + 1.6 * (1 - on));
          if (a < most) { most = a; best = i; }
        }
      }
      return best;
    }
    if (docs.length) {
      host.removeAttribute("aria-hidden");
      knob.tabIndex = 0;
      knob.setAttribute("role", "slider");
      knob.setAttribute("aria-label", "The piece the globe faces");
      knob.setAttribute("aria-describedby", "globe-keys");
      knob.setAttribute("aria-valuemin", "1");
      knob.addEventListener("keydown", function (e) {
        if (e.altKey || e.ctrlKey || e.metaKey) return;
        var k = e.key, d = -1, in_ = mayFace();
        if (k === "Enter" || k === " ") { d = flight ? flight.d : named; if (docs[d]) { e.preventDefault(); location.href = docs[d].u; } return; }
        if (k === "ArrowRight") d = toward(1, 0); else if (k === "ArrowLeft") d = toward(-1, 0);
        else if (k === "ArrowUp") d = toward(0, 1); else if (k === "ArrowDown") d = toward(0, -1);
        else if (k === "Home") d = in_[0]; else if (k === "End") d = in_[in_.length - 1];
        else return;
        e.preventDefault();
        if (grip) return;
        go(d); turned();
      });
    }
    /* one press, for a reader who cannot or would not drag: a push to the
       side, which ends on a piece not yet seen on this visit */
    if (pNext) pNext.addEventListener("click", function () {
      if (grip) return;
      letGo(-3.1 / Math.max(0.3, Math.cos(pitch)), 0, { say: true, fresh: true }); turned();
    });
    /* For the rest of the page: turn the globe to a piece by its address.
       True if there is such a piece. */
    host.__turnTo = function (url, how) {
      var d = docAt[String(url).split("#")[0]];
      if (d === undefined || grip) return false;
      go(d, null, how);
      return true;
    };
    /* ---- the descent ----------------------------------------------
       The statement's featured rows are documents on the sphere. As each
       row reaches the reading line the camera turns to face that document's
       centroid (the same rotation the Atlas uses to face a mark), its marks
       come forward and the chords its prose records are drawn. The scroll
       position sets where the camera should be; a critically damped spring
       carries it there, so a change of document reads as a weight settling
       and not a panel sliding, and once it has settled
       no frame is requested until the next scroll. With reduced
       motion the camera holds and only the lighting follows the rows. */
  
    var rowsD = [];
    if (docs.length) [].forEach.call(document.querySelectorAll(".exhibit[data-role]"), function (el) {
      var u = el.getAttribute("data-url");
      if (u in docAt) rowsD.push({ el: el, doc: docAt[u], role: el.getAttribute("data-role") });
    });
    var reducedM = reduced;
    function readOrient() {
      try {
        var uo = new URL(location.href);
        var ry = uo.searchParams.get("yaw"), rp = uo.searchParams.get("pitch");
        if (ry == null) ry = sessionStorage.getItem("sphere.yaw");
        if (rp == null) rp = sessionStorage.getItem("sphere.pitch");
        if (ry != null && rp != null && isFinite(+ry) && isFinite(+rp)) return { yaw: +ry, pitch: +rp };
      } catch (e) {}
      return null;
    }
    setLens(document.documentElement.getAttribute("data-lens") || "all");
    if (docs.length) {
      var kept = readOrient();
      if (kept) homeDoc = nearestTo(kept.yaw, kept.pitch);
      else if (lensLit) homeDoc = lensFirst;
      var hf = faceOf(homeDoc, yaw); yaw = hf.yaw; pitch = hf.pitch;
    }
    nextSays();
    paint();
    if (docs.length) rest(-1);
    /* the piece it stood on before any role was chosen, to go back to */
    var before = lensLit ? docAt["flagged-in-hindsight.html"] : homeDoc;
    function light(v) {
      if (curLens === "all" && v !== "all") before = homeDoc;
      setLens(v); nextSays();
      markRow(hover >= 0 && own.length ? own[hover] : -1);
      waveT0 = reducedM || !lensLit ? 0 : performance.now();
      [].forEach.call(chips, function (c) { c.setAttribute("aria-pressed", String(c.getAttribute("data-role") === v)); });
    }
    var chips = document.querySelectorAll(".globe-roles button[data-role]"), lensBox = document.getElementById("lens");
    [].forEach.call(chips, function (c) {
      c.setAttribute("aria-pressed", String(c.getAttribute("data-role") === curLens));
      c.addEventListener("click", function () { if (lensBox && lensBox.__choose) lensBox.__choose(c.getAttribute("aria-pressed") === "true" ? "all" : c.getAttribute("data-role")); });
    });
    document.addEventListener("lenschange", function (e) {
      var v = e.detail || "all", was = preview;
      preview = null; clearTimeout(pointT);
      if (v !== curLens) light(v);
      var d = lensLit ? lensFirst : before;
      if (curDoc >= 0 && !mine) { homeDoc = d; kick(); return; }
      if (was === v && d === (flight ? flight.d : named)) { homeDoc = d; if (!flight) rest(d); kick(); return; }
      go(d, null, { say: true });
    });
    /* Pointing at a role, or reaching it with the keyboard, already turns
       the globe to it and lights its pieces, once the pointer has rested
       there; leaving goes back to where the globe stood. */
    var pointT = 0, back = null;
    function point(v) {
      clearTimeout(pointT);
      pointT = setTimeout(function () {
        if (v === preview || grip || curDoc >= 0) return;
        var b = host.getBoundingClientRect();
        if (v && (b.bottom < 80 || b.top > innerHeight - 80)) return;
        if (v) { if (preview === null) back = { lens: curLens, d: flight ? flight.d : named }; preview = v; light(v); go(lensFirst, null, { look: true }); }
        else { preview = null; light(back.lens); go(back.d); }
      }, 120);
    }
    /* a row the scroll has brought under a hand that lies still is not pointed
       at: it is once the hand itself has moved */
    var handX = -1, handY = -1, stirred = false;
    document.addEventListener("pointermove", function (e) { stirred = e.clientX !== handX || e.clientY !== handY; handX = e.clientX; handY = e.clientY; }, { passive: true, capture: true });
    if (docs.length && lensBox) [].forEach.call(lensBox.querySelectorAll("a.pick[data-role]"), function (a) {
      var v = a.getAttribute("data-role"), idle = false;
      a.addEventListener("pointerenter", function (e) { if (e.pointerType !== "mouse") return; idle = e.clientX === handX && e.clientY === handY; if (!idle) point(v); });
      a.addEventListener("pointermove", function (e) { if (idle && stirred && e.pointerType === "mouse") { idle = false; point(v); } });
      a.addEventListener("pointerleave", function (e) { if (e.pointerType === "mouse") point(null); });
      a.addEventListener("focus", function () { if (a.matches(":focus-visible")) point(v); });
      a.addEventListener("blur", function () { point(null); });
    });
    /* crossing 64rem lays the beacons on, or takes them off, with one paint */
    if (bcnWide && bcnLayer) {
      var bcnFlip = function () { setBeacons(bcnV); markRow(hover >= 0 && own.length ? own[hover] : -1); paint(); };
      if (bcnWide.addEventListener) bcnWide.addEventListener("change", bcnFlip);
      else if (bcnWide.addListener) bcnWide.addListener(bcnFlip);
    }
    function facingOf(v) {
      var n = nrm(v);
      return { yaw: Math.atan2(-n[0], n[2]), pitch: Math.atan2(n[1], Math.sqrt(n[0] * n[0] + n[2] * n[2])) };
    }
    function shortest(a, b) {
      var d = (b - a) % (Math.PI * 2);
      if (d > Math.PI) d -= Math.PI * 2;
      if (d < -Math.PI) d += Math.PI * 2;
      return a + d;
    }
    /* A document at a chosen place on the disc, not at its centre: up and to
       the left, so the leader from the page reaches it over a short run of
       the sphere and the rest of the role's pieces lie open to its right. */
    function placedAt(v, tx, ty) {
      var n = nrm(v), h = Math.sqrt(n[0] * n[0] + n[2] * n[2]);
      tx = Math.max(-0.8 * h, Math.min(0.8 * h, tx));
      var z1 = Math.sqrt(Math.max(0, h * h - tx * tx)), rho = Math.sqrt(n[1] * n[1] + z1 * z1) || 1;
      return { yaw: Math.asin(h > 1e-6 ? tx / h : 0) - Math.atan2(n[0], n[2]),
               pitch: Math.max(-PITCH_MAX, Math.min(PITCH_MAX, Math.atan2(n[1], z1) - Math.asin(Math.max(-1, Math.min(1, ty / rho))))) };
    }
    /* Beside the text the sphere is large on the first screen and shrinks,
       with the scroll and only with it, to a locator beside the scenes. It is
       scaled as a picture on the way, and drawn at its own size at each end.
       With reduced motion it is one size or the other and nothing between. */
    var homeEl = host.closest(".home"), exEl = homeEl && homeEl.querySelector(".exhibits");
    var railNav = homeEl ? homeEl.querySelectorAll("[data-rail]") : [], railState = "", gs = "", gsEl = homeEl && homeEl.querySelector(".mono-plate");
    if (homeEl && exEl && rowsD.length) homeEl.classList.add("has-rail");
    /* where the page has come to: read, and nothing written */
    function railAt() {
      if (!homeEl || !homeEl.classList.contains("has-rail")) return null;
      var wide = window.innerWidth >= 1024 && !isExpanded(), state = "", k = 1;
      if (wide) {
        var end = exEl.getBoundingClientRect().top + scrollY - innerHeight * 0.3;
        var p = Math.max(0, Math.min(1, scrollY / Math.max(1, end)));
        state = p >= 1 ? "railed" : p > 0 && !reducedM ? "railing" : "";
        if (state === "railing") {
          var to = 12.5 * parseFloat(getComputedStyle(document.documentElement).fontSize) / Math.max(1, homeEl.clientWidth * 0.496);
          k = 1 - (1 - to) * p * p * (3 - 2 * p);
        }
      }
      return [state, k.toFixed(4)];
    }
    function rail(to) {
      if (!to) return;
      var state = to[0];
      /* on the plate it scales, and not on the whole page, whose every element would take it on */
      if (gsEl && gs !== to[1]) {
        gsEl.style.setProperty("--gs", gs = to[1]);
        if (state === railState && host.__moved) host.__moved();
      }
      if (state === railState) return;
      var redraw = state === "railed" || railState === "railed";
      railState = state;
      homeEl.classList.toggle("railed", state === "railed");
      homeEl.classList.toggle("railing", state === "railing");
      if (redraw) { size(); setBeacons(curLens); paint(); }
      else if (!state && bcn.length) paint();
      else if (host.__moved) host.__moved();
    }
    /* everything the descent asks of the layout, then, given back to be called, what it changes */
    function descent() {
      if (!rowsD.length) return null;
      var to = railAt(), left = host.getBoundingClientRect().left, first = rowsD[0].el.getBoundingClientRect();
      /* the exhibit being read is the last whose head has passed six tenths
         of the way down the window; above the first, the sphere is at home */
      var line = innerHeight * 0.6, past = -1;
      for (var i = 0; i < rowsD.length; i++) if (rowsD[i].el.getBoundingClientRect().top <= line) past = i;
      return function () { descend(to, left >= first.right - 1, past); };
    }
    function descend(to, right, past) {
      rail(to);
      /* one column: the sphere has scrolled away above the exhibits */
      var near = right || railState !== "" ? past : -1;
      var box = document.getElementById("lens");
      var role = near >= 0 ? rowsD[near].role : preview || (box && box.getAttribute("data-current")) || "all";
      var changed = near !== curEx || role !== curLens;
      if (role !== curLens) { setLens(role); nextSays(); }
      if (near !== curEx) { mine = false; if (near >= 0) preview = null; }
      curEx = near;
      var nd = near >= 0 ? rowsD[near].doc : -1;
      if (nd !== curDoc) {
        curDoc = nd;
        chordT0 = !reducedM && curDoc >= 0 ? performance.now() : 0;
        for (var q = 0; q < rowsD.length; q++) rowsD[q].el.classList.toggle("cur", q === near);
        for (q = 0; q < railNav.length; q++) {
          if (near >= 0 && railNav[q].getAttribute("data-rail") === rowsD[near].role) railNav[q].setAttribute("aria-current", "true");
          else railNav[q].removeAttribute("aria-current");
        }
      }
      /* the scene that is read sets the camera, once; the reader may turn the
         globe away from it, and then it stays where it was left */
      if (changed && !grip) {
        var to = near >= 0 ? placedAt(docs[nd].p, -0.4, 0.2) : homeDoc >= 0 ? faceOf(homeDoc, yaw) : { yaw: yaw, pitch: pitch };
        if (reducedM) { yaw = to.yaw; pitch = to.pitch; flight = null; shut = null; glass = near >= 0 ? 0 : 1; paint(); rest(-1); }
        else {
          if (flight) { flight = null; sVy = sVp = 0; }
          dim();
          sYawT = shortest(yaw, to.yaw); sPitchT = to.pitch; springOn = true;
          kick();
        }
      }
    }
    if (rowsD.length) {
      if (window.hand) window.hand.beside(descent);
      /* the box changes size when it pins on a phone; the canvas follows */
      if ("ResizeObserver" in window) {
        new ResizeObserver(function () { size(); paint(); }).observe(host);
      }
      var begin = function () { descent()(); };
      if ("requestIdleCallback" in window) requestIdleCallback(begin, { timeout: 1500 });
      else setTimeout(begin, 300);
    }
    /* a press that was no turn. On a mark a mouse opens its piece, which the
       card beside it has named; anywhere else, and with a finger anywhere,
       the piece that was pressed comes to the front */
    cv.addEventListener("click", function (e) {
      if (movedT > 8 || !docs.length) { movedT = 0; return; }
      var hd = e.pointerType !== "touch" && hover >= 0 ? own[hover] : -1;
      if (hd >= 0 && docs[hd] && docs[hd].u) { window.location.href = docs[hd].u; return; }
      var m = spot(e), w;
      if (m[0] * m[0] + m[1] * m[1] > 1) return;
      w = unbend(under(m[0], m[1]));
      var best = -1, most = -2;
      docs.forEach(function (d, i) { var q = d.c[0] * w[0] + d.c[1] * w[1] + d.c[2] * w[2]; if (q > most) { most = q; best = i; } });
      go(best, null, { say: true }); turned();
    });
  })();
  /* globe: to here */

/* ------------------------------------------------------------ trail ----
   Which passages this browser has opened. The atlas reads it and rings
   them; the record lives in localStorage and never leaves the machine. */
(function () {
  try {
    var k = "atlas.trail";
    var u = location.pathname.split("/").pop() || "index.html";
    if (u === "atlas.html" || u === "admin.html") return;
    var t = JSON.parse(localStorage.getItem(k) || "{}");
    var key = u + location.hash;
    if (t[key] || Object.keys(t).length < 500) {
      t[key] = (t[key] || 0) + 1;
      localStorage.setItem(k, JSON.stringify(t));
    }
  } catch (e) {}
})();

/* ------------------------------------------------ offline, site-wide ----
   Every shell page registers the worker, so the offline claim does not
   depend on which page a reader arrived at. The colophon's two controls
   talk to it over postMessage: one fetches the build's offline manifest and
   stores the whole site, the other removes that copy. */
(function () {
  if (!("serviceWorker" in navigator) || location.protocol.indexOf("http") !== 0) return;
  /* after load and an idle beat, so the worker's first install never taxes
     the paint the budgets are measured on */
  addEventListener("load", function () {
    setTimeout(function () {
      navigator.serviceWorker.register("sw.js").catch(function () {});
    }, 6000);
  });

  var save = document.getElementById("offline-save");
  var drop = document.getElementById("offline-drop");
  var status = document.getElementById("offline-status");
  if (!save || !drop || !status) return;

  function say(t) { status.textContent = t; }
  /* what this device holds, read from the cache by the worker rather than
     remembered by the page: the count of listed files present, the version
     they were synced against, and whether that is the live version */
  function held(m) {
    if (!m.of) return "";
    var n = m.held + " of " + m.of + " files";
    if (m.held === 0) return "";
    if (m.held < m.of) return n + " are on this device.";
    if (m.live && m.version && m.live !== m.version) return "The whole site is on this device: " + n + ", one publish behind; it refreshes when opened online.";
    return "The whole site is on this device: " + n + (m.live ? ", current." : ".");
  }
  navigator.serviceWorker.addEventListener("message", function (e) {
    var m = e.data || {};
    if (m.type === "cache-all-progress") {
      say("Saving… " + m.done + " of " + m.total + " files");
    } else if (m.type === "cache-all-done") {
      if (m.failed === -1) { say("Could not read the file list; try again online."); return; }
      say(m.failed
        ? "Saved " + m.ok + " of " + m.total + " files; " + m.failed + " failed. Press again to retry the rest."
        : held({ held: m.held, of: m.of, version: m.version, live: m.version }) || ("Saved " + m.ok + " files."));
      save.disabled = false;
    } else if (m.type === "status") {
      say(held(m));
    } else if (m.type === "drop-all-done") {
      say("Offline copy removed. Pages you visit will still cache as you read.");
      drop.disabled = false;
    }
  });
  navigator.serviceWorker.ready.then(function (reg) {
    if (reg.active) reg.active.postMessage({ type: "status" });
  });
  save.addEventListener("click", function () {
    save.disabled = true;
    say("Saving…");
    /* ask the browser to protect this storage from being reclaimed; on an
       installed app this is usually granted, and it is what makes the copy
       durable rather than merely cached */
    if (navigator.storage && navigator.storage.persist) {
      navigator.storage.persist().catch(function () {});
    }
    navigator.serviceWorker.ready.then(function (reg) {
      if (reg.active) reg.active.postMessage({ type: "cache-all" });
      else { say("The offline worker is still starting; try again in a moment."); save.disabled = false; }
    });
  });
  drop.addEventListener("click", function () {
    drop.disabled = true;
    navigator.serviceWorker.ready.then(function (reg) {
      if (reg.active) reg.active.postMessage({ type: "drop-all" });
      else drop.disabled = false;
    });
  });
})();

/* ------------------------------------------------ the thumb index --
   The tabs on the right edge are links the build wrote, one per section
   head, and they work with scripts off. This only pulls the tab for the
   part being read: the last part whose heading has reached the reading
   line under the header, or, at the foot of the page, where a short last
   part can never reach that line, the last heading in view. It also tells
   the stylesheet how tall the header is, so a pressed tab lands its heading
   clear of it. It runs on scroll and resize and nowhere else, asks for no
   frame, and sets two attributes, so nothing moves while the reader is
   idle. */
(function () {
  "use strict";
  var nav = document.querySelector("nav.thumbs");
  if (!nav) return;
  var tabs = [].slice.call(nav.querySelectorAll('a[href^="#"]'));
  var heads = tabs.map(function (a) { return document.getElementById(a.getAttribute("href").slice(1)); });
  if (!tabs.length || heads.some(function (h) { return !h; })) return;
  var header = document.querySelector("header.top");
  /* the reading line: this far under the header's lower edge, which is
     below the margin a heading lands at when its tab is pressed */
  var LEAD = 48;
  var pulled = -1, land = -1;
  function pick() {
    var bottom = header ? header.getBoundingClientRect().bottom : 0;
    /* where a pressed tab lands its heading: a little under the header,
       whose height is one row on a desktop and three on a narrow phone */
    var want = Math.max(0, Math.round(bottom)) + 16;
    if (want !== land) {
      land = want;
      document.documentElement.style.setProperty("--thumb-land", want + "px");
    }
    var line = Math.max(0, bottom) + LEAD;
    var k = -1, i;
    for (i = 0; i < heads.length; i++) {
      if (heads[i].getBoundingClientRect().top <= line) k = i;
    }
    var doc = document.documentElement;
    if (window.scrollY + window.innerHeight >= doc.scrollHeight - 2) {
      for (i = heads.length - 1; i > k; i--) {
        if (heads[i].getBoundingClientRect().top < window.innerHeight) { k = i; break; }
      }
    }
    if (k === pulled) return;
    if (pulled > -1) tabs[pulled].removeAttribute("aria-current");
    pulled = k;
    if (k > -1) tabs[k].setAttribute("aria-current", "location");
  }
  addEventListener("scroll", pick, { passive: true });
  addEventListener("resize", pick);
  pick();
})();

/* ------------------------------------------- figures that scroll --
   A lifted figure keeps its type at the size it was drawn at, so on a
   narrow screen its frame scrolls sideways. The build makes such a frame a
   focusable region and writes a one-line cue under it; this marks the
   frames that actually overflow, so the cue shows only where there is more
   to see. Once when the page has loaded and again on resize; it asks for
   no frame and sets one class, so nothing moves while the reader is idle. */
(function () {
  "use strict";
  var frames = [].slice.call(document.querySelectorAll('.spec .frame[role="region"]'));
  if (!frames.length) return;
  function mark() {
    frames.forEach(function (f) {
      var over = f.scrollWidth > f.clientWidth + 1;
      if (over !== f.classList.contains("scrolls")) f.classList.toggle("scrolls", over);
    });
  }
  mark();
  addEventListener("load", mark);
  addEventListener("resize", mark);
})();

/* ------------------------------------------- accounting moment --
   Commit-before-reveal accounting judgments across every role and
   Everything. Delegated on document so both Home and cloned Atlas findings
   respond identically. Each option carries the verdict its pick reveals,
   written by the build from the records (check 53a holds the figures).
   Ephemeral what-if checks never touch storage or URL. */
(function () {
  "use strict";
  function fmtSigned(n, d) {
    return (n < 0 ? "\u2212" : "+") + Math.abs(n).toFixed(d);
  }
  function evalSinoCutoff(box, cut) {
    var mc = parseFloat(box.getAttribute("data-mc"));
    var mn = parseFloat(box.getAttribute("data-mn"));
    var out = box.querySelector(".am-wout");
    if (!out || !isFinite(mc) || !isFinite(mn) || !isFinite(cut)) return;
    var collide = Math.abs(mc).toFixed(2) === Math.abs(cut).toFixed(2) ||
      Math.abs(mn).toFixed(2) === Math.abs(cut).toFixed(2);
    var dec = collide ? 6 : 2;
    var flagC = mc > cut;
    var flagN = mn > cut;
    var msg = "At cutoff " + fmtSigned(cut, collide ? 2 : 2) + " (strict unrounded M > cutoff): " +
      "continuing operations (" + fmtSigned(mc, dec) + ") is " + (flagC ? "YES (flags)" : "NO (clear)") +
      "; net income (" + fmtSigned(mn, dec) + ") is " + (flagN ? "YES (flags)" : "NO (clear)") + ".";
    if (collide) {
      msg += " Rounding trap: 2-decimal display prints \u22121.95 against \u22121.95, yet unrounded " +
        fmtSigned(mc, 6) + " exceeds \u22121.95 by +" + (mc - cut).toFixed(6) + ".";
    } else if (flagC === flagN) {
      msg += " Both lines return the same flag here, so this cutoff alone misses the wrong-line error.";
    }
    out.textContent = msg;
    [].forEach.call(box.querySelectorAll(".am-cut"), function (b) {
      b.setAttribute("aria-pressed", String(parseFloat(b.getAttribute("data-cut")) === cut));
    });
  }
  /* The first pick in each box, kept in memory only, so a Reset cannot
     erase what the reader committed to. */
  var FIRST = typeof WeakMap === "function" ? new WeakMap() : null;
  document.addEventListener("click", function (e) {
    var opt = e.target && e.target.closest && e.target.closest(".am-opt");
    if (opt) {
      var box = opt.closest(".am-box");
      if (!box) return;
      var kind = box.getAttribute("data-am");
      [].forEach.call(box.querySelectorAll(".am-opt"), function (b) {
        b.setAttribute("aria-pressed", String(b === opt));
      });
      if (FIRST && !FIRST.has(box)) FIRST.set(box, opt.textContent);
      var rev = box.querySelector(".am-rev");
      var vd = box.querySelector(".am-verdict");
      if (vd) vd.textContent = opt.getAttribute("data-verdict") || "";
      if (rev) rev.hidden = false;
      if (kind === "sino") evalSinoCutoff(box, -1.95);
      return;
    }
    var cutBtn = e.target && e.target.closest && e.target.closest(".am-cut");
    if (cutBtn) {
      var boxC = cutBtn.closest(".am-box");
      if (boxC) evalSinoCutoff(boxC, parseFloat(cutBtn.getAttribute("data-cut")));
      return;
    }
    var rst = e.target && e.target.closest && e.target.closest(".am-reset");
    if (rst) {
      var boxR = rst.closest(".am-box");
      if (!boxR) return;
      [].forEach.call(boxR.querySelectorAll(".am-opt, .am-cut"), function (b) { b.removeAttribute("aria-pressed"); });
      var revR = boxR.querySelector(".am-rev");
      if (revR) revR.hidden = true;
      var wout = boxR.querySelector(".am-wout");
      if (wout) wout.textContent = "";
      var first = boxR.querySelector(".am-first");
      if (first && FIRST && FIRST.has(boxR)) {
        first.textContent = "Your first pick: " + FIRST.get(boxR);
        first.hidden = false;
      }
    }
  });
})();

/* ------------------------------------------------- round six: pages ----
   The pages that are not Home take the same hand, more quietly. The page is
   ink on paper and reading inks it: something printed faintly takes its full
   ink as the reader comes to it, and gives it back on the way up. Nothing
   moves, fades or floats. Whatever is in the first window when the page opens
   is finished from the start, so a page never opens unfinished, and without
   scripts, under reduced motion and on paper the finished state stands: the
   style sheet holds that, not this script. */
window.pageInk = (function () {
  "use strict";
  var root = document.documentElement;
  var MINE = /(^|\s)(about-page|shelf-page|selected-review|quiet-resume|quiet-research|quiet-tools|quiet-coursework)(\s|$)/;
  if (!window.hand || !MINE.test(root.className)) return null;

  /* after load, so that an address with a fragment, and a reload part way
     down, have already put the reader where they are */
  function ready(fn) {
    if (document.readyState === "complete") setTimeout(fn, 0);
    else addEventListener("load", function () { fn(); });
  }
  /* what the reader is looking at when the page opens. A fragment that is
     still being scrolled to counts too: its own window is the first one */
  function inFirstWindow(el) {
    var r = el.getBoundingClientRect();
    if (r.top < innerHeight) return true;
    var id = location.hash.slice(1), t = id && document.getElementById(id);
    if (!t) return false;
    var y = t.getBoundingClientRect().top;
    return r.top < y + innerHeight && r.bottom > y - innerHeight;
  }

  /* 1. A section's own hairline, drawn from left to right as the section
     comes up the window, one to one with the scroll. It is done by the time
     it stands six tenths of the way down, so the heading beside it is in the
     upper half; a rule too near the foot of the page to get that high is done
     when the page ends. */
  function rule(el, at) {
    function to() {
      var y = el.getBoundingClientRect().top + scrollY + el.offsetHeight * at;
      return Math.min(0.96, Math.max(0.6, (y - (root.scrollHeight - innerHeight)) / innerHeight + 0.02));
    }
    el.classList.add("ink-rule");
    if (!at) el.classList.add("ink-top");
    hand.follow(el, {
      at: at, to: to,
      from: function () { return Math.max(1, to() + 0.1); },
      set: function (p) { el.style.setProperty("--ink-k", p.toFixed(4)); }
    });
  }
  ready(function () {
    [[".sechead,.grouphead,.review-console-head,.support-console-head", 1], [".facts-l,.review-handoff", 0]].forEach(function (s) {
      [].forEach.call(document.querySelectorAll(s[0]), function (el) {
        if (el.offsetParent && !inFirstWindow(el)) rule(el, s[1]);
      });
    });
  });

  return { ready: ready, inFirstWindow: inFirstWindow };
})();

/* 2. About: the print answers what you read. Beside the short version stands
   the print without its letters, one stroke to a piece. As the table comes up
   the window, the rows that have something on record behind them take their
   turn, in order, and the strokes for that row take the accent. The page is
   written showing the last of them, which is also what stands once the table
   has passed. A reader who presses a row's name keeps it. */
(function () {
  "use strict";
  var ink = window.pageInk, fig = document.querySelector(".fpbeside"), list = document.querySelector(".facts-l");
  if (!ink || !fig || !list) return;
  var b = fig.querySelector("figcaption b"), words = fig.querySelector("figcaption span"),
      all = fig.getAttribute("data-all"), said = fig.getAttribute("data-show");
  var keys = ["p", "c", "f"], rows = {}, shown = said, held = false, live, follow;
  keys.forEach(function (k) {
    var a = (fig.getAttribute("data-" + k) || "").split("|");
    var dt = [].filter.call(list.querySelectorAll("dt"), function (d) { return d.textContent.trim() === a[2]; })[0];
    if (a.length === 3 && dt) rows[k] = { n: a[0], words: a[1], label: a[2], dt: dt, row: dt.parentNode };
  });
  function line(k) { return rows[k] ? "of " + all + " pieces " + rows[k].words : "pieces, one stroke each."; }
  function show(k) {
    if (k === shown) return;
    shown = k;
    fig.setAttribute("data-show", k);
    b.textContent = rows[k] ? rows[k].n : all;
    words.textContent = line(k);
    keys.forEach(function (j) { if (rows[j]) rows[j].row.classList.toggle("said", j === k); });
  }
  /* the row names are buttons only where the print stands beside them */
  var wide = matchMedia("(min-width:75rem)");
  function dress() {
    keys.forEach(function (k) {
      var r = rows[k];
      if (!r) return;
      if (wide.matches && !r.press) {
        var btn = document.createElement("button");
        btn.type = "button";
        btn.className = "say-row";
        btn.textContent = r.label;
        btn.setAttribute("aria-pressed", "false");
        btn.addEventListener("click", function () {
          held = true;
          show(k);
          keys.forEach(function (j) { if (rows[j] && rows[j].press) rows[j].press.setAttribute("aria-pressed", String(j === k)); });
          live.textContent = r.n + " " + line(k);
        });
        r.dt.textContent = "";
        r.dt.appendChild(btn);
        r.press = btn;
      } else if (!wide.matches && r.press) {
        r.dt.textContent = r.label;
        r.press = null;
      }
    });
  }
  live = document.createElement("p");
  live.className = "sr";
  live.setAttribute("aria-live", "polite");
  fig.parentNode.appendChild(live);
  if (rows[said]) rows[said].row.classList.add("said");
  dress();
  if (wide.addEventListener) wide.addEventListener("change", dress);
  /* a table in the first window stays as it is written */
  ink.ready(function () {
    if (ink.inFirstWindow(list)) return;
    hand.follow(list, {
      /* from the table's head six tenths down to its head at the top of the
         window, a third of the way to each row, so that the print is in view
         for all three. It says where the reader is, not how far a drawing
         has got, so a jump does not leave it on the last row */
      place: true, at: 0, from: 0.6, to: 0,
      set: function (p) {
        if (held) return;
        show(p <= 0 ? "" : p <= 1 / 3 ? "p" : p <= 2 / 3 ? "c" : "f");
      }
    });
  });
})();

/* 3. Work and its shelves: the measured words. The line under each row is as
   long as the piece against the longest on the page; the build writes that
   share on the row and site.css draws it, faint, and whole in full ink where
   no script runs. Here it only takes its ink: as a row comes up the window an
   ink head runs along its line at one speed for every row, so it stops early
   under a short piece and late under a long one. One follow to a table, not
   one to a row. */
(function () {
  "use strict";
  var ink = window.pageInk, lists = [].slice.call(document.querySelectorAll("ol.stmt-list"));
  if (!ink || !lists.length) return;
  var again = [];
  lists.forEach(function (list) {
    var rows = [].slice.call(list.querySelectorAll(":scope > li[data-words]"));
    if (!rows.length) return;
    var ends = null, tall = 0;
    function measure() {
      var box = list.getBoundingClientRect();
      tall = box.height;
      ends = rows.map(function (li) { return li.hidden ? null : li.getBoundingClientRect().bottom - box.top; });
    }
    /* a row's ink is full once its line has risen a third of the window. In a
       scroll frame nothing is read here: the hand's p runs from 0, the head
       of the list at the foot of the window, to 1, its end at the head, so it
       says where the list is, and no table is laid out again because the one
       before it has just been written. Only what has changed is written */
    function draw(p) {
      if (!ends) measure();
      var H = innerHeight, top = p === undefined ? list.getBoundingClientRect().top : H - p * (H + tall);
      rows.forEach(function (li, i) {
        var k = li.inkDone || ends[i] === null ? 1 : Math.max(0, Math.min(1, (H - top - ends[i]) / (H * 0.34)));
        k = Math.round(k * 1000) / 1000;
        if (li.inkK === k) return;
        li.inkK = k;
        li.style.setProperty("--inkrow", k);
      });
    }
    /* a row the reader is looking at when it arrives is finished */
    function keep(test) { rows.forEach(function (li) { if (!li.hidden && test(li)) li.inkDone = true; }); }
    ink.ready(function () {
      keep(ink.inFirstWindow);
      hand.follow(list, { place: true, at: 0, from: 1, to: function () { return -list.offsetHeight / innerHeight; }, set: draw });
      /* the library filters and sorts its rows: measure again, and what is in
         the window after a press is the answer to it, so it is finished */
      new MutationObserver(function () {
        keep(function (li) { var r = li.getBoundingClientRect(); return r.top < innerHeight && r.bottom > 0; });
        ends = null;
        draw();
      }).observe(list, { childList: true, subtree: true, attributes: true, attributeFilter: ["hidden"] });
      if (window.ResizeObserver) new ResizeObserver(function () { ends = null; draw(); }).observe(list);
    });
    again.push(list);
  });

  /* A press that filters, sorts or picks a role changes what the rows say:
     their lines run in again, once, in under a fifth of a second. The words
     are there at once; only the ink is redrawn. Typing does not, or it would
     flicker at every letter. The background, if the page has one, is told. */
  function redraw() {
    if (hand.still.matches) return;
    again.forEach(function (list) { list.classList.remove("ink-again"); });
    if (again[0]) void again[0].offsetWidth;
    again.forEach(function (list) { list.classList.add("ink-again"); });
  }
  function pulse(e, role) {
    var x, y, t = e && e.target;
    if (e && e.clientX) { x = e.clientX; y = e.clientY; }
    else if (t && t.getBoundingClientRect) { var r = t.getBoundingClientRect(); x = r.left + r.width / 2; y = r.top + r.height / 2; }
    var d = {};
    if (x !== undefined) { d.x = x; d.y = y; }
    if (role) d.role = role;
    window.dispatchEvent(new CustomEvent("field:pulse", { detail: d }));
  }
  var last = null;
  document.addEventListener("click", function (e) { last = e; }, true);
  document.addEventListener("click", function (e) {
    if (e.target.closest && e.target.closest(".tools-bar .chip")) { redraw(); pulse(e); }
  });
  var sort = document.getElementById("sort");
  if (sort) sort.addEventListener("change", function (e) { redraw(); pulse(e); });
  document.addEventListener("lenschange", function (e) {
    redraw();
    pulse(last, e.detail && e.detail !== "all" ? e.detail : null);
  });
})();

/* 4. The library's filters: each group of choices is one stop for the Tab
   key, and the arrows, Home and End move inside it. */
(function () {
  "use strict";
  [].forEach.call(document.querySelectorAll(".shelf-page .tools-bar .chipset"), function (set) {
    var chips = [].slice.call(set.querySelectorAll(".chip"));
    if (chips.length < 2) return;
    function stop(at) { chips.forEach(function (c) { c.tabIndex = c === at ? 0 : -1; }); }
    set.setAttribute("role", "toolbar");
    stop(chips.filter(function (c) { return c.getAttribute("aria-pressed") === "true"; })[0] || chips[0]);
    set.addEventListener("click", function (e) { var c = e.target.closest(".chip"); if (c) stop(c); });
    set.addEventListener("keydown", function (e) {
      var i = chips.indexOf(e.target), n = chips.length, to = -1;
      if (i < 0 || e.altKey || e.ctrlKey || e.metaKey) return;
      if (e.key === "ArrowRight" || e.key === "ArrowDown") to = (i + 1) % n;
      else if (e.key === "ArrowLeft" || e.key === "ArrowUp") to = (i + n - 1) % n;
      else if (e.key === "Home") to = 0;
      else if (e.key === "End") to = n - 1;
      else return;
      e.preventDefault();
      stop(chips[to]);
      chips[to].focus();
    });
  });
})();

/* ---- round six: controls and colophon ----
   Both pages say they check themselves. The register lists what is claimed and
   the instrument draws one glyph for each record, and nothing said which mark
   was which claim. Pointing at a mark, or holding the focus on a column, writes
   the claim it belongs to on a line at the foot of the window and lights the
   column; pointing at a claim lights its column too. Pressing either goes to
   the other. Nothing is added to the built page, so without a script both
   tables read as they did. */
(function () {
  "use strict";
  var doc = document;
  var wall = doc.getElementById("page-wall"), reg = doc.getElementById("register-table");
  if (!wall || !reg || !wall.tHead) return;
  var ledger = doc.getElementById("falsifications");
  var heads = wall.tHead.rows[0].cells;            /* the first one is "page" */
  var cols = {}, names = {}, by = {}, i;
  for (i = 1; i < heads.length; i++) cols[heads[i].textContent.trim()] = i;
  var key = doc.querySelector("#instrument .inst-key");
  if (key) key.textContent.replace(/[;,]\s([A-Z]) ([^,;.]+)/g, function (all, l, n) { names[l] = n.trim(); return all; });

  function el(tag, cls, text) {
    var e = doc.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }
  function idsOf(row) {
    var k = row.getAttribute("data-k"), m = row.cells[1].textContent.match(/^checks? (.+)$/);
    return m ? m[1].split(/,\s*/) : k ? [k] : [];
  }

  /* the claims, and in each the words that name a column made into the way there */
  var rows = [].slice.call(reg.tBodies[0].rows).filter(function (r) { return r.cells.length === 4; });
  rows.forEach(function (row) {
    var cell = row.cells[1], said = cell.textContent, ids = idsOf(row);
    ids.forEach(function (id) { (by[id] = by[id] || []).push(row); });
    if (!ids.some(function (id) { return cols[id]; })) return;
    var numbered = /^checks? /.test(said);
    cell.textContent = numbered ? said.slice(0, said.indexOf(" ") + 1) : "";
    ids.forEach(function (id, n) {
      if (n) cell.appendChild(doc.createTextNode(", "));
      if (!cols[id]) { cell.appendChild(doc.createTextNode(id)); return; }
      var b = el("button", "cx-go", numbered ? id : said);
      b.type = "button";
      b.setAttribute("data-col", id);
      b.setAttribute("aria-label", (numbered ? "check " + id : said) + ", show its column in the instrument");
      cell.appendChild(b);
    });
  });

  /* the column heads are one tab stop, and the arrows walk along them */
  var stops = [];
  for (i = 1; i < heads.length; i++) {
    var s = heads[i].querySelector("span");
    if (!s) continue;
    var id = heads[i].textContent.trim();
    s.tabIndex = stops.length ? -1 : 0;
    s.setAttribute("role", "button");
    s.setAttribute("aria-label", (names[id] ? id + ", " + names[id] : "check " + id) + ", show its claim in the register");
    s.setAttribute("data-col", id);
    stops.push(s);
  }

  var read = el("div"), head = el("p", "cx-k"), body = el("p", "cx-c");
  read.id = "cx-read";
  read.setAttribute("role", "status");
  read.hidden = true;
  read.appendChild(head);
  read.appendChild(body);
  doc.body.appendChild(read);

  var group = null, litCol = 0, litRow = null, litRows = [], at = 0, touched = false;
  function column(n) {
    if (!group) {
      if (!n) return;
      group = doc.createElement("colgroup");
      for (var c = 0; c < heads.length; c++) group.appendChild(doc.createElement("col"));
      wall.insertBefore(group, wall.tHead);
    }
    if (litCol === n) return;
    if (litCol) group.children[litCol].className = "";
    litCol = n;
    if (n) group.children[n].className = "cx-lit";
  }
  function mark(list) {
    litRows.forEach(function (r) { r.classList.remove("cx-lit"); });
    litRows = list || [];
    litRows.forEach(function (r) { r.classList.add("cx-lit"); });
  }
  function page(row) {
    if (litRow === row) return;
    if (litRow) litRow.classList.remove("cx-lit");
    litRow = row;
    if (row) row.classList.add("cx-lit");
  }
  var GLYPHS = { "#": "held", "x": "failed", "?": "not measured for this build", "~": "held by a declared exception", "": "does not look at this page" };

  function claimLine(row) {
    var cell = row.cells[0], words = "", n;
    for (n = 0; n < cell.childNodes.length; n++) if (cell.childNodes[n].nodeType === 3) words += cell.childNodes[n].nodeValue;
    var state = row.cells[2].querySelector(".rg-st");
    return { words: words, state: state ? state.textContent : "" };
  }
  function show(id, cellRow, glyph) {
    var n = cols[id];
    if (!n) return;
    column(n);
    page(cellRow);
    var list = by[id] || [];
    mark(list);
    var name = names[id] ? "Column " + id + ", " + names[id] : "Check " + id;
    if (cellRow) name += " · " + cellRow.cells[0].textContent + " · " + GLYPHS[glyph];
    head.textContent = name;
    if (list.length) {
      var c = claimLine(list[0]);
      body.textContent = (list.length > 1 ? "The first of " + list.length + " claims that rest on it (" : "The claim that rests on it (")
        + c.state + "): " + c.words;
    } else body.textContent = "No claim in the register rests on this column.";
    open();
  }
  function claim(row) {
    var ids = idsOf(row).filter(function (id) { return cols[id]; });
    page(null);
    mark([row]);
    column(ids.length ? cols[ids[0]] : 0);
    if (!ids.length) { close(); return; }
    var n = cols[ids[0]], looked = 0, held = 0, unmeasured = 0;
    [].forEach.call(wall.tBodies[0].rows, function (r) {
      var g = r.cells[n] ? r.cells[n].textContent : "";
      if (g) looked++;
      if (g === "#" || g === "~") held++;
      if (g === "?") unmeasured++;
    });
    head.textContent = "This claim is " + (ids.length > 1 ? "columns " + ids.join(", ") : "column " + ids[0]) + " of the instrument";
    body.textContent = (ids.length > 1 ? "Column " + ids[0] : "The column") + " looks at " + looked + (looked === 1 ? " page" : " pages")
      + ": " + held + " held" + (unmeasured ? ", " + unmeasured + " not measured for this build" : "")
      + (looked - held - unmeasured ? ", " + (looked - held - unmeasured) + " failed" : "") + ". Press the check to go there.";
    open();
  }
  function open() {
    at = scrollY;
    read.hidden = false;
  }
  function close() {
    read.hidden = true;
    column(0);
    page(null);
    mark(null);
  }
  /* a finger leaves no pointer behind to say it has gone, so a screenful of
     scrolling is taken to mean it has */
  addEventListener("scroll", function () {
    if (!read.hidden && touched && Math.abs(scrollY - at) > innerHeight * .4) close();
  }, { passive: true });

  function still() { return matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth"; }
  function toClaim(id) {
    var list = by[id];
    if (!list) return;
    var to = list[0];
    var b = to.querySelector('[data-col="' + id + '"]');
    if (b) b.focus({ preventScroll: true });
    to.scrollIntoView({ block: "center", behavior: still() });
    show(id, null, "");
    at = to.getBoundingClientRect().top + scrollY - innerHeight / 2;
  }
  function toColumn(id) {
    var n = cols[id];
    if (!n) return;
    var th = heads[n], wrap = wall.parentNode, s = th.querySelector("span");
    if (s) { rove(s); s.focus({ preventScroll: true }); }
    wrap.scrollLeft = th.offsetLeft - wrap.clientWidth / 2;
    wall.tHead.scrollIntoView({ block: "center", behavior: still() });
    show(id, null, "");
    at = wall.tHead.getBoundingClientRect().top + scrollY - innerHeight / 2;
  }
  function rove(s) { stops.forEach(function (x) { x.tabIndex = x === s ? 0 : -1; }); }

  /* the ledger's lines for numbered checks name a column too */
  if (ledger) [].forEach.call(ledger.tBodies[0].rows, function (r) {
    if (cols[r.cells[0].textContent.replace(/^check /, "")]) r.classList.add("cx-line");
  });

  /* one listener of each kind for the three tables */
  function mine(node) { return node.closest && node.closest("#register, #instrument, #cx-read"); }
  function point(t) {
    var cell = t.closest("#page-wall td.g, #page-wall th.ic");
    if (cell) {
      var id = heads[cell.cellIndex].textContent.trim();
      var row = cell.tagName === "TD" ? cell.parentNode : null;
      show(id, row, row ? cell.textContent : "");
      return;
    }
    var go = t.closest("#register-table .cx-go");
    var line = t.closest("#register-table tbody tr");
    if (line && line.cells.length === 4) {
      if (go) show(go.getAttribute("data-col"), null, ""); else claim(line);
      return;
    }
    var led = ledger && t.closest("#falsifications tbody tr");
    if (led) {
      var name = led.cells[0].textContent.replace(/^check /, "");
      var letter = cols[name] ? name : null;
      if (letter) show(letter, null, "");
    }
  }
  /* a hand that moves, not a page that moves under a resting one: a jump must
     not rewrite the line. A finger is read by what it presses. */
  var last = null;
  doc.addEventListener("pointermove", function (e) {
    if (e.pointerType === "touch" || e.target === last) return;
    last = e.target;
    touched = false;
    if (!mine(e.target)) { if (!read.hidden) close(); return; }
    point(e.target);
  });
  doc.addEventListener("touchstart", function (e) {
    touched = true;
    if (!mine(e.target) && !read.hidden) close();
  }, { passive: true });
  doc.addEventListener("focusin", function (e) {
    var t = e.target;
    if (t.matches(".cx-go")) { show(t.getAttribute("data-col"), null, ""); return; }
    if (t.matches("#page-wall th span[data-col]")) { rove(t); show(t.getAttribute("data-col"), null, ""); return; }
    if (!mine(t) && !read.hidden) close();
  });
  /* the line must not lie on the control a keyboard reader has just come to.
     Only after a key that moves the focus, so that a jump is never cut short;
     a frame later, because the page scrolls to the control after focusing it */
  var keyed = false;
  doc.addEventListener("keydown", function (e) { keyed = e.key === "Tab" || /^(Arrow|Home$|End$)/.test(e.key); }, true);
  doc.addEventListener("pointerdown", function () { keyed = false; }, true);
  function uncover() {
    var t = doc.activeElement;
    if (read.hidden || !t || t === doc.body) return;
    var r = t.getBoundingClientRect(), top = read.getBoundingClientRect().top;
    if (r.bottom > top - 4 && r.top < innerHeight && r.height < top / 2) scrollBy({ top: r.bottom - top + 12, behavior: "instant" });
  }
  doc.addEventListener("focusin", function () { if (keyed) requestAnimationFrame(uncover); });
  doc.addEventListener("click", function (e) {
    var t = e.target;
    if (!t.closest) return;
    var go = t.closest(".cx-go");
    if (go) { toColumn(go.getAttribute("data-col")); return; }
    var mk = t.closest("#page-wall td.g, #page-wall th.ic, #falsifications tr.cx-line th");
    if (mk) {
      var id = mk.closest("#falsifications") ? mk.textContent.replace(/^check /, "") : heads[mk.cellIndex].textContent.trim();
      if (mk.tagName === "TD" && !mk.textContent) return;
      toClaim(id);
    }
  });
  doc.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && !read.hidden) { close(); return; }
    var t = e.target;
    if (!t.matches || !t.matches("#page-wall th span[data-col]")) return;
    var k = stops.indexOf(t), n = k;
    if (e.key === "ArrowRight") n = Math.min(stops.length - 1, k + 1);
    else if (e.key === "ArrowLeft") n = Math.max(0, k - 1);
    else if (e.key === "Home") n = 0;
    else if (e.key === "End") n = stops.length - 1;
    else if (e.key === "Enter" || e.key === " ") { e.preventDefault(); toClaim(t.getAttribute("data-col")); return; }
    else return;
    e.preventDefault();
    rove(stops[n]);
    stops[n].focus();
  });
})();

/* ---- round seven: Work ----
   The links between the pieces. Each row carries the pieces its own text links
   to (data-to, written by build/weave.py). Three things are made of that here.

   1. One fine curve for each link, in the margins the list leaves empty from
      1280 px up. A link to a piece further down the list runs down the left; a
      link to an earlier one runs up the right. The more rows a link passes, the
      further out it runs, and links that pass the same number of rows share a
      lane. A long one bends out, then runs straight on a whole pixel of the
      screen, so that sixteen side by side are still sixteen. The rows are measured and the curves drawn again whenever the list
      changes: a filter, a sort, names opened, a new width.
   2. The row under a moving pointer, or the one that holds the keyboard's
      focus, has its own curves in the accent, the title and number of each row
      they reach in the accent too,
      and its links named in the group's heading, where the group's note
      stands. A page that scrolls under a resting hand changes nothing, so a
      curve can be followed to its other end.
   3. "Linked pieces: N" becomes a button that opens the names as links, at
      every width.

   Nothing runs unless the list or the reader does something. */
(function () {
  "use strict";
  var doc = document;
  var groups = [].slice.call(doc.querySelectorAll(".shelf-page .lgroup"));
  if (!groups.length || !doc.querySelector(".lgroup li[data-to]")) return;
  var NS = "http://www.w3.org/2000/svg";
  /* px: the furthest lane, the widest step between lanes, how far down the
     furthest of the long curves bends, the mark at an end; and the rows a link
     may pass and still be a single arch */
  var OUT = 200, PITCH = 9, BEND = 430, DOT = 2.6, LONG = 9;
  var wide = window.matchMedia("(min-width:1280px)"), still = window.matchMedia("(prefers-reduced-motion:reduce)");
  var by = {}, rows = [], links = [];

  function round(v) { return Math.round(v * 100) / 100; }
  function el(tag, cls, text) {
    var e = doc.createElement(tag);
    if (cls) e.className = cls;
    if (text) e.textContent = text;
    return e;
  }
  var sets = groups.map(function (g) {
    var s = { g: g, list: g.querySelector("ol.index"), head: g.querySelector(".grouphead"), rows: [], sides: null, room: 0 };
    s.note = s.head.querySelector(".gnote");
    s.rest = s.note.textContent;
    [].forEach.call(s.list.querySelectorAll("li[data-kind]"), function (li) {
      var a = li.querySelector("h3 a");
      var r = { li: li, set: s, a: a, t: a.textContent, slug: li.querySelector("[data-dossier]").getAttribute("data-dossier"),
                num: li.querySelector(".num"), to: [], from: [], y: 0, at: -1, on: [] };
      by[r.slug] = li._links = r;
      s.rows.push(r); rows.push(r);
    });
    return s;
  });
  rows.forEach(function (r) {
    (r.li.getAttribute("data-to") || "").split(" ").forEach(function (slug) {
      var o = by[slug];
      if (o) { r.to.push(o); o.from.push(r); links.push([r, o]); }
    });
  });

  /* ------------------------------------------------------- the curves */
  function sides(s) {
    if (!s.sides) s.sides = ["l", "r"].map(function (k) {
      var svg = doc.createElementNS(NS, "svg"), part = {};
      svg.setAttribute("class", "wv wv-" + k);
      svg.setAttribute("aria-hidden", "true");
      svg.setAttribute("focusable", "false");
      [["rest", "g"], ["lit", "path"], ["to", "path"], ["from", "path"]].forEach(function (p) {
        part[p[0]] = svg.appendChild(doc.createElementNS(NS, p[1]));
        part[p[0]].setAttribute("class", "wv-" + p[0]);
      });
      s.g.appendChild(svg);
      return part;
    });
    return s.sides;
  }
  var keyN = doc.querySelector(".wv-key b"), queued = 0;
  function draw() {
    queued = 0;
    /* read everything first, then write */
    var wideNow = wide.matches, W = doc.documentElement.clientWidth, seen = [], far = {};
    if (wideNow) face();
    sets.forEach(function (s) {
      var top = 0, box, h, n;
      s.rows.forEach(function (r) { r.on = []; r.at = -1; });
      if (s.g.hidden) return;
      if (wideNow) {
        box = s.g.getBoundingClientRect(); top = box.top;
        s.left = box.left; s.right = box.right;
        s.margin = Math.min(box.left, W - box.right);
        h = s.head.querySelector("h2").getBoundingClientRect();
        n = s.head.querySelector(".gcount").getBoundingClientRect();
        s.room = n.left - h.right - 2 * (parseFloat(getComputedStyle(s.head).columnGap) || 12);
      }
      [].slice.call(s.list.children).filter(function (li) { return li._links && !li.hidden; }).forEach(function (li, i) {
        var r = li._links, b;
        r.at = i;
        if (wideNow) { b = r.num.getBoundingClientRect(); r.y = round(b.top + b.height / 2 - top); }
      });
    });
    links.forEach(function (l) {
      if (l[0].at < 0 || l[1].at < 0 || l[0].set !== l[1].set) return;
      seen.push(l);
      far[Math.abs(l[0].at - l[1].at)] = 1;
    });
    if (keyN) keyN.textContent = (seen.length === links.length ? "" : seen.length + " of ") + links.length;
    if (!wideNow) { if (lit) light(lit, true); return; }
    var lanes = Object.keys(far).map(Number).sort(function (a, b) { return a - b; }), dpr = window.devicePixelRatio || 1;
    sets.forEach(function (s) {
      if (s.g.hidden) return;
      var slim = s.margin < 64, GAP = slim ? 7 : 10, B = Math.min(OUT, s.margin - GAP - (slim ? 3 : 6)), near = Math.min(B * 0.17, 26), at = {};
      /* The long ones lie side by side for a long way, so they stand a whole
         number of the screen's pixels apart, and never fewer than two. Where the
         margin is too slim for that and the arches too, the two share it */
      var short = lanes.filter(function (d) { return d <= LONG; }), long = lanes.slice(short.length);
      var step = Math.min(PITCH, (B - near) / Math.max(1, lanes.length - 1));
      var apart = Math.max(2, Math.floor(step * dpr)) / dpr, from = B - apart * Math.max(0, long.length - 1);
      var room = long.length ? Math.max(from - apart, B * 0.55) : B;
      step = Math.min(PITCH, (room - near) / Math.max(1, short.length - 1));
      short.forEach(function (d, i) { at[d] = near + i * step; });
      from = Math.min(from, short.length ? near + short.length * step + apart * 2 : near);
      long.forEach(function (d, i) { at[d] = Math.max(from, 3) + i * apart; });
      /* a straight run stands in the middle of a pixel of the screen */
      function lane(d, side) {
        var x = side ? s.right + GAP + at[d] : s.left - GAP - at[d];
        x = (Math.floor(x * dpr) + 0.5) / dpr;
        return Math.round((side ? x - s.right : x - s.left) * 1000) / 1000;
      }
      var out = ["", ""];
      seen.forEach(function (l) {
        if (l[0].set !== s) return;
        var a = l[0], b = l[1], side = b.at > a.at ? 0 : 1, dir = side ? 1 : -1, x = dir * GAP;
        /* a quarter of an ellipse out, a straight run if there is far to go, and a quarter back */
        var rowsBy = Math.abs(a.at - b.at), c = lane(rowsBy, side), way = b.y > a.y ? 1 : -1, h = Math.abs(b.y - a.y) / 2;
        if (rowsBy > LONG) h = Math.min(h, BEND * (0.3 + 0.7 * at[rowsBy] / B));
        h *= way;
        var k = round(x + (c - x) * 0.5523), d = "M" + x + " " + a.y + "C" + k + " " + a.y + " " + c + " " + round(a.y + h * 0.4477) + " " + c + " " + round(a.y + h) +
          "V" + round(b.y - h) + "C" + c + " " + round(b.y - h * 0.4477) + " " + k + " " + b.y + " " + x + " " + b.y;
        out[side] += '<path data-link="' + a.slug + " " + b.slug + '" d="' + d + '"/>';
        a.on.push([side, d, "to", x, b.y]);
        b.on.push([side, d, "from", x, a.y]);
      });
      sides(s).forEach(function (part, i) { part.rest.innerHTML = out[i]; });
    });
    if (lit) light(lit, true);
  }
  function queue() { if (!queued) queued = requestAnimationFrame(draw); }

  /* ------------------------------------------------ the row being read */
  var lit = null, over = null, held = null, ctx = null, widths = {};
  /* how wide a name is, set as the note is. The face is asked for while the
     page is being measured anyway, so pointing at a row never has to */
  function face() {
    var f = getComputedStyle(sets[0].note), font = "560 " + f.fontSize + " " + f.fontFamily;
    if (!ctx) ctx = doc.createElement("canvas").getContext("2d");
    if (ctx.font !== font) { ctx.font = font; widths = {}; }
  }
  function wid(s) { return widths[s] || (widths[s] = ctx.measureText(s).width * 1.01); }
  /* a row's links in the three ways a piece can be linked; the three add up to
     the count the row prints */
  function kinds(r) {
    var both = r.to.filter(function (o) { return r.from.indexOf(o) > -1; });
    function rest(l) { return l.filter(function (o) { return both.indexOf(o) < 0; }); }
    return [["Both ways", both, "both"], ["Links to", rest(r.to), "to"], ["Linked from", rest(r.from), "from"]]
      .filter(function (p) { return p[1].length; });
  }
  /* the count first, as the row says it, then its parts, then as many names as
     the line holds and how many more */
  function say(r) {
    var note = r.set.note, parts = kinds(r), names = [].concat.apply([], parts.map(function (p) { return p[1]; }));
    var k, n = names.length, room = r.set.room - 24, w, all = "Linked pieces: " + n;
    note.textContent = "";
    note.appendChild(el("b", "", all));
    room -= wid(all) + 12;
    parts.forEach(function (p) {
      var s = p[0] + ": " + p[1].length, b;
      note.appendChild(doc.createTextNode(" "));
      b = note.appendChild(el("span", "wv-p"));
      if (p[2] !== "from") b.appendChild(el("i", "wv-m wv-m-to"));
      if (p[2] !== "to") b.appendChild(el("i", "wv-m"));
      b.appendChild(doc.createTextNode(s));
      room -= wid(s) + (p[2] === "both" ? 34 : 24);
    });
    note.appendChild(doc.createTextNode(" "));
    function tail(k) { return k === n ? "" : " and " + (n - k) + " more"; }
    for (k = n; k > 0; k--) {
      w = wid(tail(k));
      names.slice(0, k).forEach(function (o) { w += wid(o.t) + wid(", "); });
      if (w <= room) break;
    }
    if (k) note.appendChild(doc.createTextNode(names.slice(0, k).map(function (o) { return o.t; }).join(", ") + tail(k)));
  }
  function light(r, again) {
    if (r === lit && !again) return;
    if (lit) {
      if (lit.set.sides) lit.set.sides.forEach(function (p) { ["lit", "to", "from"].forEach(function (k) { p[k].setAttribute("d", ""); }); });
      lit.li.classList.remove("wv-here");
      lit.to.concat(lit.from).forEach(function (o) { o.li.classList.remove("wv-at"); });
      if (!r || r.set !== lit.set) { lit.set.note.textContent = lit.set.rest; lit.set.note.classList.remove("wv-say"); }
    }
    lit = null;
    /* with no margins there are no curves, and the names opened under a row
       still mark the pieces they name, to be met again down the list */
    if (r && !wide.matches && (r.to.length || r.from.length)) {
      lit = r;
      r.li.classList.add("wv-here");
      r.to.concat(r.from).forEach(function (o) { o.li.classList.add("wv-at"); });
      return;
    }
    if (!r || !wide.matches || !r.on.length) {
      if (r) { r.set.note.textContent = r.set.rest; r.set.note.classList.remove("wv-say"); }
      return;
    }
    lit = r;
    var d = [{ lit: "", to: "", from: "" }, { lit: "", to: "", from: "" }], many = [0, 0];
    r.on.forEach(function (c) { many[c[0]]++; d[c[0]].lit += c[1]; d[c[0]][c[2]] += "M" + (c[3] - DOT) + " " + c[4] + "a" + DOT + " " + DOT + " 0 1 0 " + 2 * DOT + " 0a" + DOT + " " + DOT + " 0 1 0 " + -2 * DOT + " 0"; });
    r.set.sides.forEach(function (p, i) {
      for (var k in d[i]) p[k].setAttribute("d", d[i][k]);
      /* many curves that run side by side stay curves, not one band */
      p.lit.style.strokeWidth = many[i] > 6 ? 0.8 : "";
      if (!again && many[i] && !still.matches && p.lit.animate) p.lit.animate([{ opacity: 0.15 }, { opacity: 1 }], { duration: 130, easing: "ease-out" });
    });
    r.li.classList.add("wv-here");
    r.to.concat(r.from).forEach(function (o) { o.li.classList.add("wv-at"); });
    r.set.note.classList.add("wv-say");
    say(r);
  }
  function now() { light(over || held); }
  function rowOf(t) { var li = t && t.closest && t.closest(".lgroup li[data-kind]"); return li ? li._links : null; }
  var last = null;
  doc.addEventListener("pointermove", function (e) {
    if (e.pointerType === "touch" || e.target === last) return;
    last = e.target;
    over = rowOf(e.target);
    now();
  }, { passive: true });
  doc.documentElement.addEventListener("pointerleave", function () { last = over = null; now(); });
  doc.addEventListener("focusin", function (e) {
    var r = rowOf(e.target);
    held = r && e.target.matches(":focus-visible") ? r : null;
    if (held) { over = null; now(); } else if (!over) now();
  });
  doc.addEventListener("focusout", function (e) { if (!e.relatedTarget && held) { held = null; now(); } });

  /* ------------------------------------------------ the names, pressed */
  function open(r, b) {
    var id = "links-" + r.slug, box = doc.getElementById(id), show;
    if (!box) {
      box = el("dl", "lk"); box.id = id; box.hidden = true;
      kinds(r).forEach(function (p) {
        var row = box.appendChild(el("div")), dd;
        row.appendChild(el("dt", "", p[0] + ": " + p[1].length));
        dd = row.appendChild(el("dd"));
        p[1].forEach(function (o) { var a = dd.appendChild(el("a", "", o.t)); a.href = o.a.getAttribute("href"); });
      });
      b.parentNode.parentNode.insertBefore(box, b.parentNode.nextSibling);
      b.setAttribute("aria-controls", id);
    }
    show = box.hidden;
    box.hidden = !show;
    b.setAttribute("aria-expanded", show ? "true" : "false");
    if (!over) { held = show ? r : null; now(); }
  }
  rows.forEach(function (r) {
    var s = r.li.querySelector(".dossier-cites"), b;
    if (!s) return;
    b = el("button", "dossier-cites lk-b", s.textContent);
    b.type = "button";
    b.setAttribute("aria-expanded", "false");
    b.addEventListener("click", function () { open(r, b); });
    s.parentNode.replaceChild(b, s);
  });

  /* the first drawing comes from the observer, once the list has its size */
  var list = new MutationObserver(queue), size = window.ResizeObserver ? new ResizeObserver(function () { cancelAnimationFrame(queued); draw(); }) : null;
  sets.forEach(function (s) {
    list.observe(s.g, { attributes: true, attributeFilter: ["hidden"] });
    list.observe(s.list, { childList: true, subtree: true, attributes: true, attributeFilter: ["hidden"] });
    if (size) size.observe(s.list);
  });
  addEventListener("resize", queue);
  if (doc.fonts && doc.fonts.ready) doc.fonts.ready.then(function () { widths = {}; if (ctx) rows.forEach(function (r) { wid(r.t); }); });
  if (!size) queue();
})();

/* Controls on a narrow window: its three tables are tens of thousands of
   pixels long there, so each is shut once, as the page opens. The page is
   written with them open. Whatever leads into one opens it first: an address
   that names it, a link on the page, a press on a check's number or on a mark
   that goes to the other table. Paper gets all three. */
(function () {
  "use strict";
  var doc = document, folds = [].slice.call(doc.querySelectorAll("details.cfold")), shut = [];
  if (!folds.length) return;
  function holding(id) {
    var t = id && doc.getElementById(id);
    if (!t) return null;
    /* the table itself, something inside it, or the section a table is all of */
    return folds.filter(function (f) { return f.contains(t) || t.contains(f) && t.querySelectorAll("details.cfold").length === 1; })[0] || null;
  }
  function named(href) { var i = href.indexOf("#"); return i < 0 ? "" : decodeURIComponent(href.slice(i + 1)); }
  function reach(id, go) {
    var f = holding(id);
    if (!f) return;
    f.open = true;
    if (go) doc.getElementById(id).scrollIntoView({ behavior: "instant", block: "start" });
  }
  if (matchMedia("(max-width:59.99rem)").matches) {
    var asked = named(location.hash), keep = holding(asked);
    folds.forEach(function (f) { if (f !== keep) f.open = false; });
    /* the browser goes to the address once more as the page finishes loading,
       to where it stood before the folds were shut, so this comes after it */
    if (keep) addEventListener("load", function () { setTimeout(function () { reach(asked, true); }, 0); });
  }
  addEventListener("hashchange", function () { reach(named(location.hash), true); });
  /* before the presses above act on what they find */
  doc.addEventListener("click", function (e) {
    var t = e.target.closest ? e.target : null, a = t && t.closest('a[href^="#"]');
    if (a) reach(named(a.getAttribute("href")), false);
    else if (t && t.closest(".cx-go")) reach("page-wall");
    else if (t && t.closest("#page-wall td.g, #page-wall th.ic, #falsifications tr.cx-line th")) reach("register-table");
  }, true);
  doc.addEventListener("keydown", function (e) {
    if ((e.key === "Enter" || e.key === " ") && e.target.matches && e.target.matches("#page-wall th span[data-col]")) reach("register-table");
  }, true);
  /* shut from far down its table, the reader is left at its name */
  folds.forEach(function (f) {
    f.addEventListener("toggle", function () { if (!f.open && f.getBoundingClientRect().top < 0) f.scrollIntoView({ behavior: "instant", block: "start" }); });
  });
  addEventListener("beforeprint", function () { shut = folds.filter(function (f) { return !f.open; }); shut.forEach(function (f) { f.open = true; }); });
  addEventListener("afterprint", function () { shut.forEach(function (f) { f.open = false; }); shut = []; });
})();

/* ---- round seven: Selected ----
   Each of the seven plates is inked once by the scroll. Its shapes are true
   from the start; only their tone follows the one number site.css is told. A
   plate already in the window when the page opens stands inked. */
(function () {
  "use strict";
  var ink = window.pageInk, plates = document.querySelectorAll(".selected-review .pl");
  if (!ink || !plates.length) return;
  ink.ready(function () {
    [].forEach.call(plates, function (pl) {
      if (ink.inFirstWindow(pl)) return;
      hand.follow(pl, { from: 0.94, to: 0.52, set: function (p) { pl.style.setProperty("--p", p.toFixed(4)); } });
    });
  });
})();
