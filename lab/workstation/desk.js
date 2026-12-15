/* Binds the desk. The arithmetic lives in engine.js. */
(function () {
  "use strict";
  var engine = window.DeskEngine;
  var node = document.getElementById("desk-model");
  if (!engine || !node) return;
  var model;
  try { model = JSON.parse(node.textContent); }
  catch (e) { return; }

  var $ = function (id) { return document.getElementById(id); };
  var defaultClaim = {
    pick: "growth",
    shareFrom: 0, shareTo: model.nearest_g, shareGrowth: 2, shareShield: "cca",
    growthAt: model.nearest_g, growthShield: "cca",
    shieldAt: model.nearest_g, shieldGrowth: 3
  };
  var defaultState = {
    a: { g: "exact", growth: 3, shield: "cca" },
    b: { g: 0, growth: 2, shield: "cca" },
    tape: "expansion",
    claim: clone(defaultClaim)
  };
  var state = clone(defaultState);

  function clone(o) { return JSON.parse(JSON.stringify(o)); }
  function shieldName(s) { return engine.shieldName(s); }
  function signed(cents) {
    if (cents > 0) return "+" + engine.money(cents);
    return engine.money(cents);
  }

  function clampG(n) {
    n = parseInt(n, 10);
    if (isNaN(n)) return 0;
    if (n < 0) return 0;
    if (n > 100) return 100;
    return n;
  }
  function shieldOf(v) { return v === "book" ? "book" : "cca"; }
  function growthOf(v) { return Number(v) === 2 ? 2 : 3; }

  function parseSide(raw) {
    if (!raw) return null;
    var p = String(raw).split(".");
    if (p[0] === "exact") return { g: "exact", growth: 3, shield: shieldOf(p[1]) };
    if (p.length < 3) return null;
    return { g: clampG(p[0]), growth: growthOf(p[1]), shield: shieldOf(p[2]) };
  }
  function writeSide(s) {
    if (s.g === "exact") return "exact." + s.shield;
    return s.g + "." + s.growth + "." + s.shield;
  }
  function parseQuery(q) {
    var out = clone(defaultState);
    var params = new URLSearchParams(q.charAt(0) === "?" ? q.slice(1) : q);
    var a = parseSide(params.get("A"));
    var b = parseSide(params.get("B"));
    if (a) out.a = a;
    if (b) out.b = b;
    var tape = params.get("tape");
    if (tape && /^(a|b|gap|expansion|maintenance|price|tax|validation|allocation)$/.test(tape)) out.tape = tape;
    var pick = params.get("pick");
    if (pick === "share" || pick === "growth" || pick === "shield") out.claim.pick = pick;
    var share = params.get("share");
    if (share) {
      var sp = share.split(".");
      if (sp.length === 4) {
        out.claim.shareFrom = clampG(sp[0]);
        out.claim.shareTo = clampG(sp[1]);
        out.claim.shareGrowth = growthOf(sp[2]);
        out.claim.shareShield = shieldOf(sp[3]);
      }
    }
    var gr = params.get("growth");
    if (gr) {
      var gp = gr.split(".");
      if (gp.length === 2) {
        out.claim.growthAt = clampG(gp[0]);
        out.claim.growthShield = shieldOf(gp[1]);
      }
    }
    var sh = params.get("shield");
    if (sh) {
      var hp = sh.split(".");
      if (hp.length === 2) {
        out.claim.shieldAt = clampG(hp[0]);
        out.claim.shieldGrowth = growthOf(hp[1]);
      }
    }
    return out;
  }
  function query() {
    if (JSON.stringify(state) === JSON.stringify(defaultState)) return "";
    var c = state.claim;
    var p = new URLSearchParams();
    p.set("A", writeSide(state.a));
    p.set("B", writeSide(state.b));
    p.set("tape", state.tape);
    p.set("pick", c.pick);
    p.set("share", c.shareFrom + "." + c.shareTo + "." + c.shareGrowth + "." + c.shareShield);
    p.set("growth", c.growthAt + "." + c.growthShield);
    p.set("shield", c.shieldAt + "." + c.shieldGrowth);
    return "?" + p.toString();
  }
  function commit(replace) {
    try {
      var url = location.pathname + query() + location.hash;
      if (replace) history.replaceState(clone(state), "", url);
      else history.pushState(clone(state), "", url);
    } catch (e) { /* file views and locked storage still render */ }
  }

  function radio(name, value) {
    var list = document.getElementsByName(name);
    var i;
    for (i = 0; i < list.length; i++) list[i].checked = String(list[i].value) === String(value);
  }
  function checked(name, fallback) {
    var list = document.getElementsByName(name);
    var i;
    for (i = 0; i < list.length; i++) if (list[i].checked) return list[i].value;
    return fallback;
  }
  function paintControls() {
    $("a-g").value = state.a.g === "exact" ? String(model.nearest_g) : String(state.a.g);
    $("b-g").value = state.b.g === "exact" ? String(model.nearest_g) : String(state.b.g);
    $("a-exact").setAttribute("aria-pressed", state.a.g === "exact" ? "true" : "false");
    $("b-exact").setAttribute("aria-pressed", state.b.g === "exact" ? "true" : "false");
    radio("a-growth", state.a.growth);
    radio("b-growth", state.b.growth);
    radio("a-shield", state.a.shield);
    radio("b-shield", state.b.shield);
    radio("pick", state.claim.pick);
    $("share-from").value = state.claim.shareFrom;
    $("share-to").value = state.claim.shareTo;
    $("share-growth").value = state.claim.shareGrowth;
    $("share-shield").value = state.claim.shareShield;
    $("growth-at").value = state.claim.growthAt;
    $("growth-shield").value = state.claim.growthShield;
    $("shield-at").value = state.claim.shieldAt;
    $("shield-growth").value = state.claim.shieldGrowth;
  }
  function readClaim() {
    state.claim = {
      pick: checked("pick", "growth"),
      shareFrom: clampG($("share-from").value),
      shareTo: clampG($("share-to").value),
      shareGrowth: growthOf($("share-growth").value),
      shareShield: shieldOf($("share-shield").value),
      growthAt: clampG($("growth-at").value),
      growthShield: shieldOf($("growth-shield").value),
      shieldAt: clampG($("shield-at").value),
      shieldGrowth: growthOf($("shield-growth").value)
    };
  }
  function readSide(prefix) {
    var exact = $(prefix + "-exact").getAttribute("aria-pressed") === "true";
    var growth = growthOf(checked(prefix + "-growth", "3"));
    var shield = shieldOf(checked(prefix + "-shield", "cca"));
    if (exact && growth !== 3) exact = false;
    if (exact) return { g: "exact", growth: 3, shield: shield };
    return { g: clampG($(prefix + "-g").value), growth: growth, shield: shield };
  }

  function caption(st, q) {
    if (st.g === "exact") {
      return "Published expansion case, " + model.exact_g + "% growth share, 3% terminal growth, " + shieldName(st.shield) + ".";
    }
    return q.g + "% growth share, " + q.growth + "% terminal growth, " + shieldName(q.shield) + ". Lattice field " + q.field + ".";
  }

  function fillList(ol, steps) {
    while (ol.firstChild) ol.removeChild(ol.firstChild);
    var i, li, span, data;
    for (i = 0; i < steps.length; i++) {
      li = document.createElement("li");
      span = document.createElement("span");
      span.textContent = stepText(steps[i]);
      data = document.createElement("data");
      data.value = String(steps[i].cents);
      data.textContent = signed(steps[i].cents);
      li.appendChild(span);
      li.appendChild(data);
      ol.appendChild(li);
    }
  }
  function stepText(step) {
    if (step.kind === "share") {
      return "Growth share " + step.from.g + "% to " + step.to.g + "%, terminal growth held at " + step.from.growth + "%, " + shieldName(step.from.shield);
    }
    if (step.kind === "growth") {
      return "Terminal growth " + step.from.growth + "% to " + step.to.growth + "%, growth share held at " + step.from.g + "%, " + shieldName(step.from.shield);
    }
    return "Tax shield, " + shieldName(step.from.shield) + " to " + shieldName(step.to.shield) + ", growth share held at " + step.from.g + "% and terminal growth held at " + step.from.growth + "%";
  }
  function addResidual(ol, cents, shield) {
    if (!cents) return;
    var li = document.createElement("li");
    var span = document.createElement("span");
    span.textContent = "Published expansion case rather than the " + model.nearest_g + "% step, " + shieldName(shield);
    var data = document.createElement("data");
    data.value = String(cents);
    data.textContent = signed(cents);
    li.appendChild(span);
    li.appendChild(data);
    ol.appendChild(li);
  }

  function para(text) {
    var p = document.createElement("p");
    p.textContent = text;
    return p;
  }
  function thou(n) {
    var neg = n < 0;
    var s = String(neg ? -n : n).replace(/\B(?=(\d{3})+(?!\d))/g, ",");
    return (neg ? "-" : "") + s;
  }
  function fillTape(qa, qb, br) {
    var box = $("tape");
    while (box.firstChild) box.removeChild(box.firstChild);
    var t = state.tape;
    if (t === "a" || t === "b") {
      var q = t === "a" ? qa : qb;
      box.appendChild(para(engine.money(q.cents) + " a share."));
      if (q.source === "lattice") {
        box.appendChild(para("Recorded lattice row " + q.g + ", field " + q.field + ", in content/valuation-output.json. build/valuation.py stores the per-share result for every integer step and does not store the enterprise bridge for those steps."));
        var step = model.lattice[model.nearest_g];
        var anchorCents = q.shield === "book" ? model.anchors.expansion.book_cents : model.anchors.expansion.cca_cents;
        var latticeCents = q.shield === "book" ? step[1] : step[0];
        if (q.growth === 3) {
          box.appendChild(para("The published expansion case, at " + model.exact_g + "% rather than " + model.nearest_g + "%, is " + engine.money(anchorCents) + " on this shield, " + signed(anchorCents - latticeCents) + " against the " + model.nearest_g + "% step (" + engine.money(latticeCents) + ")."));
        } else {
          box.appendChild(para("The published expansion case is recorded only at 3% terminal growth. It is not defined at 2%, so this step has no published twin."));
        }
      } else {
        box.appendChild(para("This is the published expansion reading at " + model.exact_g + "% growth share, not the " + model.nearest_g + "% lattice step. The equity bridge for it is in the audit below."));
      }
      return;
    }
    if (t === "gap") {
      box.appendChild(para("Reading A minus reading B is " + signed(br.difference) + "."));
      box.appendChild(para(br.ties
        ? "The steps above sum to the same figure. Nothing in the difference is unaccounted for."
        : "The steps above do not sum to that figure. The desk is showing a broken tie, which is a fault in the desk."));
      return;
    }
    if (t === "price") {
      var rel = engine.priceRelation(model.price_cents, qa.cents, qb.cents);
      box.appendChild(para("The fiscal year-end close is " + engine.money(model.price_cents) + ", recorded as share_price. Against the two readings now set, it sits " + rel + "."));
      var pub = engine.priceRelation(model.price_cents, model.anchors.expansion.cca_cents, model.anchors.maintenance.cca_cents);
      box.appendChild(para("Against the two published readings it sits " + pub + ". That comparison does not move when the sliders do."));
      return;
    }
    if (t === "expansion" || t === "maintenance") {
      var au = model.anchors[t];
      box.appendChild(para(au.name + ", " + engine.money(au.cca_cents) + " a share on capital cost allowance and " + engine.money(au.book_cents) + " on book depreciation."));
      box.appendChild(para("Equity " + thou(au.equity) + " equals enterprise value " + thou(au.ev) + " plus non-operating assets " + thou(au.non_operating) + " minus borrowings " + thou(au.borrowings) + ". The sum of those recorded figures is " + thou(au.equity_sum) + "."));
      box.appendChild(para("Enterprise value " + thou(au.ev) + " against the recorded present values " + thou(au.pv_forecast) + " and " + thou(au.pv_terminal) + ", which sum to " + thou(au.ev_parts) + ". Residual " + thou(au.ev_residual) + " (thousand dollars)."));
      box.appendChild(para("Dividing the rounded equity by " + thou(model.shares) + " shares reproduces " + engine.money(au.per_share_from_equity) + ". The recorded per-share figure is " + engine.money(au.cca_cents) + "."));
      box.appendChild(para("Terminal value is " + au.tv_share + "% of enterprise value, as recorded. The year lines and the rounding residuals are in the tables below."));
      return;
    }
    if (t === "tax") {
      var tax = model.tax;
      box.appendChild(para("Deferred tax liability on property " + thou(tax.dtl) + " divided by the statutory rate " + tax.rate + "% is " + tax.unrounded + ". The module rounds that to a temporary difference of " + thou(tax.td) + "."));
      box.appendChild(para("Owned net book value " + thou(tax.nbv) + " minus that difference is " + thou(tax.owned_only) + ". The module rejects that reading, because a negative undepreciated capital cost cannot persist under the rule it cites. This desk does not re-read the statute."));
      box.appendChild(para("Owned net book value plus right-of-use assets " + thou(tax.rou) + " minus the difference is " + thou(tax.with_rou) + ". That is the reading the schedule uses. None of these three is a line the filing states as undepreciated capital cost."));
      return;
    }
    if (t === "validation") {
      var v = model.validation;
      box.appendChild(para(v.what));
      box.appendChild(para("Modelled current tax " + thou(v.modelled) + ". Disclosed current tax " + thou(v.disclosed) + " less the Pillar Two top-up " + thou(v.pillar) + " is " + thou(v.base) + "."));
      box.appendChild(para("The recorded difference is " + thou(v.difference) + ", and the recorded percent is " + v.percent + "%. Dividing the recorded difference by the recorded Canadian base gives " + v.percent_from_rounded + "%. The two percents differ because the percent was struck before the dollar figures were rounded."));
      return;
    }
    if (t === "allocation") {
      var al = model.allocation;
      box.appendChild(para(al.what));
      var i;
      for (i = 0; i < al.cases.length; i++) {
        box.appendChild(para(al.cases[i].name + ": " + engine.money(al.cases[i].cents) + " a share."));
      }
      box.appendChild(para("The recorded spread is " + engine.money(al.spread_cents) + ". The module states that every possible allocation lies between the fastest and the slowest. This desk reports the three recorded values and does not re-prove that statement."));
    }
  }

  function render() {
    var qa = engine.quote(model, state.a);
    var qb = engine.quote(model, state.b);
    var br = engine.bridge(model, state.a, state.b);
    $("a-value").textContent = engine.money(qa.cents);
    $("a-value").setAttribute("value", String(qa.cents));
    $("b-value").textContent = engine.money(qb.cents);
    $("b-value").setAttribute("value", String(qb.cents));
    $("gap-value").textContent = signed(br.difference);
    $("gap-value").setAttribute("value", String(br.difference));
    $("a-note").textContent = caption(state.a, qa);
    $("b-note").textContent = caption(state.b, qb);
    var rel = engine.priceRelation(model.price_cents, qa.cents, qb.cents);
    $("relation").textContent = "The close of " + engine.money(model.price_cents) + " sits " + rel + ".";
    $("a-gout").textContent = state.a.g === "exact"
      ? model.exact_g + "%, the published expansion case"
      : state.a.g + "%";
    $("b-gout").textContent = state.b.g === "exact"
      ? model.exact_g + "%, the published expansion case"
      : state.b.g + "%";
    $("a-g").setAttribute("aria-valuetext", $("a-gout").textContent + ", " + engine.money(qa.cents));
    $("b-g").setAttribute("aria-valuetext", $("b-gout").textContent + ", " + engine.money(qb.cents));

    var ol = $("bridge");
    fillList(ol, []);
    if (br.residual_b) addResidual(ol, -br.residual_b, state.b.shield);
    var holder = document.createElement("div");
    fillList(holder, br.share_first);
    while (holder.firstChild) ol.appendChild(holder.firstChild);
    addResidual(ol, br.residual_a, state.a.shield);
    fillList($("bridge-other"), br.growth_first);
    $("bridge-tie").textContent = br.ties
      ? "The first order, including any published-case adjustment, sums to " + signed(br.difference) + ", which is reading A minus reading B."
      : "The steps do not tie to reading A minus reading B. That is a fault in the desk.";
    var shareStep = br.share_first[0].cents;
    var shareOther = br.growth_first[1].cents;
    if (br.share_first[0].from.growth === br.growth_first[1].from.growth) {
      $("bridge-note").textContent = "Both readings use " + br.share_first[0].from.growth + "% terminal growth, so the growth-share step does not depend on order. It is " + signed(shareStep) + ".";
    } else {
      $("bridge-note").textContent = "The growth-share step is " + signed(shareStep) + " when terminal growth is held at " + br.share_first[0].from.growth + "%, and " + signed(shareOther) + " when it is held at " + br.growth_first[1].from.growth + "%. The same move in the capital programme is a different amount once the growth rate changes.";
    }

    var buttons = document.querySelectorAll("[data-tape]");
    var i;
    for (i = 0; i < buttons.length; i++) {
      var on = buttons[i].getAttribute("data-tape") === state.tape;
      buttons[i].setAttribute("aria-pressed", on ? "true" : "false");
    }
    fillTape(qa, qb, br);

    var claim = engine.testClaim(model, state.claim);
    var names = { share: "the growth share", growth: "terminal growth", shield: "the tax shield" };
    var bits = "Growth share from " + state.claim.shareFrom + "% to " + state.claim.shareTo + "%, at " + state.claim.shareGrowth + "% terminal growth and " + shieldName(state.claim.shareShield) + ": " + signed(claim.moves.share) + ". Terminal growth at a " + state.claim.growthAt + "% growth share, " + shieldName(state.claim.growthShield) + ": " + signed(claim.moves.growth) + ". Tax shield at a " + state.claim.shieldAt + "% growth share and " + state.claim.shieldGrowth + "% terminal growth: " + signed(claim.moves.shield) + ". ";
    var th = engine.theorem(model);
    var bound = "";
    if (th.growth_beats_share && th.min_growth_cents > th.max_shield_cents) {
      bound = " No setting of these three moves changes the ranking: the smallest terminal-growth switch is " + engine.money(th.min_growth_cents) + ", the largest growth-share move is " + engine.money(th.max_share_cents) + ", and the largest tax-shield switch is " + engine.money(th.max_shield_cents) + ".";
    }
    if (claim.winners.length !== 1) {
      bits += "Two of the moves are equal in absolute value, so a claim that one is strictly the largest does not hold.";
    } else if (claim.holds) {
      bits += "The largest absolute move is " + names[claim.winners[0]] + ". The claim holds." + bound;
    } else {
      bits += "The largest absolute move is " + names[claim.winners[0]] + ". The claim that " + names[state.claim.pick] + " is the largest does not hold." + bound;
    }
    $("tester-result").textContent = bits;
    $("status").textContent = "Reading A " + engine.money(qa.cents) + ", reading B " + engine.money(qb.cents) + ", difference " + signed(br.difference) + ".";

    var chart = $("chart");
    var x0 = Number(chart.getAttribute("data-x0"));
    var x1 = Number(chart.getAttribute("data-x1"));
    var top = Number(chart.getAttribute("data-top"));
    var bot = Number(chart.getAttribute("data-bot"));
    function xOf(g) { return x0 + (Number(g) / 100) * (x1 - x0); }
    function move(id, g, letter) {
      var x = xOf(g);
      var line = $(id);
      line.setAttribute("x1", x.toFixed(2));
      line.setAttribute("x2", x.toFixed(2));
      line.setAttribute("y1", String(top));
      line.setAttribute("y2", String(bot));
      var lab = $(id + "-lab");
      var anchor = "middle";
      var lx = x;
      if (g < 8) { anchor = "start"; lx = x + 8; }
      else if (g > 92) { anchor = "end"; lx = x - 8; }
      lab.setAttribute("text-anchor", anchor);
      lab.setAttribute("x", lx.toFixed(2));
      lab.setAttribute("y", String(top + 18));
      lab.textContent = letter;
    }
    var ga = state.a.g === "exact" ? Number(model.exact_g) : state.a.g;
    var gb = state.b.g === "exact" ? Number(model.exact_g) : state.b.g;
    move("mark-a", ga, "A");
    move("mark-b", gb, "B");
    if (Math.abs(ga - gb) < 6) $("mark-b-lab").setAttribute("y", String(top + 34));
  }

  function checkLattice() {
    var t = engine.theorem(model);
    var ids = [["bound-min-growth", t.min_growth_cents], ["bound-max-share", t.max_share_cents], ["bound-max-shield", t.max_shield_cents]];
    var i, el, bad = false;
    for (i = 0; i < ids.length; i++) {
      el = $(ids[i][0]);
      if (!el || Number(el.getAttribute("value")) !== ids[i][1]) bad = true;
    }
    var pre = engine.presets(model);
    var flags = document.querySelectorAll("[data-holds]");
    for (i = 0; i < flags.length; i++) {
      var id = flags[i].getAttribute("data-holds");
      var want = pre[id] && pre[id].holds ? "yes" : "no";
      if (flags[i].getAttribute("data-answer") !== want) bad = true;
    }
    if (bad) {
      var banner = $("lattice-check");
      banner.hidden = false;
      banner.textContent = "The page and the engine disagree on a recorded figure. Do not trust the live numbers until that is repaired.";
    }
  }

  function isDark() {
    var t = document.documentElement.getAttribute("data-theme");
    if (t) return t === "dark";
    return !!(window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches);
  }
  function paintTheme() {
    var dark = isDark();
    var picks = document.querySelectorAll("#themesel button");
    var i;
    for (i = 0; i < picks.length; i++) {
      var on = (picks[i].getAttribute("data-pick") === "dark") === dark;
      picks[i].setAttribute("aria-pressed", on ? "true" : "false");
    }
  }
  function setTheme(next) {
    document.documentElement.setAttribute("data-theme", next);
    try { localStorage.setItem("theme", next); } catch (e) {}
    paintTheme();
  }

  function bind() {
    function live(prefix) {
      $(prefix + "-g").addEventListener("input", function () {
        $(prefix + "-exact").setAttribute("aria-pressed", "false");
        state[prefix] = readSide(prefix);
        render();
      });
      $(prefix + "-g").addEventListener("change", function () { commit(false); });
      $(prefix + "-exact").addEventListener("click", function () {
        var on = this.getAttribute("aria-pressed") === "true";
        this.setAttribute("aria-pressed", on ? "false" : "true");
        if (!on) radio(prefix + "-growth", "3");
        state[prefix] = readSide(prefix);
        render();
        commit(false);
      });
      var names = [prefix + "-growth", prefix + "-shield"];
      var n, list, j;
      for (n = 0; n < names.length; n++) {
        list = document.getElementsByName(names[n]);
        for (j = 0; j < list.length; j++) {
          list[j].addEventListener("change", function () {
            state[prefix] = readSide(prefix);
            if (state[prefix].g !== "exact") $(prefix + "-exact").setAttribute("aria-pressed", "false");
            render();
            commit(false);
          });
        }
      }
    }
    live("a");
    live("b");
    $("reset").addEventListener("click", function () {
      state = clone(defaultState);
      paintControls();
      render();
      commit(false);
    });
    var tapes = document.querySelectorAll("[data-tape]");
    var i;
    for (i = 0; i < tapes.length; i++) {
      tapes[i].addEventListener("click", function () {
        state.tape = this.getAttribute("data-tape");
        render();
        var box = $("tape");
        if (box && box.focus) box.focus();
        commit(false);
      });
    }
    var claimIds = ["share-from", "share-to", "share-growth", "share-shield", "growth-at", "growth-shield", "shield-at", "shield-growth"];
    for (i = 0; i < claimIds.length; i++) {
      $(claimIds[i]).addEventListener("input", function () { readClaim(); render(); });
      $(claimIds[i]).addEventListener("change", function () { readClaim(); render(); commit(false); });
    }
    var picks = document.getElementsByName("pick");
    for (i = 0; i < picks.length; i++) {
      picks[i].addEventListener("change", function () { readClaim(); render(); commit(false); });
    }
    var themes = document.querySelectorAll("#themesel button");
    for (i = 0; i < themes.length; i++) {
      themes[i].addEventListener("click", function () { setTheme(this.getAttribute("data-pick")); });
    }
    window.addEventListener("popstate", function (e) {
      state = e.state ? e.state : parseQuery(location.search);
      paintControls();
      render();
    });
  }

  if (location.search) state = parseQuery(location.search);
  paintControls();
  paintTheme();
  bind();
  render();
  checkLattice();
  commit(true);
})();
