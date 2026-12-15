/* Rule. Input moves the line. Nothing runs at rest.
   The record paragraph is not rewritten: only the status,
   the fraction and the marks follow the cutoff. */
(function () {
  "use strict";

  var node = document.getElementById("plate-data");
  if (!node) return;
  var data;
  try { data = JSON.parse(node.textContent); }
  catch (e) { return; }

  var range = document.getElementById("cut");
  var hair = document.getElementById("hair");
  var hairLab = document.getElementById("hair-lab");
  var num = document.getElementById("num");
  var fraction = document.getElementById("fraction");
  var status = document.getElementById("status");
  var staff = document.getElementById("staff");
  var pairBtn = document.getElementById("pair");
  var expN = document.getElementById("lev-exp-n");
  var expL = document.getElementById("lev-exp-l");
  var expLever = document.getElementById("lev-exp");
  if (!range || !hair || !num || !status || !staff) return;

  var top = data.scale.top;
  var bot = data.scale.bottom;
  var published = data.cutoffs;
  var hold = "2";

  function yOf(m) {
    return (top - m) / (top - bot);
  }
  function fmt(n) {
    var v = Math.abs(Number(n)).toFixed(2);
    return (Number(n) < 0 ? "\u2212" : "") + v;
  }
  function near(a, b) {
    return Math.abs(a - b) < 0.005;
  }
  function isPublished(c) {
    for (var i = 0; i < published.length; i++) {
      if (near(c, published[i])) return true;
    }
    return false;
  }
  function above(c) {
    var out = [];
    for (var i = 0; i < data.scores.length; i++) {
      if (data.scores[i].m > c) out.push(data.scores[i]);
    }
    return out;
  }

  function render(c) {
    var y = yOf(c);
    hair.style.top = (y * 100) + "%";
    hair.classList.toggle("is-open", !isPublished(c));
    if (hairLab) hairLab.textContent = fmt(c);

    var over = above(c);
    num.textContent = String(over.length);
    fraction.classList.toggle("is-flag", over.length > 0);

    var dots = staff.querySelectorAll(".dot");
    for (var i = 0; i < dots.length; i++) {
      var m = Number(dots[i].getAttribute("data-m"));
      dots[i].classList.toggle("is-over", m > c);
    }
    var rows = staff.querySelectorAll(".srow");
    for (var r = 0; r < rows.length; r++) {
      var rm = Number(rows[r].getAttribute("data-m"));
      rows[r].classList.toggle("is-over", rm > c);
    }
    var items = document.querySelectorAll(".scorelist li[data-m]");
    for (var k = 0; k < items.length; k++) {
      var km = Number(items[k].getAttribute("data-m"));
      var on = km > c;
      items[k].classList.toggle("is-over", on);
      var st = items[k].querySelector(".st");
      if (st) st.textContent = on ? "Above the line" : "Below the line";
    }

    var names = [];
    for (var n = 0; n < over.length; n++) names.push(over[n].name);
    var who = names.length ? names.join(", ") + ". " : "";
    var pub = isPublished(c)
      ? "This is a published cutoff."
      : "This cutoff is not published. The record below does not move.";
    var sentence = over.length + " of " + data.scores.length +
      " above the line at " + fmt(c) + ". " + who + pub;
    status.textContent = sentence;
    range.setAttribute("aria-valuetext", sentence);

    var picks = document.querySelectorAll("[data-cut]");
    for (var p = 0; p < picks.length; p++) {
      var target = Number(picks[p].getAttribute("data-cut"));
      picks[p].setAttribute("aria-pressed", near(c, target) ? "true" : "false");
    }
  }

  function commit() {
    var u = new URL(location.href);
    u.searchParams.set("cut", Number(range.value).toFixed(2));
    u.searchParams.set("hold", hold);
    if (document.documentElement.classList.contains("is-aligned")) u.searchParams.set("align", "1");
    else u.searchParams.delete("align");
    try { history.replaceState(null, "", u.pathname + u.search + u.hash); }
    catch (e) {}
  }

  function setCut(c, write) {
    var clamped = Math.min(Number(range.max), Math.max(Number(range.min), c));
    var stepped = Math.round(clamped * 100) / 100;
    range.value = String(stepped);
    render(stepped);
    if (write) commit();
  }

  range.addEventListener("input", function () { render(Number(range.value)); });
  range.addEventListener("change", function () { commit(); });

  var picks = document.querySelectorAll("[data-cut]");
  for (var i = 0; i < picks.length; i++) {
    picks[i].addEventListener("click", function () {
      setCut(Number(this.getAttribute("data-cut")), true);
    });
  }

  function fromPointer(e) {
    var rect = staff.getBoundingClientRect();
    if (!rect.height) return;
    var frac = (e.clientY - rect.top) / rect.height;
    if (frac < 0) frac = 0;
    if (frac > 1) frac = 1;
    var m = top + frac * (bot - top);
    setCut(m, false);
  }
  var axis = staff.querySelector(".axis");
  if (axis) {
    axis.addEventListener("pointerdown", function (e) {
      if (e.button !== undefined && e.button !== 0) return;
      try { axis.setPointerCapture(e.pointerId); } catch (err) {}
      staff.classList.add("is-drag");
      fromPointer(e);
    });
    axis.addEventListener("pointermove", function (e) {
      if (!staff.classList.contains("is-drag")) return;
      fromPointer(e);
    });
    function endDrag() {
      if (!staff.classList.contains("is-drag")) return;
      staff.classList.remove("is-drag");
      commit();
    }
    axis.addEventListener("pointerup", endDrag);
    axis.addEventListener("pointercancel", endDrag);
  }

  function applyHold(which) {
    hold = which === "3" ? "3" : "2";
    var row = data.levers[hold];
    if (!row || !expN || !expL || !expLever) return;
    expN.textContent = row.figure;
    expL.textContent = row.label;
    expLever.style.setProperty("--share", String(row.share));
    var cells = document.querySelectorAll("[data-hold]");
    for (var i = 0; i < cells.length; i++) {
      var h = cells[i].getAttribute("data-hold");
      var on = h === hold || h === "growth";
      cells[i].classList.toggle("on", on);
    }
    var btns = document.querySelectorAll("[data-hold-btn]");
    for (var b = 0; b < btns.length; b++) {
      btns[b].setAttribute("aria-pressed", btns[b].getAttribute("data-hold-btn") === hold ? "true" : "false");
    }
  }
  var holdBtns = document.querySelectorAll("[data-hold-btn]");
  for (var h = 0; h < holdBtns.length; h++) {
    holdBtns[h].addEventListener("click", function () {
      applyHold(this.getAttribute("data-hold-btn"));
      commit();
    });
  }

  if (pairBtn) {
    pairBtn.addEventListener("click", function () {
      var on = document.documentElement.classList.toggle("is-aligned");
      pairBtn.setAttribute("aria-pressed", on ? "true" : "false");
      pairBtn.textContent = on ? "Show the two registers" : "Pair by source ID";
      commit();
    });
  }

  var themeBtns = document.querySelectorAll("[data-theme-pick]");
  function syncTheme() {
    var light = document.documentElement.getAttribute("data-theme") === "light";
    for (var i = 0; i < themeBtns.length; i++) {
      var pick = themeBtns[i].getAttribute("data-theme-pick");
      themeBtns[i].setAttribute("aria-pressed", (pick === "light") === light ? "true" : "false");
    }
  }
  function setTheme(next) {
    document.documentElement.setAttribute("data-theme", next === "light" ? "light" : "dark");
    try { localStorage.setItem("theme", next === "light" ? "light" : "dark"); } catch (e) {}
    syncTheme();
  }
  for (var t = 0; t < themeBtns.length; t++) {
    themeBtns[t].addEventListener("click", function () {
      setTheme(this.getAttribute("data-theme-pick"));
    });
  }
  syncTheme();

  var params;
  try { params = new URLSearchParams(location.search); }
  catch (e) { params = null; }
  if (params) {
    var holdQ = params.get("hold");
    if (holdQ === "3" || holdQ === "2") applyHold(holdQ);
    if (params.get("align") === "1" && pairBtn) {
      document.documentElement.classList.add("is-aligned");
      pairBtn.setAttribute("aria-pressed", "true");
      pairBtn.textContent = "Show the two registers";
    }
    var cutQ = parseFloat(params.get("cut"));
    if (!isNaN(cutQ)) setCut(cutQ, false);
    else render(Number(range.value));
  } else {
    render(Number(range.value));
  }
})();
