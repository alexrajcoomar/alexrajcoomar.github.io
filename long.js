/* The reading kit for a long piece (over five thousand words), injected by
   the build inside a marked block, so a piece never carries it by hand.

   Four things, all enhancements: the page reads the same with scripts off.

   1. A section index, built from the same heading anchors the Atlas
      harvests (h2 and h3 with ids), on pages that carry no contents rail of
      their own. It sits as a small panel that opens from a button, tracks
      the section in view, and is skipped where the page already has one. On
      a phone the button is a strip under the bar that stays at the top of the
      screen, unless the page pins furniture of its own there. On
      a phone the button is a strip under the bar: it stays at the top of the
      screen, unless the page pins furniture of its own there.
   2. A reading position: where the reader was on this page, kept in
      localStorage under the page's own name and restored on the next visit
      when the page opens without a hash. Nothing leaves the machine.
   3. Print: before printing, every sticky or fixed element is released to
      static so nothing overlaps the sheet; afterwards it is put back.
   4. Ink: the hairline the piece already prints between two parts takes its
      full ink as the part is reached. */
(function () {
  "use strict";
  var doc = document, slug = (location.pathname.split("/").pop() || "index.html").replace(/\.html$/, "");

  /* ---- 1. the section index ---- */
  function hasOwnIndex() {
    if (doc.querySelector(".docbar, .toc, nav.rail, #navlist")) return true;
    var navs = doc.querySelectorAll("nav");
    for (var i = 0; i < navs.length; i++) {
      if (navs[i].querySelectorAll('a[href^="#"]').length >= 5 && !navs[i].id.match(/^__/)) return true;
    }
    return false;
  }
  function buildIndex() {
    if (hasOwnIndex()) return;
    var main = doc.querySelector('main, [role="main"]') || doc.body;
    var heads = [].slice.call(main.querySelectorAll("h2[id], h3[id]")).filter(function (h) {
      return h.textContent.trim().length > 2 && !h.closest("#__rb, #__long-idx, footer, nav");
    });
    if (heads.length < 4) return;
    var wrap = doc.createElement("div");
    wrap.id = "__long-idx";
    wrap.setAttribute("data-count", heads.length);
    var btn = doc.createElement("button");
    btn.type = "button"; btn.id = "__long-btn"; btn.setAttribute("aria-expanded", "false"); btn.setAttribute("aria-controls", "__long-list");
    btn.textContent = "Sections";
    var panel = doc.createElement("nav");
    panel.id = "__long-list"; panel.setAttribute("aria-label", "Sections of this piece"); panel.hidden = true;
    var ol = doc.createElement("ol");
    heads.forEach(function (h) {
      var li = doc.createElement("li"); li.className = "l" + h.tagName.slice(1);
      var a = doc.createElement("a"); a.href = "#" + h.id; a.textContent = h.textContent.trim().replace(/\s+/g, " ");
      li.appendChild(a); ol.appendChild(li);
    });
    panel.appendChild(ol);
    wrap.appendChild(btn); wrap.appendChild(panel);
    /* after the bar in the page, so a keyboard and a phone both meet it there */
    var bar = doc.getElementById("__rb");
    if (bar) bar.parentNode.insertBefore(wrap, bar.nextSibling); else doc.body.insertBefore(wrap, doc.body.firstChild);
    function pinned() {
      if (innerWidth >= 1408) return;
      wrap.classList.toggle("still", [].slice.call(doc.body.querySelectorAll("*")).some(function (el) {
        if (wrap.contains(el) || el.closest("table")) return false;
        var cs = getComputedStyle(el);
        return (cs.position === "sticky" || cs.position === "fixed") && cs.display !== "none" && cs.visibility !== "hidden"
          && (parseFloat(cs.top) < 9 && el.offsetWidth > innerWidth * 0.6 && el.offsetHeight < innerHeight * 0.6
            /* or a contents rail beside the text, which starts where the strip would lie */
            || cs.position === "sticky" && parseFloat(cs.top) < 45 && el.offsetWidth > 120 && el.offsetHeight > innerHeight * 0.6);
      }));
    }
    pinned(); addEventListener("resize", pinned, { passive: true });
    function open(o) { panel.hidden = !o; btn.setAttribute("aria-expanded", String(o)); wrap.classList.toggle("open", o); }
    btn.addEventListener("click", function () { open(panel.hidden); });
    wrap.addEventListener("focusout", function (e) {
      if (e.relatedTarget && !wrap.contains(e.relatedTarget)) open(false);
    });
    panel.addEventListener("click", function (e) {
      var link = e.target.closest("a");
      if (!link) return;
      var target = heads[links.indexOf(link)];
      if (!target.hasAttribute("tabindex")) target.tabIndex = -1;
      open(false);
      target.focus({ preventScroll: true });
    });
    doc.addEventListener("keydown", function (e) { if (e.key === "Escape" && !panel.hidden) { open(false); btn.focus(); } });
    /* the section in view, on one throttled scroll handler */
    var links = [].slice.call(ol.querySelectorAll("a")), cur = -1, ticking = false;
    function run() {
      ticking = false;
      var best = -1;
      for (var i = 0; i < heads.length; i++) { if (heads[i].getBoundingClientRect().top < 140) best = i; else break; }
      if (best !== cur) {
        if (cur > -1) links[cur].removeAttribute("aria-current");
        cur = best;
        if (cur > -1) links[cur].setAttribute("aria-current", "true");
        btn.textContent = "Sections";
        if (cur > -1) {
          var at = doc.createElement("span");
          at.textContent = " · " + (cur + 1) + " of " + heads.length;
          btn.appendChild(at);
        }
      }
    }
    function queue() { if (!ticking) { ticking = true; requestAnimationFrame(run); } }
    addEventListener("scroll", queue, { passive: true }); run();
  }

  /* ---- 2. the reading position ---- */
  function position() {
    var key = "read." + slug, saved = null;
    try { saved = JSON.parse(localStorage.getItem(key) || "null"); } catch (e) {}
    if (saved && !location.hash && saved.y > 400 && Date.now() - saved.t < 30 * 864e5
        && Math.abs((doc.documentElement.scrollHeight || 0) - saved.h) < saved.h * 0.15) {
      requestAnimationFrame(function () { scrollTo(0, saved.y); });
    }
    var t = null;
    addEventListener("scroll", function () {
      if (t) return;
      t = setTimeout(function () {
        t = null;
        try { localStorage.setItem(key, JSON.stringify({ y: Math.round(scrollY), h: doc.documentElement.scrollHeight, t: Date.now() })); } catch (e) {}
      }, 400);
    }, { passive: true });
  }

  /* ---- 3. print releases sticky and fixed elements ---- */
  function print() {
    var root = doc.documentElement, report = doc.createElement("div");
    report.id = "__report";
    var title = doc.title.split(" · ")[0];
    var site = doc.querySelector('meta[property="og:site_name"]');
    var author = site ? site.content.split(" · ")[0] : "";
    var source = doc.querySelector('link[rel="canonical"]');
    var counts = doc.querySelector("#__rb .dossier-counts");
    function line(tag, value) {
      if (!value) return;
      var el = doc.createElement(tag);
      el.textContent = value;
      report.appendChild(el);
    }
    line("strong", title);
    line("div", [author, counts && counts.textContent].filter(Boolean).join(" · "));
    line("small", source && source.href);

    var released, closed;
    addEventListener("beforeprint", function () {
      if (report.isConnected) return;
      root.style.setProperty("--report-title", JSON.stringify(title));
      root.style.setProperty("--report-author", JSON.stringify(author));
      doc.body.prepend(report);
      closed = Array.from(doc.querySelectorAll("details:not([open])"));
      closed.forEach(function (d) { d.open = true; });
      // Read positions together before changing layout.
      released = Array.from(doc.body.querySelectorAll("*")).filter(function (el) {
        var p = getComputedStyle(el).position;
        return p === "sticky" || p === "fixed";
      }).map(function (el) {
        return [el, el.style.position, el.style.getPropertyPriority("position")];
      });
      released.forEach(function (r) { r[0].style.setProperty("position", "static", "important"); });
    });
    addEventListener("afterprint", function () {
      if (!report.isConnected) return;
      report.remove();
      root.style.removeProperty("--report-title");
      root.style.removeProperty("--report-author");
      released.forEach(function (r) { r[0].style.setProperty("position", r[1], r[2]); });
      closed.forEach(function (d) { d.open = false; });
    });
  }

  /* ---- 4. the printed hairlines take ink ----
     The rule that divides a part of the piece from the one above it is already
     on the page. It is looked for here, so that nothing is drawn where nothing
     was printed, and its ink runs along it as the part comes up the window. The
     ink is the reader's place and nothing else: going back up gives it back,
     and nothing moves unless the page is being scrolled. With less motion asked
     for, the rule is simply inked. */
  function ink() {
    var main = doc.querySelector('main, [role="main"]');
    if (!main) return;
    var seen = main.querySelectorAll("section, h2, hr"), found = [], i;
    for (i = 0; i < seen.length; i++) {
      var el = seen[i];
      if (el.closest("#__rb, #__long-idx, footer, nav, table, figure, aside, details, [class*='card'], [class*='tile']")) continue;
      var cs = getComputedStyle(el), w = parseFloat(cs.borderTopWidth);
      if (!(w >= 1) || cs.borderTopStyle !== "solid") continue;
      /* a box is not a rule, and a rule in a colour or in the ink already says something */
      if (parseFloat(cs.borderLeftWidth) || parseFloat(cs.borderRightWidth) || parseFloat(cs.borderTopLeftRadius)) continue;
      var c = cs.borderTopColor.match(/[\d.]+/g);
      if (!c || Math.max(c[0], c[1], c[2]) - Math.min(c[0], c[1], c[2]) > 40 || cs.borderTopColor === cs.color) continue;
      if (el.offsetWidth < 240 || (cs.position !== "static" && cs.position !== "relative")) continue;
      if (getComputedStyle(el, "::after").content !== "none") continue;
      found.push([el, w]);
    }
    var calm = matchMedia("(prefers-reduced-motion: reduce)");
    if (!found.length || !window.IntersectionObserver || !found[0][0].animate) return;
    var list = found.map(function (f) {
      f[0].classList.add("long-rule");
      if (f[1] !== 1) f[0].style.setProperty("--long-w", f[1] + "px");
      return { el: f[0], run: null, p: 0 };
    });
    var near = [], asked = false;
    /* where a rule stands: none of it, all of it, or so far along */
    function at(r) {
      var h = innerHeight, p = (h * .94 - r.el.getBoundingClientRect().top) / (h * .4);
      /* the last parts of a page can run out of page before they arrive */
      if (scrollY + h >= doc.documentElement.scrollHeight - 2) p = 1;
      p = p < 0 ? 0 : p > 1 ? 1 : p;
      return p * p * (3 - 2 * p);
    }
    /* only a rule that is part inked holds an animation, so there are never
       more than one or two, however long the piece */
    function set(r, p) {
      if (p === r.p) return;
      r.p = p;
      r.el.classList.toggle("long-done", p === 1);
      if (p === 0 || p === 1) { if (r.run) { r.run.cancel(); r.run = null; } return; }
      if (!r.run) {
        r.run = r.el.animate([{ transform: "scaleX(0)" }, { transform: "scaleX(1)" }], { pseudoElement: "::after", duration: 1000, fill: "both" });
        r.run.pause();
      }
      r.run.currentTime = p * 1000;
    }
    function draw(some) {
      if (calm.matches) return;
      var ps = some.map(at);                       /* read them all, then write */
      some.forEach(function (r, i) { set(r, ps[i]); });
    }
    var was = scrollY;
    /* after a jump, a rule that was never seen on the way still has to stand
       where it now belongs, so all of them are read once */
    function frame() { asked = false; var far = Math.abs(scrollY - was) > innerHeight / 2; was = scrollY; draw(far ? list : near); }
    function queue() { if (!asked) { asked = true; requestAnimationFrame(frame); } }
    var watch = new IntersectionObserver(function (es) {
      var turned = [];
      es.forEach(function (e) {
        var r = list.filter(function (x) { return x.el === e.target; })[0], k = near.indexOf(r);
        if (e.isIntersecting) { if (k < 0) near.push(r); }
        else if (k > -1) near.splice(k, 1);
        turned.push(r);
      });
      draw(turned);
    });
    list.forEach(function (r) { watch.observe(r.el); });
    addEventListener("scroll", queue, { passive: true });
    addEventListener("resize", queue, { passive: true });
    if (calm.addEventListener) calm.addEventListener("change", function () {
      list.forEach(function (r) { if (r.run) r.run.cancel(); r.run = null; r.p = 0; r.el.classList.remove("long-done"); });
      draw(list);
    });
  }

  function start() { buildIndex(); position(); print(); ink(); }
  if (doc.readyState === "loading") doc.addEventListener("DOMContentLoaded", start); else start();
})();
