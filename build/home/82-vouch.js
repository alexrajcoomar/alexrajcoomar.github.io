/* ---- the skills and what shows them. The page as written holds every
   finding. With a script one stands beside the ledger at a time, large, and
   the skill in hand has a line to it: pointing at a skill, reaching it with
   the keyboard or pressing it brings its finding, and the count is ruled
   across from the left. Until then the scroll rules the first one. On a
   narrow screen the finding stands under the skill that was pressed. ---- */
(function () {
  "use strict";
  var sec = document.getElementById("statement"), vc = sec && sec.querySelector(".vc");
  if (!vc || !window.hand) return;
  /* the address of a finding is for a page without a script. Here a press brings
     the finding to the reader, who stays where they are, so each is a button */
  var links = [].map.call(vc.querySelectorAll(".sk-a"), function (a) {
    var b = document.createElement("button");
    b.type = "button"; b.className = a.className; b.setAttribute("data-to", a.getAttribute("data-to"));
    while (a.firstChild) b.appendChild(a.firstChild);
    a.parentNode.replaceChild(b, a);
    return b;
  }), found = vc.querySelector(".vc-found"), team = vc.querySelector(".vc-team");
  var go = sec.querySelector(".sk-go"), live = sec.querySelector(".vc-live"), wide = matchMedia("(min-width:64rem)");
  var rows = {}, now = null, line = null, h = null, raf = 0, wait = 0, held = false, paper = false;
  [].forEach.call(found.querySelectorAll("tr[data-piece]"), function (r) { rows[r.getAttribute("data-piece")] = r; });
  var NS = "http://www.w3.org/2000/svg", svg = document.createElementNS(NS, "svg"), path = document.createElementNS(NS, "path"), dot = document.createElementNS(NS, "circle");
  svg.setAttribute("class", "sk-thread"); svg.setAttribute("aria-hidden", "true"); svg.setAttribute("focusable", "false");
  path.setAttribute("pathLength", "1"); dot.setAttribute("r", "2.6");
  svg.appendChild(path); svg.appendChild(dot);
  vc.classList.add("live"); vc.appendChild(svg);

  function goal(a) { var k = a.getAttribute("data-to"); return rows[k] || document.getElementById(k); }
  /* from the figure in the ledger, across the gap, to the figure it stands for */
  function lay() {
    line = null;
    if (!wide.matches || !now) return;
    var o = vc.getBoundingClientRect(), a = now.querySelector("b").getBoundingClientRect(), to = goal(now), b = to.querySelector("td b,h4").getBoundingClientRect();
    var last = now.parentNode.lastElementChild.getBoundingClientRect();
    var x0 = Math.max(a.right, last.right) - o.left + 10, y0 = a.top + a.height / 2 - o.top, x1 = b.left - o.left - 14, y1 = b.top + b.height * 0.56 - o.top, mid = x0 + (x1 - x0) * 0.5, r = Math.min(10, Math.abs(y1 - y0) / 2), s = y1 < y0 ? -1 : 1;
    path.setAttribute("d", "M" + x0.toFixed(1) + " " + y0.toFixed(1) + (r < 1 ? "" : "H" + (mid - r).toFixed(1) + "q" + r + " 0 " + r + " " + r * s + "V" + (y1 - r * s).toFixed(1) + "q0 " + r * s + " " + r + " " + r * s) + "H" + x1.toFixed(1));
    dot.setAttribute("cx", x1.toFixed(1)); dot.setAttribute("cy", y1.toFixed(1));
    line = true;
  }
  function ink(p) {
    var t = now && goal(now).querySelector(".tly");
    if (t) t.style.setProperty("--p", hand.part(p, 0.2, 1).toFixed(3));
    path.style.strokeDashoffset = (1 - hand.part(p, 0, 0.6)).toFixed(3);
    path.style.visibility = dot.style.visibility = line && p > 0.01 ? "" : "hidden";
    dot.style.opacity = p > 0.55 ? 1 : 0;
  }
  /* on a narrow screen the finding moves under the skill, and the skill stays
     under the finger */
  function put() {
    var p = now.parentNode;
    if (wide.matches || paper) { if (found.parentNode !== vc) vc.insertBefore(found, team); return; }
    if (found.previousElementSibling === p) return;
    var was = now.getBoundingClientRect().top;
    p.parentNode.insertBefore(found, p.nextSibling);
    if (held) scrollBy({ top: now.getBoundingClientRect().top - was, behavior: "instant" });
  }
  function show(a, how) {
    cancelAnimationFrame(raf); clearTimeout(wait);
    var key = a.getAttribute("data-to"), row = rows[key], again = a === now;
    now = a;
    links.forEach(function (l) {
      l.classList.toggle("on", l === a); l.classList.toggle("kin", l !== a && l.getAttribute("data-to") === key);
      l.setAttribute("aria-pressed", String(l === a));
    });
    if (row) Object.keys(rows).forEach(function (k) { rows[k].classList.toggle("on", k === key); });
    found.classList.toggle("away", !row);
    [].forEach.call(team.querySelectorAll("li"), function (li) { li.classList.toggle("lit", li.id === key); });
    if (row) put();
    lay();
    if (!how) return;
    if (h) h.hold();
    if (how === "press" && live) live.textContent = (row ? row.querySelector("td b").textContent + " " + row.querySelector("th span").textContent + ". " + row.querySelector("small").textContent : goal(a).querySelector("h4").textContent);
    if (hand.still.matches || (again && how !== "press")) { ink(1); return; }
    var t0 = 0;
    ink(0);
    raf = requestAnimationFrame(function step(t) {
      t0 = t0 || t;
      var u = Math.min(1, (t - t0) / 340);
      ink(u);
      if (u < 1) raf = requestAnimationFrame(step);
    });
  }
  links.forEach(function (a) {
    a.addEventListener("click", function () {
      /* on a narrow screen a project is farther down: the page goes to it */
      if (!wide.matches && !rows[a.getAttribute("data-to")]) { goal(a).scrollIntoView(); return; }
      held = true; show(a, "press");
    });
    a.addEventListener("focus", function () { if (wide.matches && a.matches(":focus-visible") && a !== now) show(a, "point"); });
    /* a pointer that rests on a skill, not one that crosses it on the way to
       the finding. Once the reader has pressed one, pointing changes nothing */
    a.addEventListener("pointerenter", function (e) {
      if (e.pointerType !== "mouse" || held || !wide.matches || a === now) return;
      clearTimeout(wait); wait = setTimeout(function () { show(a, "point"); }, 60);
    });
    a.addEventListener("pointerleave", function () { clearTimeout(wait); });
  });
  if (go) go.addEventListener("click", function () {
    var some = links.filter(function (l) { return rows[l.getAttribute("data-to")]; });
    held = true; show(some[(some.indexOf(now) + 1) % some.length], "press");
  });
  show(links[0]);
  h = hand.follow(found, { at: 0, from: 1, to: 0.62, set: ink });
  function again() { show(now); ink(hand.still.matches || h.held ? 1 : h.p); }
  if (wide.addEventListener) wide.addEventListener("change", again);
  if (window.ResizeObserver) new ResizeObserver(function () { lay(); }).observe(vc);
  /* paper has the ledger whole and every finding after it */
  addEventListener("beforeprint", function () { paper = true; put(); });
  addEventListener("afterprint", function () { paper = false; again(); });
})();
