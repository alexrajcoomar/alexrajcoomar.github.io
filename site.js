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
  var ROLES = { audit: "Audit", tax: "Tax", fpa: "FP&A", data: "Data", consulting: "Consulting" };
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
     offer. It never calls for attention. A switch is an exposure change: a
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
  if (themesel) {
    for (var pi = 0; pi < picks.length; pi++) {
      picks[pi].addEventListener("click", function () { switchTheme(this.getAttribute("data-pick")); });
    }
    paintTheme();
    if (window.matchMedia) {
      var mq = matchMedia("(prefers-color-scheme: dark)");
      if (mq.addEventListener) mq.addEventListener("change", paintTheme);
    }
    /* the pressed chip follows the attribute however it is set */
    new MutationObserver(paintTheme).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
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
    var tick = false;
    function run() {
      tick = false;
      /* and never over the last line of the footer, which has its own links */
      b.classList.toggle("on", (window.scrollY || document.documentElement.scrollTop) > 900 && !(foot && foot.getBoundingClientRect().top < innerHeight));
    }
    addEventListener("scroll", function () {
      if (!tick) { tick = true; requestAnimationFrame(run); }
    }, { passive: true });
    run();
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
    var ROLES_CANON = { audit: "Audit", tax: "Tax", fpa: "FP&A", data: "Data", consulting: "Consulting" };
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
       digit-first IDs and all 53 trailing-hyphen IDs without querySelector). */
    function resolveFragment() {
      if (!location.hash || location.hash.length < 2) return;
      var id = location.hash.slice(1);
      try { id = decodeURIComponent(id); } catch (e) {}
      var target = document.getElementById(id);
      if (!target) return;
      var anc = target.parentElement;
      while (anc) {
        if (anc.tagName === "DETAILS" && !anc.open) anc.open = true;
        anc = anc.parentElement;
      }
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
    var FINDING_URL = {
      all: "flagged-in-hindsight.html",
      audit: "flagged-in-hindsight.html",
      tax: "would-you-sign.html",
      fpa: "dollarama-desk.html",
      data: "disappearing-exception.html",
      consulting: "crucible-cockpit.html"
    };
    var wrap = host.closest(".descent-globe");
    /* One spelling of a position angle everywhere it is printed: rounded to
       the tenth first, so 9.96 reads 010.0 and 359.97 reads 000.0, then
       padded to three integer digits. A document at the centre of the disc
       has no bearing, and says so. */
    function fmtPA(deg) {
      if (deg == null || !isFinite(deg)) return "centred";
      var t = Math.round(deg * 10) / 10;
      if (t >= 360) t -= 360;
      var s = t.toFixed(1);
      while (s.length < 5) s = "0" + s;
      return s + "\u00b0";
    }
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
        /* the role's first flagship, which the sphere comes to rest facing */
        for (var lj = 0; lj < urls.length && lensFirst < 0; lj++) {
          for (var lk2 = 0; lk2 < docs.length; lk2++) if (docs[lk2].u === urls[lj]) { lensFirst = lk2; break; }
        }
      }
      host.setAttribute("data-lens-lit", lensLit ? lensLit.filter(Boolean).length : "all");
      setBeacons(v);
    }
    var card = document.getElementById("atlasmini-card");
    var cardT = card && card.querySelector(".gc-t"), cardD = card && card.querySelector(".gc-d");
    /* A fine pointer hovers; a coarse one taps. A tap locks the document it
       lands on, so the chords and the card hold until the next tap, and the
       card's name is the link that opens it. */
    var fine = !!(window.matchMedia && window.matchMedia("(pointer:fine)").matches);
    var locked = false;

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
    /* the reader's own turn (drag) rides on top of the descent's camera */
    var offYaw = 0, offPitch = 0, curDoc = -1;
    /* the camera may tip to just short of the pole: the placement puts real
       documents there (the lattice's first point is the pole itself), and a
       camera that cannot face them cannot keep the descent's promise */
    var PITCH_MAX = Math.PI / 2 - 0.02;
    /* The light: a halo outside the limb, the way the Atlas page's
       silhouette is drawn, and a broader, fainter one on the ground behind.
       Both sit outside the disc on purpose: a gradient laid over the marks
       would darken the ground every mark is measured against. Lighting,
       not data; data-light="off" removes it. */
    var lit = host.getAttribute("data-light") !== "off";
    function size() {
      var r = host.getBoundingClientRect();
      dpr = Math.min(2, window.devicePixelRatio || 1);
      W = Math.max(160, r.width);
      H = Math.max(120, r.height);
      cv.width = Math.round(W * dpr);
      cv.height = Math.round(H * dpr);
      cv.style.width = W + "px";
      cv.style.height = H + "px";
      if (host.getAttribute("data-horizon") === "1" && window.innerWidth < 1024) {
        R = Math.max(W * 0.56, H * 1.24);
      } else {
        var fill = +host.getAttribute("data-fill") || 0.395;
        R = Math.min(W, H) * (W < 530 ? Math.min(0.42, fill + 0.015) : fill);
      }
      S = Math.max(0.88, R / 154);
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
        SZ = new Float32Array(pts.length);
    var cx = 0, cy = 0, _cy1 = 1, _sy1 = 0, _cp1 = 1, _sp1 = 0;
    function project(v) {
      var x1 = v[0] * _cy1 + v[2] * _sy1;
      var z1 = -v[0] * _sy1 + v[2] * _cy1;
      var y2 = v[1] * _cp1 - z1 * _sp1;
      var z2 = v[1] * _sp1 + z1 * _cp1;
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
      var A = nrm(a.p), B = nrm(b.p);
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
    /* The bezel's geometry and metal, shared by the scale, the vernier, the
       position-angle index and the beacons that must stay clear of it. */
    var RS_K = 1.112, RO_K = 1.132, RN_OFF = 10.5;
    /* The instrument is one neutral metal; the accent is kept for what is
       being read: the index, its vernier, and the leaders to a document. */
    function bezelMetal(isDark) { return isDark ? "#b9bbc1" : "#66635a"; }
    function indexInk() { return C.i; }
    var bzl = null, bzlKey = "";
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { bzlKey = ""; });
    function drawEngravedScale(isDark, small, pa) {
      var key = [R, cx, cy, W, H, dpr, isDark, small].join();
      if (key !== bzlKey) {
        bzl = bzl || document.createElement("canvas");
        if (bzl.width !== cv.width || bzl.height !== cv.height) { bzl.width = cv.width; bzl.height = cv.height; }
        var live = ctx;
        ctx = bzl.getContext("2d");
        ctx.setTransform(1, 0, 0, 1, 0, 0);
        ctx.clearRect(0, 0, bzl.width, bzl.height);
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        engraveScale(isDark, small);
        ctx = live;
        bzlKey = key;
      }
      ctx.save();
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.drawImage(bzl, 0, 0);
      ctx.restore();
      if (!small && pa && pa.deg != null) drawVernier(pa.deg, R * RS_K, R * RO_K, indexInk(), isDark);
    }
    function engraveScale(isDark, small) {
      var Rs = R * RS_K, Ro = R * RO_K, Ri = R * 1.036;
      var brass = bezelMetal(isDark);
      /* the minor ticks are the faintest ink on the plate; on paper they
         need more weight to read at all */
      var ice = isDark ? "#b2ccf5" : "#14509b";
      var thin = small ? 0.72 : 1;
      var deg = Math.PI / 180;
      ctx.save();
      ctx.translate(cx, cy);
      /* outer ring, the divided circle the ticks hang from, inner ring */
      ctx.strokeStyle = rgba(brass, isDark ? 0.24 : 0.28);
      ctx.lineWidth = 0.55;
      ctx.beginPath(); ctx.arc(0, 0, Ro, 0, Math.PI * 2); ctx.stroke();
      ctx.strokeStyle = rgba(brass, isDark ? 0.58 : 0.56);
      ctx.lineWidth = 0.8;
      ctx.beginPath(); ctx.arc(0, 0, Rs, 0, Math.PI * 2); ctx.stroke();
      ctx.strokeStyle = rgba(ice, isDark ? 0.36 : 0.34);
      ctx.lineWidth = 0.55;
      ctx.beginPath(); ctx.arc(0, 0, Ri, 0, Math.PI * 2); ctx.stroke();
      for (var i = 0; i < 360; i++) {
        var card = i % 90 === 0, maj30 = i % 30 === 0, maj10 = i % 10 === 0, maj5 = i % 5 === 0;
        var len = (card ? 15 : maj30 ? 13 : maj10 ? 10 : maj5 ? 6.5 : 3.5) * thin;
        ctx.strokeStyle = rgba(maj10 ? brass : ice, card ? 0.96 : maj5 ? 0.82 : (isDark ? 0.42 : 0.55));
        ctx.lineWidth = card ? 1.25 : maj10 ? 0.95 : 0.55;
        ctx.beginPath();
        ctx.moveTo(0, -Rs + 0.5);
        ctx.lineTo(0, -Rs + len);
        ctx.stroke();
        if (card && !small) {
          ctx.fillStyle = rgba(brass, 0.92);
          ctx.beginPath();
          ctx.moveTo(0, -Ro - 2.4);
          ctx.lineTo(2.4, -Ro);
          ctx.lineTo(0, -Ro + 2.4);
          ctx.lineTo(-2.4, -Ro);
          ctx.closePath();
          ctx.fill();
        }
        if (i % 30 === 0 && !small) {
          ctx.save();
          ctx.fillStyle = rgba(brass, card ? 0.96 : 0.82);
          ctx.font = (card ? "600 10px " : "500 9.5px ") + "'IBMPlexMono', ui-monospace, monospace";
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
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
    /* A direct vernier riding the index: ten divisions spanning nine degrees
       of the main scale, zero at the position angle. The division that meets
       a main-scale degree names the tenth, so the angle the page prints to a
       tenth can be read off the bezel itself. Its ticks rise outward from the
       divided circle, under the numerals' band. */
    function drawVernier(paDeg, Rs, Ro, brass, isDark) {
      var t = Math.round(paDeg * 10) / 10;
      var tenth = Math.round((t - Math.floor(t)) * 10) % 10;
      var deg = Math.PI / 180;
      ctx.save();
      ctx.translate(cx, cy);
      ctx.strokeStyle = rgba(brass, isDark ? 0.5 : 0.55);
      ctx.lineWidth = 0.6;
      ctx.beginPath();
      ctx.arc(0, 0, Rs + 5.2, (paDeg - 90) * deg, (paDeg + 9 - 90) * deg);
      ctx.stroke();
      for (var v = 0; v <= 10; v++) {
        var hitTick = v === tenth;
        var len = v === 0 || v === 10 ? 7.5 : v === 5 ? 6.4 : 5.2;
        ctx.save();
        ctx.rotate((paDeg + 0.9 * v) * deg);
        ctx.strokeStyle = rgba(brass, hitTick ? 1 : (isDark ? 0.72 : 0.78));
        ctx.lineWidth = hitTick ? 1.5 : 0.7;
        ctx.beginPath();
        ctx.moveTo(0, -Rs - 0.4);
        ctx.lineTo(0, -Rs - (hitTick ? len + 1.5 : len));
        ctx.stroke();
        ctx.restore();
      }
      /* the index letter, set outside the numerals' band */
      ctx.save();
      ctx.rotate(paDeg * deg);
      ctx.fillStyle = rgba(brass, 0.95);
      ctx.font = "600 8.5px 'IBMPlexMono', ui-monospace, monospace";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      var rl = Ro + RN_OFF + 11;
      if (paDeg > 90 && paDeg < 270) { ctx.translate(0, -rl); ctx.rotate(Math.PI); ctx.fillText("PA", 0, 0); }
      else ctx.fillText("PA", 0, -rl);
      ctx.restore();
      ctx.restore();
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
      var brass = isDark ? "#b9bbc1" : "#66635a";
      var ice = isDark ? "#a9c4ee" : "#3d5f8f";
      var step = (dragT || springOn) && small ? 2 : 1;
      var dim = lensLit ? 0.46 : 0.6;
      var tags = [];
      for (var k = 1; k < contourLines.length; k += step) {
        var a = contourLines[k];
        if (!a || !a.length) continue;
        var index = k % 4 === 0, best = null, bestZ = 0.35;
        ctx.beginPath();
        for (var j = 0; j < a.length; j += 6) {
          var zr = a[j + 2] * _cy1 - a[j] * _sy1, z0 = a[j + 1] * _sp1 + zr * _cp1;
          if (z0 < 0) continue;
          var zs = a[j + 5] * _cy1 - a[j + 3] * _sy1;
          if (a[j + 4] * _sp1 + zs * _cp1 < -0.05) continue;
          var ax = cx + (a[j] * _cy1 + a[j + 2] * _sy1) * R, ay = cy - (a[j + 1] * _cp1 - zr * _sp1) * R;
          ctx.moveTo(ax, ay);
          ctx.lineTo(cx + (a[j + 3] * _cy1 + a[j + 5] * _sy1) * R, cy - (a[j + 4] * _cp1 - zs * _sp1) * R);
          if (index && z0 > bestZ && z0 < 0.93) { bestZ = z0; best = [ax, ay]; }
        }
        ctx.strokeStyle = rgba(k > 12 ? brass : ice, Math.min(1, dim * (0.22 + 0.018 * k) * (isDark ? 1 : 1.3)));
        ctx.lineWidth = index ? 0.98 : 0.68;
        ctx.stroke();
        if (best && !small) tags.push([best[0], best[1], k]);
      }
      /* the index contours carry their level, so the field states what it
         measures; the plate specification names the kernel. The link preview
         shows the globe without its key, so it asks for no levels. */
      if (!tags.length || dragT || host.hasAttribute("data-no-levels")) return;
      ctx.save();
      ctx.font = "500 8px 'IBMPlexMono', ui-monospace, monospace";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.lineWidth = 3;
      ctx.strokeStyle = isDark ? "rgba(8,24,36,0.9)" : "rgba(244,242,235,0.92)";
      ctx.fillStyle = rgba(isDark ? ice : "#0f4f6b", dim * (isDark ? 0.9 : 0.95));
      for (var ti = 0; ti < tags.length; ti++) {
        ctx.strokeText(String(tags[ti][2]), tags[ti][0], tags[ti][1]);
        ctx.fillText(String(tags[ti][2]), tags[ti][0], tags[ti][1]);
      }
      ctx.restore();
    }
    /* The position angle of one document, measured once per paint: the
       bearing, clockwise from the top of the plate, from the sphere's centre
       to its mark. A mark within half a pixel of the centre has no bearing. */
    function paOf(di) {
      if (di < 0 || !docs[di]) return null;
      var s = project(nrm(docs[di].p));
      var dx = s[0] - cx, dy = s[1] - cy;
      var centred = Math.sqrt(dx * dx + dy * dy) <= 0.5;
      var rad = centred ? 0 : Math.atan2(dx, -dy);
      return { doc: di, s: s, rad: rad, deg: centred ? null : (rad * 180 / Math.PI + 360) % 360,
               far: s[2] < 0, label: fmtPA(centred ? null : (rad * 180 / Math.PI + 360) % 360) };
    }
    function drawPositionAngleLeader(pa, isDark) {
      var d = docs[pa.doc], s = pa.s;
      var Rs = R * RS_K;
      var brass = indexInk();
      ctx.save();
      ctx.strokeStyle = rgba(brass, pa.far ? 0.6 : 0.92);
      ctx.lineWidth = 1.15;
      if (pa.deg != null && !(curEx >= 0 && hover < 0 && window.innerWidth >= 1024)) {
        var ex = cx + Math.sin(pa.rad) * Rs, ey = cy - Math.cos(pa.rad) * Rs;
        /* the leader leaves the target ring rather than its centre */
        var ux = ex - s[0], uy = ey - s[1], ul = Math.sqrt(ux * ux + uy * uy) || 1;
        if (pa.far) ctx.setLineDash([3, 3]);
        ctx.beginPath();
        ctx.moveTo(s[0] + ux / ul * 6.5, s[1] + uy / ul * 6.5);
        ctx.lineTo(ex, ey);
        ctx.stroke();
        ctx.setLineDash([]);
        ctx.beginPath();
        ctx.arc(ex, ey, 2.6, 0, Math.PI * 2);
        ctx.fillStyle = brass;
        ctx.fill();
      }
      ctx.beginPath();
      ctx.arc(s[0], s[1], 6.5, 0, Math.PI * 2);
      ctx.strokeStyle = brass;
      ctx.lineWidth = 1.3;
      ctx.stroke();
      ctx.restore();
      host.setAttribute("data-pa", pa.deg == null ? "" : pa.deg.toFixed(2));
      host.setAttribute("data-pa-label", pa.label);
      host.setAttribute("data-pa-doc", d.t);
      var badges = document.querySelectorAll('.lens-find-pa[data-pa-for="' + curLens + '"]');
      var txt = (pa.deg == null ? "PA centred" : "PA " + pa.label) + " \u00b7 " + (pa.far ? "far limb" : "marked on sphere");
      for (var bi = 0; bi < badges.length; bi++) {
        if (badges[bi].textContent !== txt) badges[bi].textContent = txt;
      }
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
      var hd = hover >= 0 && own.length ? own[hover] : curDoc;
      var findDoc = FINDING_URL[curLens] ? docAt[FINDING_URL[curLens]] : -1;
      var pa = paOf(hd >= 0 ? hd : findDoc);
      /* 1. The engraved, screen-fixed divided circle, with its vernier on the index */
      drawEngravedScale(isDark, small, pa);
      /* 2. Layered atmosphere halo to 1.13r */
      var cor = coronaNow();
      if (lit) {
        var ga = ctx.createRadialGradient(cx, cy, 0, cx, cy, R * 1.13);
        ga.addColorStop(0, sea);
        ga.addColorStop(0.884, rgbaArr(cor[0], isDark ? 0.1 : 0.12));
        ga.addColorStop(0.93, rgbaArr(cor[1], 0.05));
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
        if (hd === curDoc) chordP = cp;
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
        var bp = pts[bi];
        var bx1 = bp.x * _cy1 + bp.z * _sy1;
        var bz1 = -bp.x * _sy1 + bp.z * _cy1;
        var by2 = bp.y * _cp1 - bz1 * _sp1;
        var bz2 = bp.y * _sp1 + bz1 * _cp1;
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
          ring(nrm(dd.p), dd.r, C.i, isDark ? 0.22 : 0.18, 4.2);
          ring(nrm(dd.p), dd.r, C.i, isDark ? 0.68 : 0.55, 1.2);
        }
        else ring(nrm(dd.p), dd.r, C.k, lensLit ? (isDark ? 0.08 : 0.07) : (isDark ? 0.16 : 0.13), 0.9);
      }
      if (hd >= 0 && docs[hd] && docs[hd].r > 0) {
        ring(nrm(docs[hd].p), docs[hd].r, C.l, isDark ? 0.30 : 0.24, 5);
        ring(nrm(docs[hd].p), docs[hd].r, C.l, 0.88, 1.25);
      }
      var drawn = 0;
      if (hd >= 0 && docs[hd]) {
        var D = docs[hd];
        for (var lc = 0; lc < D.lk.length; lc++) {
          if (drawChord(D, D.lk[lc].g, D.lk[lc].out, D.lk[lc].into, chordP)) drawn++;
        }
      } else if (lensLit) {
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
        if (lensFirst >= 0 && docs[lensFirst]) waveC = nrm(docs[lensFirst].p);
      }
      if (waveC && waveP < 1) {
        ring(waveC, waveP * Math.PI, C.i, isDark ? 0.58 : 0.52, 1.15);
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
        var rad = (BAND_R[p.b] + 1.5 * t) * S;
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
        if (kin) { q = Math.min(12, q + 4); rad += 0.6 * S; }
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
        if (kin) {
          ctx.beginPath();
          ctx.ellipse(sx, sy, rad + 2.2, (rad + 2.2) * foreshort, rot, 0, Math.PI * 2);
          ctx.strokeStyle = rgba(C.l, 0.28 + 0.35 * t); ctx.lineWidth = 1; ctx.stroke();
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
        var sp = project(nrm(sd.p));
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
      ctx.restore();

      /* 5. Crisp limb stroke at r + hairline at r+2 */
      ctx.strokeStyle = rgba(ice, 0.62);
      ctx.lineWidth = 1;
      ctx.beginPath(); ctx.arc(cx, cy, R, 0, Math.PI * 2); ctx.stroke();
      ctx.strokeStyle = rgba(ice, 0.28);
      ctx.lineWidth = 0.5;
      ctx.beginPath(); ctx.arc(cx, cy, R + 2, 0, Math.PI * 2); ctx.stroke();

      /* 6. The position-angle leader, from the mark to the divided circle */
      paNow = pa;
      if (pa) drawPositionAngleLeader(pa, isDark);
      else if (host.hasAttribute("data-pa-doc")) {
        host.removeAttribute("data-pa"); host.removeAttribute("data-pa-label"); host.removeAttribute("data-pa-doc");
      }

      host.setAttribute("data-inview", String(inView));
      var hCount = document.getElementById("horizon-count");
      if (hCount) {
        var hTxt = inView.toLocaleString("en-CA") + " marks in view" + (pa ? " \u00b7 PA " + pa.label : "");
        if (hCount.textContent !== hTxt) hCount.textContent = hTxt;
      }
      var hLink = document.getElementById("horizon-atlas-link");
      if (hLink) {
        var hq = window.__atlasUrl.apply(new URLSearchParams(), { lens: curLens, yaw: yaw.toFixed(3), pitch: pitch.toFixed(3) });
        var hHref = "atlas.html?" + hq.toString();
        if (hLink.getAttribute("href") !== hHref) hLink.setAttribute("href", hHref);
      }
      placeBeacons();
    }
    /* The beacons, placed after the paint that just happened. Each label
       sits in the plate's open margin, clear of the divided circle, its
       numerals and the position-angle index, and is joined to its
       document by an elbow leader: a radial limb from the mark out past
       the numerals' band, never through a numeral, then a run to a short
       shelf at the label's edge. Every order of the labels is tried, each
       placed at the nearest free slot whose leader crosses no other leader
       or label, and the shortest total wins; a label keeps its slot while
       it is still nearly the best, so a turning sphere does not shuffle
       them. A document on the far side is named at the limb, with a tick
       across the rim and a dashed leader. Nothing here schedules a frame. */
    var paNow = null;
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
      var Ro = R * RO_K, Rb = Ro + RN_OFF + 7, Rclear = Ro + 3, M = 4, STEP = 8, SHELF = 10;
      var deg = Math.PI / 180;
      var brassL = indexInk();
      /* the bearings a leader may not cross the bezel on: each numeral,
         and the index with its vernier */
      function bearingBlocked(t) {
        var d = ((t % 30) + 30) % 30;
        if (d < 6 || d > 24) return true;
        if (paNow && paNow.deg != null) {
          var r = ((t - paNow.deg) % 360 + 360) % 360;
          if (r < 12 || r > 355) return true;
        }
        return false;
      }
      /* the engraved obstacles outside the ring: each numeral's box and the index letter */
      var obst = [], oa;
      for (oa = 0; oa < 360; oa += 30) {
        var orr = Ro + RN_OFF;
        obst.push({ x: cx + Math.sin(oa * deg) * orr - 11, y: cy - Math.cos(oa * deg) * orr - 7, w: 22, h: 14 });
      }
      if (paNow && paNow.deg != null) {
        var lr = Ro + RN_OFF + 11;
        obst.push({ x: cx + Math.sin(paNow.rad) * lr - 10, y: cy - Math.cos(paNow.rad) * lr - 7, w: 20, h: 14 });
      }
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
        var s = project(nrm(docs[b.doc].p));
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
    function setHover(i, lock) {
      locked = !!lock && i >= 0;
      if (i === hover) { if (card && i >= 0) card.hidden = false; return; }
      hover = i;
      var hd = i >= 0 && own.length ? own[i] : -1;
      markRow(hd < 0 || !docs[hd] ? -1 : hd);
      if (hd < 0 || !docs[hd]) {
        hover = -1;
        if (card) card.hidden = true;
        host.removeAttribute("data-doc");
        host.removeAttribute("data-locked");
        host.style.cursor = fine ? "grab" : "";
        paint();
        return;
      }
      var D = docs[hd], out = 0, into = 0;
      for (var li = 0; li < D.lk.length; li++) { if (D.lk[li].out) out++; if (D.lk[li].into) into++; }
      if (cardT) { cardT.textContent = D.t; if (D.u) cardT.setAttribute("href", D.u); }
      if (cardD && D.card) {
        /* the author's anchor: the recorded standing, the co-op window the
           build computed from the recorded term, and the featured pieces'
           subtotal; all of it from the build, none of it typed here */
        cardD.textContent = D.card;
      } else if (cardD) {
        cardD.textContent = "PA " + paOf(hd).label + "  \u00b7  " + D.k + "  \u00b7  " + D.marks + (D.marks === 1 ? " section" : " sections") + "  \u00b7  ";
        var lk = document.createElement("span");
        lk.className = "gc-l";
        lk.textContent = (out ? "links " + out : "") + (out && into ? "  \u00b7  " : "") +
          (into ? "linked by " + into : "") + (!out && !into ? "no links recorded" : "");
        cardD.appendChild(lk);
      }
      if (card) card.hidden = false;
      host.setAttribute("data-doc", D.t);
      if (locked) host.setAttribute("data-locked", "1"); else host.removeAttribute("data-locked");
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
      var on = function () { if (!locked && !dragT) setHover(firstMark[d]); };
      var off = function () { if (!locked && hover >= 0 && own[hover] === d) setHover(-1); };
      a.addEventListener("mouseenter", on); a.addEventListener("mouseleave", off);
      a.addEventListener("focus", on); a.addEventListener("blur", off);
    }
    if (docs.length) {
      for (var fl = 0; fl < flagLinks.length; fl++) bindPoint(flagLinks[fl]);
      if (bcnLayer) { var bl = bcnLayer.querySelectorAll("a.bcn"); for (var bj = 0; bj < bl.length; bj++) bindPoint(bl[bj]); }
    }

    /* Idle contract, the same one the Atlas keeps: the sphere paints once
       when the main thread is free and then draws nothing until it is
       turned. A drag carries a little inertia that drains to zero within a
       second, so the loop reschedules only while something is moving. The
       old version turned by itself for as long as it was on screen, sixty
       frames a second on a page whose claim is that nothing moves without a
       reason. On a touch screen at the top of the page a drag surface would
       eat the scroll, so there the sphere holds still and a tap opens the
       Atlas. */
    var raf = 0, lastT = 0, vy = 0, vp = 0, dragT = false, lxT = 0, lyT = 0, movedT = 0;
    /* the camera's spring: the target the descent sets, the velocity it
       carries, and whether it is still settling. The step is the exact
       solution of a critically damped spring over dt, so it is stable at
       any frame rate and never overshoots. */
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
    function kick() { if (!raf) raf = requestAnimationFrame(frame); }
    function frame(now) {
      raf = 0;
      /* Cap both across dropped frames. A late frame may not carry the
         sphere through the part of the turn nobody saw: it resumes from
         where it was last drawn, and the turn stays one motion. */
      var elapsed = lastT ? (now - lastT) / 1000 : 0.016;
      var dt = Math.min(0.05, elapsed);
      elapsed = Math.min(0.034, elapsed);
      lastT = now;
      if (!dragT) {
        yaw += vy * dt; offYaw += vy * dt;
        pitch = Math.max(-PITCH_MAX, Math.min(PITCH_MAX, pitch + vp * dt)); offPitch += vp * dt;
        if (reduced) vy = vp = 0;
        var fr = Math.exp(-3.6 * dt);
        vy *= fr; vp *= fr;
        if (Math.abs(vy) < 0.0006) vy = 0;
        if (Math.abs(vp) < 0.0006) vp = 0;
        if (springOn && vy === 0 && vp === 0) springStep(elapsed);
      }
      paint();
      host.setAttribute("data-yaw", yaw.toFixed(3));
      host.setAttribute("data-pitch", pitch.toFixed(3));
      /* one more frame while anything is still settling; none once it has */
      if (dragT || vy !== 0 || vp !== 0 || springOn || chordT0 || corT0 || waveT0) kick();
      else {
        lastT = 0;
        /* a row's face is where the page is, not the sphere's home */
        if (curDoc < 0) try {
          sessionStorage.setItem("sphere.yaw", yaw.toFixed(3));
          sessionStorage.setItem("sphere.pitch", pitch.toFixed(3));
        } catch (e) {}
      }
    }

    /* The box is sized by CSS before this deferred script runs, so the first
       layout can paint the complete instrument without a delayed swap. */
    function bootTeaser() {
      /* Orient initial face so Flagged in Hindsight sits cleanly on the near
         hemisphere (upper-right quadrant, solid position-angle leader). */
      var fhIdx = docAt["flagged-in-hindsight.html"];
      if (fhIdx !== undefined && docs[fhIdx] && docs[fhIdx].p) {
        var fp = nrm(docs[fhIdx].p);
        yaw = Math.atan2(-fp[0], fp[2]) - 0.34;
        pitch = Math.max(-PITCH_MAX, Math.min(PITCH_MAX, Math.atan2(fp[1], Math.sqrt(fp[0] * fp[0] + fp[2] * fp[2])) - 0.24));
      }
      host.setAttribute("data-corona", "none"); size(); paint();
      host.setAttribute("data-yaw", yaw.toFixed(3));
      host.setAttribute("data-pitch", pitch.toFixed(3));
      if (window.requestIdleCallback) requestIdleCallback(marchContours, { timeout: 900 });
      else setTimeout(marchContours, 60);
    }
    bootTeaser();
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
    cv.addEventListener("pointerdown", function (e) {
      if (!fine && !isExpanded()) return;
      dragT = true; movedT = 0; vy = vp = 0; lxT = e.clientX; lyT = e.clientY;
      springOn = false; sVy = sVp = 0;
      try { cv.setPointerCapture(e.pointerId); } catch (x) {}
      host.style.cursor = "grabbing";
      kick();
    });
    cv.addEventListener("pointermove", function (e) {
      if (!dragT) {
        if (!fine || !docs.length) return;
        var rr = cv.getBoundingClientRect();
        setHover(hit(e.clientX - rr.left, e.clientY - rr.top));
        return;
      }
      if (hover >= 0) setHover(-1);
      var dx = e.clientX - lxT, dy = e.clientY - lyT;
      movedT += Math.abs(dx) + Math.abs(dy);
      var rEff = Math.max(80, R);
      var lat = Math.sqrt(Math.cos(pitch) * Math.cos(pitch) + 0.12);
      yaw += dx / rEff * lat; offYaw += dx / rEff * lat;
      pitch = Math.max(-PITCH_MAX, Math.min(PITCH_MAX, pitch + dy / rEff)); offPitch += dy / rEff;
      vy = dx / rEff * lat * 12; vp = dy / rEff * 10;
      lxT = e.clientX; lyT = e.clientY;
      kick();
    });
    var endT = function (e) {
      if (!dragT) return;
      dragT = false; host.style.cursor = "grab";
      try { cv.releasePointerCapture(e.pointerId); } catch (x) {}
      kick();
    };
    cv.addEventListener("pointerup", endT);
    cv.addEventListener("pointercancel", endT);
    if (fine) {
      /* leaving the canvas for the card keeps the card, so its link can be reached */
      cv.addEventListener("pointerleave", function (e) {
        if (dragT || locked) return;
        if (e.relatedTarget && card && card.contains(e.relatedTarget)) return;
        setHover(-1);
      });
      if (card) card.addEventListener("pointerleave", function (e) {
        if (locked) return;
        if (e.relatedTarget === cv) return;
        setHover(-1);
      });
    }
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
    var homeYaw = yaw, homePitch = pitch;
    var facingEl = wrap && wrap.querySelector(".facing");
    var reducedM = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    /* The lens moves the sphere's home: a chosen role's first flagship is
       what the sphere faces at rest. Chosen in the address, it is faced from
       the first paint, with no motion; chosen by the reader, the camera turns
       to it once, on the spring the descent uses, and settles. With reduced
       motion it is faced at once. Everything restores the home the build set. */
    var baseYaw = homeYaw, basePitch = homePitch;
    function lensHome() {
      if (lensLit && docs.length) {
        var sx = 0, sy = 0, sz = 0, nLit = 0;
        for (var ti = 0; ti < docs.length; ti++) {
          if (!lensLit[ti] || !docs[ti].p) continue;
          var tv = nrm(docs[ti].p);
          sx += tv[0]; sy += tv[1]; sz += tv[2]; nLit++;
        }
        var mag = Math.sqrt(sx * sx + sy * sy + sz * sz);
        if (nLit && mag > 0.08) {
          var terr = facingOf([sx, sy, sz]);
          homeYaw = terr.yaw; homePitch = terr.pitch;
          return;
        }
      }
      if (lensFirst >= 0 && docs[lensFirst]) {
        var lf = facingOf(docs[lensFirst].p); homeYaw = lf.yaw; homePitch = lf.pitch;
      } else { homeYaw = baseYaw; homePitch = basePitch; }
    }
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
    lensHome();
    var kept = readOrient();
    if (kept) { yaw = homeYaw = kept.yaw; pitch = homePitch = kept.pitch; }
    else if (lensLit || lensFirst >= 0) { yaw = homeYaw; pitch = homePitch; }
    paint();
    host.setAttribute("data-yaw", yaw.toFixed(3));
    host.setAttribute("data-pitch", pitch.toFixed(3));
    try {
      sessionStorage.setItem("sphere.yaw", yaw.toFixed(3));
      sessionStorage.setItem("sphere.pitch", pitch.toFixed(3));
    } catch (e) {}
    document.addEventListener("lenschange", function (e) {
      setLens(e.detail); lensHome();
      markRow(hover >= 0 && own.length ? own[hover] : -1);
      if (reducedM) { yaw = homeYaw; pitch = homePitch; waveT0 = 0; }
      else { waveT0 = performance.now(); }
      try {
        sessionStorage.setItem("sphere.yaw", homeYaw.toFixed(3));
        sessionStorage.setItem("sphere.pitch", homePitch.toFixed(3));
      } catch (x) {}
      if (rowsD.length) descend();
      else if (!reducedM) {
        sYawT = shortest(yaw, homeYaw); sPitchT = homePitch; springOn = true;
        kick();
      } else {
        yaw = homeYaw; pitch = homePitch;
      }
      paint();
      host.setAttribute("data-yaw", yaw.toFixed(3));
      host.setAttribute("data-pitch", pitch.toFixed(3));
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
    var railNav = homeEl ? homeEl.querySelectorAll("[data-rail]") : [], railState = "";
    if (homeEl && exEl && rowsD.length) homeEl.classList.add("has-rail");
    function rail() {
      if (!homeEl || !homeEl.classList.contains("has-rail")) return;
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
      homeEl.style.setProperty("--gs", k.toFixed(4));
      if (state === railState) return;
      var redraw = state === "railed" || railState === "railed";
      railState = state;
      homeEl.classList.toggle("railed", state === "railed");
      homeEl.classList.toggle("railing", state === "railing");
      if (redraw) { size(); setBeacons(curLens); paint(); }
    }
    var sraf = 0;
    function descend() {
      sraf = 0;
      if (!rowsD.length) return;
      rail();
      /* one column: the sphere has scrolled away above the exhibits */
      var hb = host.getBoundingClientRect(), first = rowsD[0].el.getBoundingClientRect();
      var beside = hb.left >= first.right - 1 || railState !== "";
      /* the exhibit being read is the last whose head has passed six tenths
         of the way down the window; above the first, the sphere is at home */
      var line = innerHeight * 0.6, near = -1;
      if (beside) for (var i = 0; i < rowsD.length; i++) if (rowsD[i].el.getBoundingClientRect().top <= line) near = i;
      var box = document.getElementById("lens");
      var role = near >= 0 ? rowsD[near].role : (box && box.getAttribute("data-current")) || "all";
      var changed = near !== curEx || role !== curLens;
      if (role !== curLens) { setLens(role); lensHome(); }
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
        if (facingEl) {
          facingEl.textContent = "";
          if (curDoc >= 0) {
            facingEl.appendChild(document.createTextNode("Facing "));
            var bb = document.createElement("b"); bb.textContent = docs[curDoc].t; facingEl.appendChild(bb);
          }
        }
        if (curDoc >= 0) host.setAttribute("data-facing", docs[curDoc].t); else host.removeAttribute("data-facing");
      }
      var to = near >= 0 ? placedAt(docs[nd].p, -0.4, 0.2) : { yaw: homeYaw, pitch: homePitch };
      if (reducedM) { if (changed) { yaw = to.yaw + offYaw; pitch = Math.max(-PITCH_MAX, Math.min(PITCH_MAX, to.pitch + offPitch)); } }
      else {
        /* the target is named relative to the last target, so a yaw that has
           wound past a turn is never asked to unwind it */
        if (changed) offYaw = offPitch = 0;
        var ny = shortest(sYawT === null ? yaw : sYawT, to.yaw + offYaw), np = Math.max(-PITCH_MAX, Math.min(PITCH_MAX, to.pitch + offPitch));
        if (sYawT === null || Math.abs(ny - sYawT) > 1e-4 || Math.abs(np - sPitchT) > 1e-4) {
          sYawT = ny; sPitchT = np;
          if (Math.abs(ny - yaw) > 1e-4 || Math.abs(np - pitch) > 1e-4) springOn = true;
        }
      }
      if (springOn || chordT0) { if (!dragT) kick(); }
      else if (changed && !dragT) {
        paint();
        host.setAttribute("data-yaw", yaw.toFixed(3));
        host.setAttribute("data-pitch", pitch.toFixed(3));
      }
    }
    if (rowsD.length) {
      window.addEventListener("scroll", function () { if (!sraf) sraf = requestAnimationFrame(descend); }, { passive: true });
      window.addEventListener("resize", function () { if (!sraf) sraf = requestAnimationFrame(descend); });
      /* the box changes size when it pins on a phone; the canvas follows */
      if ("ResizeObserver" in window) {
        new ResizeObserver(function () { size(); paint(); }).observe(host);
      }
      if ("requestIdleCallback" in window) requestIdleCallback(descend, { timeout: 1500 });
      else setTimeout(descend, 300);
    }
    host.addEventListener("click", function (e) {
      if (movedT > 8) { movedT = 0; return; }
      if (!fine) {
        var rr = cv.getBoundingClientRect();
        var i = docs.length ? hit(e.clientX - rr.left, e.clientY - rr.top) : -1;
        if (i >= 0) { setHover(i, true); return; }
        if (hover >= 0) { setHover(-1); return; }
        if (!isExpanded()) { setExpanded(true); return; }
        return;
      }
      /* a fine pointer: a mark opens its document; the void opens the Atlas */
      var hd = hover >= 0 && own.length ? own[hover] : -1;
      window.location.href = (hd >= 0 && docs[hd] && docs[hd].u) ? docs[hd].u : "atlas.html";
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
   Commit-before-reveal accounting judgments across all five roles and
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

/* ---- the price test on the home page. Each side holds one product's lines
   as steps, a stroke for each unit; the switch decides how much each line
   weighs, and the steps and the average they balance on move together, which
   is the whole argument. The figures printed are the end state at once: only
   the drawing travels, and only after a reader's own action. ---- */
(function () {
  var box = document.getElementById("iv"), src = document.getElementById("iv-data");
  if (!box || !src) return;
  var data = JSON.parse(src.textContent), rows = data.rows, all = function (q) { return [].slice.call(box.querySelectorAll(q)); };
  var tiles = all(".iv-p"), plot = box.querySelector(".ps"), mid = box.querySelector(".ps-mid"), read = box.querySelector(".iv-read");
  var line = box.closest(".exhibit") || box, total = line.querySelector(".ex-fig b"), count = line.querySelector(".ex-fig span");
  var still = matchMedia("(prefers-reduced-motion:reduce)"), sel = 0, raf = 0;
  var side = { c: { on: 1, t: 1 }, s: { on: 1, t: 1 } };
  ["c", "s"].forEach(function (k) {
    var h = box.querySelector(".ps-" + k), d = side[k];
    d.units = h.querySelector(".ps-u"); d.tops = h.querySelector(".ps-t"); d.note = h.querySelector(".ps-n"); d.box = h.querySelector("input");
    d.box.checked = true;
    d.box.addEventListener("change", function () { d.on = d.box.checked ? 1 : 0; tell(); travel(); });
  });
  function money(cents) { return "$" + (cents / 100).toLocaleString("en-CA", { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }
  function part(tag, text) { var e = document.createElement(tag); e.textContent = text; return e; }
  function sum(l, f) { return l.reduce(function (a, x) { return a + f(x); }, 0); }
  /* an average as a numerator and a denominator, so two are compared exactly */
  function ratio(l, on) { return on ? [sum(l, function (x) { return x[0] * x[1]; }), sum(l, function (x) { return x[0]; })] : [sum(l, function (x) { return x[1]; }), l.length]; }
  function over(r) { var a = ratio(r[2], side.c.on), b = ratio(r[3], side.s.on); return a[0] * b[1] > b[0] * a[1]; }
  function lines(k) { return rows[sel][k === "c" ? 2 : 3]; }
  function scale() {
    var ps = rows[sel][2].concat(rows[sel][3]).map(function (x) { return x[1]; }), lo = Math.min.apply(0, ps), hi = Math.max.apply(0, ps);
    return [lo - 0.36 * (hi - lo), hi + 0.06 * (hi - lo)];
  }
  function draw() {
    var sc = scale(), Y = function (p) { return (sc[1] - p) / (sc[1] - sc[0]) * 100; }, f = function (x, n) { return +x.toFixed(n); };
    ["c", "s"].forEach(function (k) {
      var l = lines(k), whole = sum(l, function (x) { return x[0]; }), x = 0, units = "", tops = "", level = 0;
      l.forEach(function (q) {
        var w = 1000 * (side[k].t * q[0] / whole + (1 - side[k].t) / l.length), y = Y(q[1]), h = f(100 - y, 2);
        units += "M" + f(x + w / q[0] / 2, 2) + " 100v-" + h + ("m" + f(w / q[0], 3) + " " + h + "v-" + h).repeat(q[0] - 1);
        tops += "M" + f(x, 2) + " " + f(y, 2) + "h" + f(w, 2);
        level += w / 1000 * q[1]; x += w;
      });
      side[k].units.setAttribute("d", units); side[k].tops.setAttribute("d", tops);
      plot.style.setProperty("--" + k, (Y(level) / 100).toFixed(4));
    });
  }
  function travel() {
    cancelAnimationFrame(raf);
    var from = [side.c.t, side.s.t], t0 = 0;
    if (still.matches) { side.c.t = side.c.on; side.s.t = side.s.on; draw(); return; }
    raf = requestAnimationFrame(function step(now) {
      t0 = t0 || now;
      var u = Math.min(1, (now - t0) / 420), e = 1 - Math.pow(1 - u, 3);
      side.c.t = from[0] + (side.c.on - from[0]) * e; side.s.t = from[1] + (side.s.on - from[1]) * e;
      draw();
      if (u < 1) raf = requestAnimationFrame(step);
    });
  }
  /* everything in words and figures, for the state just chosen */
  function tell() {
    var at = side.c.on + 2 * side.s.on, r = rows[sel], n = 0;
    rows.forEach(function (q, i) {
      var on = over(q);
      if (on) n++;
      tiles[i].classList.toggle("on", on);
      tiles[i].setAttribute("aria-label", q[0] + (on ? ", flagged" : ", no exception"));
    });
    total.textContent = data.sums[at];
    count.textContent = "to investigate, " + n + " of " + rows.length + " products flagged";
    var a = ratio(r[2], side.c.on), b = ratio(r[3], side.s.on), c = a[0] / a[1], s = b[0] / b[1], up = over(r);
    mid.classList.toggle("over", up);
    mid.querySelector(".ps-ca b").textContent = money(c); mid.querySelector(".ps-sa b").textContent = money(s);
    read.textContent = "";
    read.appendChild(part("b", "Product " + r[0]));
    read.appendChild(part("strong", up ? money(r[4][at]) + " to investigate" : "No exception"));
    read.appendChild(part("span", up ? "Cost is above price, across a synthetic stock count of " + r[1] + ", on unrounded averages." : "Price stays above cost."));
    ["c", "s"].forEach(function (k) {
      var l = lines(k), big = l.reduce(function (m, x) { return x[0] > m[0] || (x[0] === m[0] && x[1] > m[1]) ? x : m; });
      side[k].note.textContent = l.length + " lines, " + sum(l, function (x) { return x[0]; }) + " units. The largest is " + big[0] + " units at " + money(big[1]) + ".";
    });
    plot.setAttribute("aria-label", r[0] + ": average cost " + money(c) + " against average price " + money(s) + ".");
  }
  function show(i) {
    tiles[sel].setAttribute("aria-pressed", "false"); tiles[sel].tabIndex = -1;
    sel = i;
    tiles[i].setAttribute("aria-pressed", "true"); tiles[i].tabIndex = 0;
    cancelAnimationFrame(raf); side.c.t = side.c.on; side.s.t = side.s.on;
    tell(); draw();
  }
  tiles.forEach(function (b, i) {
    if (b.getAttribute("aria-pressed") === "true") sel = i;
    b.addEventListener("click", function () { show(i); });
    b.addEventListener("keydown", function (e) {
      var cols = getComputedStyle(b.parentElement).gridTemplateColumns.split(" ").length;
      var to = { ArrowRight: i + 1, ArrowLeft: i - 1, ArrowDown: i + cols, ArrowUp: i - cols, Home: 0, End: tiles.length - 1 }[e.key];
      if (to === undefined) return;
      e.preventDefault();
      if (to >= 0 && to < tiles.length) { show(to); tiles[to].focus(); }
    });
  });
})();

/* ---- the nought in the tax scene comes apart in the reader's hand. The
   slider on its centre line is the control, for a mouse, a finger or the
   arrow keys; pressing the nought itself opens or closes it. ---- */
(function () {
  var fig = document.querySelector(".fig-zero"), pull = fig && fig.querySelector(".z-pull");
  if (!pull) return;
  var still = matchMedia("(prefers-reduced-motion:reduce)"), raf = 0;
  fig.classList.add("z-live");
  function set(v) {
    pull.value = v; v = +pull.value;
    fig.style.setProperty("--o", v / 100);
    pull.setAttribute("aria-valuetext", v < 25 ? pull.dataset.shut : pull.dataset.open);
  }
  function go(to) {
    cancelAnimationFrame(raf);
    var from = +pull.value, t0 = 0;
    if (still.matches) { set(to); return; }
    raf = requestAnimationFrame(function step(now) {
      t0 = t0 || now;
      var u = Math.min(1, (now - t0) / 420);
      set(from + (to - from) * (1 - Math.pow(1 - u, 3)));
      if (u < 1) raf = requestAnimationFrame(step);
    });
  }
  pull.step = "any";
  pull.addEventListener("input", function () { cancelAnimationFrame(raf); set(+pull.value); });
  pull.addEventListener("keydown", function (e) {
    var to = { ArrowRight: 10, ArrowUp: 10, ArrowLeft: -10, ArrowDown: -10 }[e.key];
    if (to === undefined) return;
    e.preventDefault(); cancelAnimationFrame(raf); set(+pull.value + to);
  });
  fig.querySelector("svg").addEventListener("click", function () { go(+pull.value > 50 ? 0 : 100); });
  set(0);
})();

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

/* ---- the forest behind the audit readings. The page already holds four
   readings at four heights and two cut-off lines; this draws a tree under each
   reading, its crown at the score, and behind them the same filing's 255 other
   versions: each of its eight ratios as filed or set to neutral, one tree to a
   version. Where a tree stands and how tall it is come from the version alone;
   the seed only dresses the boughs. The standard cut-off is at eye level, so
   near or far a crown breaks that line exactly when its score is over it. The
   ratios and weights are the page's own (#wd-data). Drawn when something
   changes and at no other time. Without it the readings stand on stems. ---- */
(function () {
  var sec = document.getElementById("audit"), box = sec && sec.querySelector(".wd-box"), src = document.getElementById("wd-data");
  if (!box || !src || !window.CanvasRenderingContext2D) return;
  var D = JSON.parse(src.textContent), CUT = D.cuts[1], LOOSE = D.cuts[0];
  function el(tag, cls, parent) { var e = document.createElement(tag); if (cls) e.className = cls; if (parent) parent.appendChild(e); return e; }
  var plate = el("div", "wood"), cv = el("canvas", "", plate), hi = el("canvas", "", plate);
  plate.setAttribute("aria-hidden", "true"); sec.insertBefore(plate, sec.firstChild);
  var seed;
  function rnd() { seed = (seed * 16807) % 2147483647; return seed / 2147483647; }
  function rgb(h) { h = h.trim().replace("#", ""); if (h.length === 3) h = h.replace(/./g, "$&$&"); return [0, 2, 4].map(function (i) { return parseInt(h.substr(i, 2), 16); }); }
  function mix(a, b, t) { return a.map(function (v, i) { return v + (b[i] - v) * t; }); }
  function css(c, a) { return "rgba(" + c.map(Math.round).join(",") + "," + (a === undefined ? 1 : a) + ")"; }

  /* a conifer: boughs at uneven heights, each a drooping curve feathered with
     needles, over a dark body that hides the trees behind it. The side toward
     the light is the brighter one. opt is for the trees of the wood, whose
     crowns open faster and whose leader stops at the score: tip is its alpha */
  function tree(g, x, top, foot, half, body, ink, a, lw, step, opt) {
    var h = foot - top, y = step * 0.8, B = [], i, s, lean = (rnd() - 0.5) * 0.02;
    while (y < h) {
      var t = y / h, reach = opt ? half * Math.min(1, Math.pow(y / (half * (opt.fat || 4.6)), 0.78)) : half * Math.pow(t, 0.72) * (1 - 0.16 * t);
      for (s = -1; s < 2; s += 2) {
        if (rnd() < 0.07) continue;
        var len = reach * (0.52 + 0.62 * rnd()), drop = len * (0.3 + 0.32 * rnd());
        B.push({ s: s, y: top + y + (rnd() - 0.5) * step, len: Math.max(1.2, len), drop: drop });
      }
      y += step * (0.62 + 0.8 * rnd()) * (opt ? 0.9 + 0.25 * t : 0.75 + 0.7 * t);
    }
    /* the body: every bough as a leaf shape, so the outline is ragged */
    var tw = opt && opt.over ? 0.5 : 0.6;
    g.fillStyle = body; g.beginPath();
    g.moveTo(x - tw, top); g.lineTo(x + tw, top); g.lineTo(x + half * 0.1 + 1, foot); g.lineTo(x - half * 0.1 - 1, foot); g.closePath();
    for (i = 0; i < B.length; i++) {
      var b = B[i], ex = x + b.s * b.len + lean * (b.y - top), ey = b.y + b.drop, th = Math.max(1.4, b.len * 0.34);
      g.moveTo(x, b.y - 1); g.quadraticCurveTo(x + b.s * b.len * 0.5, b.y + b.drop * 0.2, ex, ey);
      g.quadraticCurveTo(x + b.s * b.len * 0.55, b.y + b.drop * 0.75 + th, x, b.y + th * 1.25); g.closePath();
    }
    g.fill();
    if (a <= 0) return;
    for (s = -1; s < 2; s += 2) {
      var al = a * (s > 0 ? 1 : 0.5), fade = g.createLinearGradient(0, top, 0, foot);
      fade.addColorStop(0, css(ink, al)); fade.addColorStop(0.5, css(ink, al * 0.62)); fade.addColorStop(0.92, css(ink, 0));
      g.strokeStyle = fade; g.lineWidth = lw; g.beginPath();
      if (s > 0 && !opt) { g.moveTo(x, top - step * 0.9); g.lineTo(x, top + h * 0.3); }
      for (i = 0; i < B.length; i++) {
        var q = B[i]; if (q.s !== s) continue;
        var x2 = x + s * q.len + lean * (q.y - top), y2 = q.y + q.drop, xm = x + s * q.len * 0.5, ym = q.y + q.drop * 0.2;
        g.moveTo(x, q.y); g.quadraticCurveTo(xm, ym, x2, y2);
        var many = Math.max(2, Math.round(q.len / (2.1 + lw)));
        for (var n = 1; n <= many; n++) {
          var u = n / (many + 0.4), v = 1 - u, px = v * v * x + 2 * v * u * xm + u * u * x2, py = v * v * q.y + 2 * v * u * ym + u * u * y2;
          var nl = (0.1 + 0.16 * rnd()) * q.len * (1.15 - 0.6 * u) + 1.4;
          g.moveTo(px, py); g.lineTo(px + s * nl * (0.25 + 0.5 * rnd()), py + nl * (0.55 + 0.4 * rnd()));
        }
      }
      g.stroke();
    }
    if (opt) {                                    /* the leader: its point is the score */
      var lead = Math.max(5, Math.min(13, h * 0.05));
      g.strokeStyle = css(ink, opt.tip); g.lineWidth = Math.max(0.8, lw); g.beginPath(); g.moveTo(x, top); g.lineTo(x, top + lead);
      for (var j = 1; j <= 3; j++) { var yy = top + j * lead * 0.34, ww = 0.7 + j * 0.7; g.moveTo(x - ww, yy + ww * 0.7); g.lineTo(x, yy); g.lineTo(x + ww, yy + ww * 0.7); }
      g.stroke();
    }
  }

  /* ---- the 256 versions. R: [ratio, weight, as filed, neutral, name]; bit i of
     a version set means ratio i is neutral ---- */
  var R = D.ratios, BIT = {}, NAME = {};
  R.forEach(function (q, i) { BIT[q[0]] = 1 << i; NAME[q[0]] = q[4]; });
  function score(h) { return R.reduce(function (m, q, i) { return m + q[1] * (h >> i & 1 ? q[3] : q[2]); }, D["const"]); }
  function pop(h) { var n = 0; while (h) { n += h & 1; h >>= 1; } return n; }
  /* across, eight parts by the three ratios that decide the cut-off: [accruals,
     sales growth, receivables], 1 = neutral. The last is the one that crosses.
     Inside a part the other five set the place, a neutral one to the left */
  var INNER = ["AQI", "SGAI", "GMI", "DEPI", "LVGI"];
  var PARTS = [[0, 1, 1], [1, 1, 1], [0, 1, 0], [1, 1, 0], [0, 0, 1], [1, 0, 1], [0, 0, 0], [1, 0, 0]];
  var TREES = [];
  PARTS.forEach(function (on, p) {
    var sum = 0, part = [];
    for (var i = 0; i < 32; i++) {
      var h = (on[0] ? BIT.TATA : 0) | (on[1] ? BIT.SGI : 0) | (on[2] ? BIT.DSRI : 0);
      INNER.forEach(function (k, n) { if (!(i >> (4 - n) & 1)) h |= BIT[k]; });
      part.push({ p: p, i: i, h: h, k: pop(h), s: score(h) }); sum += part[i].s;
    }
    part.forEach(function (t) { t.off = t.s - sum / 32; TREES.push(t); });
  });
  /* back: farther the more ratios are neutral. Pixels for one point of score at
     each distance, in a figure 596 high; the four great trees are at 597.5 */
  var PX = [480, 384, 330, 306, 282, 258, 236, 216, 198];
  var HALF = [34, 32, 26, 22, 19, 16.5, 14, 12.5, 11], STEP = [9, 8.6, 7.8, 7, 6.4, 5.8, 5.4, 5, 4.8];
  /* gaps inside a part follow its own halves and quarters, so it is not a fence */
  function seat(i) { return i + 2.5 * (i >> 4) + 1.5 * (i >> 3) + 0.7 * (i >> 2); }
  function lay(G) {
    /* the part that crosses stands between the second and fourth readings. Six
       go to the left of it and one to the right, or five and two where the
       right has the room */
    var six = (G.L - G.x0) / 6, n = G.x1 - G.R > 2.2 * six ? 5 : 6, left = (G.L - G.x0) / n, right = (G.x1 - G.R) / (7 - n);
    TREES.forEach(function (t) {
      var mid = t.p === 7, over = !mid && t.p >= n;
      var from = mid ? G.L : over ? G.R + (t.p - n) * right : G.x0 + t.p * left, w = mid ? G.R - G.L : over ? right : left;
      var px = PX[t.k] * G.u;
      t.x = from + w / 2 + (seat(t.i) / seat(31) - 0.5) * w * 0.94 + t.off * Math.min(w, left) * (G.small ? 0.5 : 0.8);
      t.top = G.yCut + (CUT - t.s) * px;
      t.base = G.yCut + (CUT + 3) * px;                    /* where -3 stands at this distance */
      t.foot = t.base + 14 * G.u;
      t.half = HALF[t.k] * G.u * (G.small ? 0.72 : 1) * (0.55 + 0.95 * (t.h * 0.618034 % 1));
      t.step = STEP[t.k] * Math.max(0.62, G.u);
    });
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

  /* ---- the ratios the reader has set to neutral ---- */
  var held = {};
  function heldMask() { var m = 0; for (var k in held) if (held[k]) m |= BIT[k]; return m; }
  function kept(t, m) { return (t.h & m) === m; }
  function dress(t) { seed = 20270104 + t.h * 7919; }

  /* one version: dark under the cut-off, lit above it; in one pale tone if the
     reader's choice leaves it out. The version as filed is a great tree */
  function oneTree(g, t, G, C, mask) {
    var d = (t.k - 1) / 7, n = 1 - d, on = kept(t, mask);
    if (!on) {
      dress(t); tree(g, t.x, t.top, t.foot, t.half, css(mix(C.far, C.mist, 0.6), C.night ? 0.2 : 0.34), C.ink, C.night ? 0.025 : 0.05, 0.6, t.step, { tip: C.night ? 0.08 : 0.18 });
      return;
    }
    var dark = C.night ? mix(mix(C.far, C.ink, 0.14), C.near, 0.12 + 0.88 * Math.pow(n, 0.75)) : mix(mix(C.paper, C.far, 0.6), C.near, Math.pow(n, 1.2));
    var needle = C.night ? C.ink : mix(C.paper, C.ink, 0.8), na = C.night ? 0.12 + 0.2 * n : 0.08 + 0.14 * n;
    var body = g.createLinearGradient(0, t.top, 0, t.foot);
    body.addColorStop(0, css(dark)); body.addColorStop(0.66, css(dark)); body.addColorStop(1, css(dark, 0));
    if (t.s <= CUT) { dress(t); tree(g, t.x, t.top, t.foot, t.half, body, needle, na, 0.65, t.step, { tip: C.night ? 0.42 - 0.24 * d : 0.7 - 0.34 * d }); return; }
    var crown = C.night ? mix(C.ink, C.far, 0.1 * d) : mix(C.navy, C.paper, 0.02 + 0.14 * d), step = Math.min(t.step, 6 * Math.max(0.62, G.u));
    var frost = g.createLinearGradient(0, t.top, 0, G.yCut);
    frost.addColorStop(0, css(C.night ? mix(crown, C.white, 0.55) : crown)); frost.addColorStop(1, css(C.night ? mix(crown, C.far, 0.3) : mix(crown, C.paper, 0.18)));
    g.save(); g.beginPath(); g.rect(t.x - 80, G.yCut, 160, 2000); g.clip();
    dress(t); tree(g, t.x, t.top, t.foot, t.half, body, needle, na, 0.65, step, { tip: 0, fat: 2.6 });
    g.restore();
    g.save(); g.beginPath(); g.rect(t.x - 80, t.top - 20, 160, G.yCut - t.top + 20); g.clip();
    dress(t); tree(g, t.x, t.top, t.foot, t.half, frost, C.night ? C.white : mix(C.navy, [0, 0, 0], 0.5), C.night ? 0.95 - 0.25 * d : 0.9 - 0.2 * d, 0.9, step, { tip: 1, fat: 2.6, over: true });
    g.restore();
  }

  /* the cut-off carried to the edge of the page, then the ranks from far to
     near with mist between them */
  function wood(g, G, C, mask) {
    lay(G);
    if (G.line) {
      var hz = g.createLinearGradient(G.line[0], 0, G.line[1], 0), hc = C.night ? C.white : C.navy;
      hz.addColorStop(0, css(hc, 0.72)); hz.addColorStop(1, css(hc, 0.32));
      g.fillStyle = hz; g.fillRect(G.line[0], G.yCut - 0.5, G.line[1] - G.line[0], 1);
    }
    for (var rank = 8; rank >= 1; rank--) {
      var d = (rank - 1) / 7;
      TREES.forEach(function (t) { if (t.k === rank) oneTree(g, t, G, C, mask); });
      var base = G.yCut + (CUT + 3) * PX[rank] * G.u, mt = Math.max(G.yCut + 46 * G.u, base - 84 * G.u), mb = Math.min(G.floor + 40, base + 30 * G.u);
      if (mb <= mt + 10) continue;
      var mg = g.createLinearGradient(0, mt, 0, mb);
      mg.addColorStop(0, css(C.mist, 0)); mg.addColorStop(1, css(C.mist, (C.night ? 0.19 : 0.34) * (0.4 + 0.6 * d)));
      g.fillStyle = mg; g.fillRect(0, mt, G.W, mb - mt);
      g.globalAlpha = C.night ? 0.1 + 0.18 * d : 0.3 + 0.2 * d;
      g.drawImage(mistOf(C.mist), -(rank * 173 % 512), Math.max(G.yCut + 40 * G.u, base - 60 * G.u), G.W + 512, 68 * G.u);
      g.globalAlpha = 1;
    }
    var low = g.createLinearGradient(0, G.floor - 92 * G.u, 0, G.floor + 60 * G.u), lc = C.night ? mix(C.far, C.ground, 0.45) : C.paper;
    low.addColorStop(0, css(lc, 0)); low.addColorStop(0.62, css(lc, C.night ? 0.42 : 0.5)); low.addColorStop(1, css(lc, 0));
    g.fillStyle = low; g.fillRect(0, G.floor - 92 * G.u, G.W, 152 * G.u);
  }

  /* where the room for the wood is, settled by the layout alone */
  var geo = null, pal = null;
  function measure(r, W) {
    var b = box.getBoundingClientRect(), by = b.top - r.top, small = W < 700;
    var G = { W: W, small: small, u: b.height / 596, floor: by + b.height, x0: small ? 6 : 42, x1: small ? W - 6 : W - 34,
      yCut: box.querySelector(".wd-cut:not(.loose)").getBoundingClientRect().bottom - r.top - 0.5,
      line: small ? null : [b.left - r.left + b.width, W] };
    var t = box.querySelectorAll(".wd-t"), gap = function (e, side) {
      var q = e.getBoundingClientRect(), half = Math.min(b.width / 7.2, 26 + (G.floor - (q.top - r.top)) * 0.17);
      return q.left - r.left + side * half * 0.75;
    };
    G.L = gap(t[1], 1); G.R = Math.max(G.L + 60, gap(t[t.length - 1], -1));
    return G;
  }

  function paint(g, W, H) {
    var r = plate.getBoundingClientRect(), mask = heldMask(), C = palette(), G = geo = measure(r, W);
    pal = C; g.clearRect(0, 0, W, H);
    var fl = G.floor, small = G.small;
    var s = g.createLinearGradient(0, 0, 0, fl);
    s.addColorStop(0, css(C.paper, 1)); s.addColorStop(0.28, css(C.sky, 1)); s.addColorStop(1, css(C.far, 1));
    g.fillStyle = s; g.fillRect(0, 0, W, H);
    /* light from where the globe stands; on a phone the globe is not beside the
       words, and the same light only fogs the heading */
    var hm = sec.closest(".home").getBoundingClientRect(), mx = small ? W * 0.78 : hm.right - r.left - (hm.width - sec.offsetWidth) * 0.36, moon = g.createRadialGradient(mx, 120, 40, mx, 120, W * 0.6);
    moon.addColorStop(0, css(C.night ? mix(C.far, C.ink, 0.28) : C.paper, C.night ? 0.75 : 0.95)); moon.addColorStop(0.4, css(C.night ? C.far : C.paper, 0.5)); moon.addColorStop(1, css(C.night ? C.far : C.paper, 0));
    g.fillStyle = moon; if (!small) g.fillRect(0, 0, W, H);
    /* the scene opens out of the page above it */
    var up = g.createLinearGradient(0, 0, 0, 170); up.addColorStop(0, css(C.paper, 1)); up.addColorStop(1, css(C.paper, 0));
    g.fillStyle = up; g.fillRect(0, 0, W, 170);

    wood(g, G, C, mask);

    /* a little clear air behind the two scores that stand below the line */
    [].forEach.call(box.querySelectorAll(".wd-t b"), function (e) {
      var q = e.getBoundingClientRect(), cx = q.left - r.left + q.width / 2, cy = q.top - r.top + q.height / 2, rx = q.width * 0.95;
      if (cy < G.yCut) return;
      g.save(); g.translate(cx, cy); g.scale(1, q.height * 0.95 / rx);
      var cl = g.createRadialGradient(0, 0, 0, 0, 0, rx);
      cl.addColorStop(0, css(C.far, 0.92)); cl.addColorStop(0.55, css(C.far, 0.7)); cl.addColorStop(1, css(C.far, 0));
      g.fillStyle = cl; g.fillRect(-rx, -rx, rx * 2, rx * 2); g.restore();
    });
    /* the four readings. The first is the filing as filed, and steps back with
       the others when the reader's choice leaves it out */
    [].forEach.call(box.querySelectorAll(".wd-t"), function (e, i) {
      var q = e.getBoundingClientRect(), on = e.classList.contains("on"), out = i === 0 && mask;
      var top = q.top - r.top, h2 = fl - top;
      seed = 4021 + i * 977;
      tree(g, q.left - r.left, top, fl + 70, Math.min(box.clientWidth / 7.2, 26 + h2 * 0.17), css(out ? mix(C.near, C.far, 0.55) : C.near, out ? 0.5 : 1), on ? C.accent : C.ink, out ? 0.35 : 1, small ? 0.7 : 0.8, small ? 5 : 7);
    });
    /* the ground closes the scene and carries the words under it */
    var gr = g.createLinearGradient(0, fl - 24, 0, fl + 76);
    gr.addColorStop(0, css(C.ground, 0)); gr.addColorStop(0.45, css(C.ground, 0.5)); gr.addColorStop(1, css(C.ground, 1));
    g.fillStyle = gr; g.fillRect(0, fl - 24, W, H - fl + 24);
    sec.classList.add("wooded");
    count_over(mask);
  }

  /* a small leader over what has crossed, in the hand of the globe's labels */
  var tag = el("p", "wd-stand", plate);
  function count_over(mask) {
    var lit = TREES.filter(function (t) { return t.k && kept(t, mask) && t.s > CUT; });
    tag.hidden = !lit.length || geo.small;
    if (tag.hidden) return;
    var x = lit.map(function (t) { return t.x; });
    tag.style.left = (Math.min.apply(null, x) + Math.max.apply(null, x)) / 2 + "px";
    tag.style.top = Math.min.apply(null, lit.map(function (t) { return t.top; })) - 40 + "px";
    tag.textContent = lit.length + " cross";
  }

  /* draw when something changed; a change the reader makes fades over 200 ms */
  var dpr = 1, anim = 0;
  function draw(fade) {
    var r = plate.getBoundingClientRect(), W = r.width, H = r.height; if (!W || !H) return;
    if (isNaN(palette().paper[0])) return;          /* no style sheet, no colours: the readings keep their stems */
    dpr = Math.min(2, window.devicePixelRatio || 1);
    var next = el("canvas"); next.width = Math.round(W * dpr); next.height = Math.round(H * dpr);
    var ng = next.getContext("2d"); ng.setTransform(dpr, 0, 0, dpr, 0, 0);
    paint(ng, W, H);
    cancelAnimationFrame(anim);
    var g = cv.getContext("2d");
    if (fade !== true || cv.width !== next.width || cv.height !== next.height || matchMedia("(prefers-reduced-motion: reduce)").matches) {
      cv.width = next.width; cv.height = next.height; g.drawImage(next, 0, 0);
    } else {
      var old = el("canvas"); old.width = cv.width; old.height = cv.height; old.getContext("2d").drawImage(cv, 0, 0);
      var start = 0, frame = function (now) {
        start = start || now; var k = Math.min(1, (now - start) / 200);
        g.clearRect(0, 0, cv.width, cv.height); g.drawImage(old, 0, 0); g.globalAlpha = k; g.drawImage(next, 0, 0); g.globalAlpha = 1;
        if (k < 1) anim = requestAnimationFrame(frame);
      };
      anim = requestAnimationFrame(frame);
    }
    show(picked);
  }

  /* ---- one tree can be asked what it is: pointer, tap or arrow keys ---- */
  var SAYS = ["TATA", "SGI", "DSRI", "LVGI", "DEPI", "AQI", "SGAI", "GMI"];
  function words(list) { return list.length < 2 ? list.join("") : list.slice(0, -1).join(", ") + " and " + list[list.length - 1]; }
  function cap1(s) { return s.charAt(0).toUpperCase() + s.slice(1); }
  function neutral(k) { return k === "TATA" ? "no accruals" : NAME[k] + " at 1"; }
  function holds(h) {
    var on = SAYS.filter(function (k) { return h & BIT[k]; });
    return !on.length ? "The filing as filed" : on.length === 8 ? "Every index at 1 and no accruals" : cap1(words(on.map(neutral)));
  }
  function num(s) { return s.toFixed(2).replace("-", "\u2212"); }
  function where(s) { return s > CUT ? "over both cut-offs" : s > LOOSE ? "over " + num(LOOSE) + ", under " + num(CUT) : "under both cut-offs"; }
  var picked = null, tip = el("p", "wd-tip", sec), said = el("p", "vh", sec);
  tip.hidden = true; tip.setAttribute("aria-hidden", "true"); said.setAttribute("aria-live", "polite");
  function show(t) {
    picked = t;
    var r = plate.getBoundingClientRect(), W = Math.round(r.width * dpr), H = Math.round(r.height * dpr);
    if (hi.width !== W || hi.height !== H) { hi.width = W; hi.height = H; }
    var g = hi.getContext("2d"); g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, W, H); g.setTransform(dpr, 0, 0, dpr, 0, 0);
    if (!t) { tip.hidden = true; return; }
    dress(t);
    tree(g, t.x, t.top, Math.max(t.top + 12, Math.min(t.foot, geo.floor - 6)), t.half * 0.95, css(pal.night ? [6, 12, 26] : [222, 232, 248], 0.94), pal.accent, 1, 1.1, Math.max(t.step, 4.4), { tip: 1, fat: 3 });
    tip.textContent = "";
    el("b", "", tip).textContent = num(t.s);
    tip.appendChild(document.createTextNode(holds(t.h)));
    el("span", "", tip).textContent = kept(t, heldMask()) ? where(t.s) : "set aside: it keeps a ratio you set to neutral";
    tip.hidden = false;
    var sr = sec.getBoundingClientRect(), px = t.x + r.left - sr.left, py = Math.min(t.top, geo.floor - 60) + r.top - sr.top;
    var w = tip.offsetWidth, left = px + 14; if (left + w > r.right - sr.left - 8) left = px - 14 - w;
    tip.style.left = Math.max(r.left - sr.left + 8, left) + "px"; tip.style.top = Math.max(8, py - tip.offsetHeight - 6) + "px";
  }
  function hit(x, y) {
    var best = null, near = 1e9;
    TREES.forEach(function (t) {
      if (!t.k) return;
      var dx = Math.abs(x - t.x);
      if (dx > Math.max(geo.small ? 10 : 7, t.half * 0.5) || y < t.top - 9 || y > geo.floor - 6 || y > t.base + 10) return;
      var s = dx + Math.abs(y - t.top) * 0.06 + t.k * 0.4;
      if (s < near) { near = s; best = t; }
    });
    return best;
  }
  var key = el("button", "wd-key"); key.type = "button"; key.textContent = "Trees: use left and right";
  function point(e) {
    if (e.target.closest("a,button,p,h2,li,figcaption,summary,.wd-ctl")) { if (picked && e.pointerType === "mouse" && document.activeElement !== key) show(null); return; }
    var r = plate.getBoundingClientRect(), t = hit(e.clientX - r.left, e.clientY - r.top);
    if (t !== picked) show(t);
  }
  sec.addEventListener("pointermove", function (e) { if (e.pointerType === "mouse") point(e); });
  sec.addEventListener("pointerdown", function (e) { if (e.pointerType !== "mouse") point(e); });
  sec.addEventListener("pointerleave", function (e) { if (e.pointerType === "mouse" && document.activeElement !== key) show(null); });
  /* the keyboard's way in: one stop, shown when it has focus, then left and right */
  function walk(t) { show(t); said.textContent = "Score " + num(t.s) + ", " + where(t.s) + ". " + holds(t.h) + "."; }
  function inOrder() { return TREES.filter(function (t) { return t.k; }).sort(function (a, b) { return a.x - b.x; }); }
  function open() { if (geo) walk(picked || inOrder().filter(function (t) { return t.s > CUT; })[0]); }
  key.addEventListener("focus", open); key.addEventListener("click", open);
  key.addEventListener("blur", function () { show(null); });
  key.addEventListener("keydown", function (e) {
    if (e.key === "Escape") { show(null); said.textContent = "Cleared."; return; }
    var o = inOrder(), i = picked ? o.indexOf(picked) : -1, to = { ArrowRight: i + 1, ArrowLeft: i < 0 ? o.length - 1 : i - 1, Home: 0, End: o.length - 1 }[e.key];
    if (to === undefined) return;
    e.preventDefault(); walk(o[Math.max(0, Math.min(o.length - 1, to))]);
  });

  /* ---- the reader sets to neutral any of the three ratios that decide ---- */
  var wrap = el("div", "wd-ctl", sec.querySelector(".scene")), group = el("div", "wd-hold", wrap), count = el("p", "wd-count"), B = [];
  group.setAttribute("role", "group"); group.setAttribute("aria-labelledby", "wd-hold-l");
  el("span", "", group).textContent = "Set to neutral"; group.firstChild.id = "wd-hold-l";
  function tell() {
    var m = heldMask(), on = SAYS.filter(function (k) { return held[k]; }), left = TREES.filter(function (t) { return kept(t, m); });
    var over = left.filter(function (t) { return t.s > CUT; }).length;
    count.textContent = !on.length ? D.all : cap1(words(on.map(neutral))) + ": " + over + " of the " + left.length + " versions left cross.";
    B.forEach(function (b) { b.setAttribute("aria-pressed", String(!!held[b.value])); });
  }
  function only(b) { B.forEach(function (q) { q.tabIndex = q === b ? 0 : -1; }); }
  ["TATA", "SGI", "DSRI"].forEach(function (k) {
    var b = el("button", "", group); b.type = "button"; b.value = k; b.textContent = cap1(NAME[k]); B.push(b);
    b.addEventListener("click", function () { held[k] = !held[k]; only(b); tell(); draw(true); });
  });
  only(B[0]);
  group.addEventListener("keydown", function (e) {
    var i = B.indexOf(document.activeElement), to = e.key === "ArrowRight" ? i + 1 : e.key === "ArrowLeft" ? i - 1 : -1;
    if (B[to]) { e.preventDefault(); only(B[to]); B[to].focus(); }
    else if (e.key === "Escape") { held = {}; tell(); draw(true); }
  });
  wrap.appendChild(count); wrap.appendChild(key); count.setAttribute("aria-live", "polite");
  tell();
  box.setAttribute("aria-label", box.getAttribute("aria-label") + " " + D.label);

  var wait, last = "";
  function again() {
    clearTimeout(wait);
    wait = setTimeout(function () {
      var r = plate.getBoundingClientRect(), k = Math.round(r.width) + "x" + Math.round(r.height);
      if (k !== last) { last = k; show(null); draw(); }
    }, 120);
  }
  if ("requestIdleCallback" in window) requestIdleCallback(again, { timeout: 1200 }); else setTimeout(again, 200);
  if ("ResizeObserver" in window) new ResizeObserver(again).observe(plate); else addEventListener("resize", again);
  new MutationObserver(function () { last = ""; misted = {}; again(); }).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
  sec.addEventListener("reading", function () { draw(); });
})();

/* ------------------- on a phone, Home's first row stays -------------------
   The exhibits run for many screens, and a reader convinced halfway down
   wants the resume. Once the header has scrolled away, its first row (the
   name, the controls, Resume) holds at the top; scrolled back, it is the
   whole header again. It is the same header, so nothing is said twice, and
   the page keeps the height the header had, so nothing under it moves. */
(function () {
  "use strict";
  var bar = document.querySelector("header.top"), home = document.querySelector(".home");
  if (!bar || !home || !window.matchMedia) return;
  var phone = matchMedia("(max-width:44rem)"), root = document.documentElement, on = false, h = tall();
  /* to the fraction of a pixel, or the page would shift by the rounding */
  function tall() { return bar.getBoundingClientRect().height; }
  function set() {
    var want = phone.matches && scrollY > h;
    if (want === on) return;
    on = want;
    document.body.style.paddingTop = on ? h + "px" : "";
    root.classList.toggle("toprow", on);
  }
  addEventListener("scroll", set, { passive: true });
  addEventListener("resize", function () { if (on && !phone.matches) set(); if (!on) { h = tall(); set(); } });
  set();
})();
