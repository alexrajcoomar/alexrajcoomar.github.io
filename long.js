/* The reading kit for a long piece (over five thousand words), injected by
   the build inside a marked block, so a piece never carries it by hand.

   Three things, all enhancements: the page reads the same with scripts off.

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
      static so nothing overlaps the sheet; afterwards it is put back. */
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

  function start() { buildIndex(); position(); print(); }
  if (doc.readyState === "loading") doc.addEventListener("DOMContentLoaded", start); else start();
})();
