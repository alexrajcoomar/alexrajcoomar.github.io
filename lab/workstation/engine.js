/* The desk's arithmetic. Integer cents, read off the recorded lattice.
   No network, no clock, no animation. The same answers are produced by
   build/workstation.py and checked by build/workstation_parity.py. */
(function (root, factory) {
  var api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  if (root) root.DeskEngine = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  function idx(growth, shield) {
    return (growth === 3 ? 0 : 2) + (shield === "book" ? 1 : 0);
  }

  function fieldName(growth, shield) {
    return ["high", "high_book", "low", "low_book"][idx(growth, shield)];
  }

  function cell(model, g, growth, shield) {
    return model.lattice[g][idx(growth, shield)];
  }

  function latticeState(model, state) {
    if (state.g === "exact") {
      return { g: model.nearest_g, growth: 3, shield: state.shield };
    }
    return { g: state.g, growth: state.growth, shield: state.shield };
  }

  function quote(model, state) {
    if (state.g === "exact") {
      var anchor = model.anchors.expansion;
      var cents = state.shield === "book" ? anchor.book_cents : anchor.cca_cents;
      return {
        cents: cents,
        source: "anchor",
        anchor: "expansion",
        g: model.nearest_g,
        g_label: model.exact_g,
        growth: 3,
        shield: state.shield,
        field: state.shield === "book" ? "value_per_share_on_book_depreciation" : "value_per_share"
      };
    }
    return {
      cents: cell(model, state.g, state.growth, state.shield),
      source: "lattice",
      g: state.g,
      g_label: String(state.g),
      growth: state.growth,
      shield: state.shield,
      field: fieldName(state.growth, state.shield)
    };
  }

  function priceRelation(price, a, b) {
    var lo = a < b ? a : b;
    var hi = a > b ? a : b;
    if (price < lo) return "below both estimates";
    if (price > hi) return "above both estimates";
    if (lo === hi) return "equal to both estimates";
    if (price === lo) return "equal to the lower estimate";
    if (price === hi) return "equal to the higher estimate";
    return "between the estimates";
  }

  function bridge(model, a, b) {
    var qa = quote(model, a);
    var qb = quote(model, b);
    var la = latticeState(model, a);
    var lb = latticeState(model, b);
    function q(st) { return quote(model, st).cents; }
    function path(order) {
      var steps = [];
      var cur = { g: lb.g, growth: lb.growth, shield: lb.shield };
      var prev = q(cur);
      var i, kind, next, now;
      for (i = 0; i < order.length; i++) {
        kind = order[i];
        next = { g: cur.g, growth: cur.growth, shield: cur.shield };
        if (kind === "share") next.g = la.g;
        else if (kind === "growth") next.growth = la.growth;
        else next.shield = la.shield;
        now = q(next);
        steps.push({
          kind: kind,
          cents: now - prev,
          from: { g: cur.g, growth: cur.growth, shield: cur.shield },
          to: { g: next.g, growth: next.growth, shield: next.shield }
        });
        cur = next;
        prev = now;
      }
      return steps;
    }
    var shareFirst = path(["share", "growth", "shield"]);
    var growthFirst = path(["growth", "share", "shield"]);
    var latticeEnd = q(la);
    var latticeStart = q(lb);
    var pathSum = 0;
    var i;
    for (i = 0; i < shareFirst.length; i++) pathSum += shareFirst[i].cents;
    var residualA = qa.cents - latticeEnd;
    var residualB = qb.cents - latticeStart;
    var total = pathSum + residualA - residualB;
    return {
      a: qa,
      b: qb,
      difference: qa.cents - qb.cents,
      share_first: shareFirst,
      growth_first: growthFirst,
      residual_a: residualA,
      residual_b: residualB,
      ties: total === (qa.cents - qb.cents)
    };
  }

  function shieldName(shield) {
    return shield === "book" ? "book depreciation" : "capital cost allowance";
  }

  function moves(model, spec) {
    var share = cell(model, spec.shareTo, spec.shareGrowth, spec.shareShield)
      - cell(model, spec.shareFrom, spec.shareGrowth, spec.shareShield);
    var growth = cell(model, spec.growthAt, 3, spec.growthShield)
      - cell(model, spec.growthAt, 2, spec.growthShield);
    var shield = cell(model, spec.shieldAt, spec.shieldGrowth, "cca")
      - cell(model, spec.shieldAt, spec.shieldGrowth, "book");
    return { share: share, growth: growth, shield: shield };
  }

  function abs(n) { return n < 0 ? -n : n; }

  function testClaim(model, spec) {
    var m = moves(model, spec);
    var rank = [
      { id: "share", cents: abs(m.share) },
      { id: "growth", cents: abs(m.growth) },
      { id: "shield", cents: abs(m.shield) }
    ];
    rank.sort(function (a, b) { return b.cents - a.cents || (a.id < b.id ? -1 : 1); });
    var top = rank[0].cents;
    var winners = rank.filter(function (r) { return r.cents === top; }).map(function (r) { return r.id; });
    var holds = winners.length === 1 && winners[0] === spec.pick;
    return { holds: holds, winners: winners, moves: m, pick: spec.pick };
  }

  function theorem(model) {
    var lat = model.lattice;
    var minGrowth = null, maxShare = null, maxShield = null, monotonic = true;
    var g, s, series, lo, hi, loG, hiG, gm, sh;
    for (s = 0; s < 4; s++) {
      series = [];
      for (g = 0; g < lat.length; g++) series.push(lat[g][s]);
      for (g = 0; g < series.length - 1; g++) if (series[g + 1] < series[g]) monotonic = false;
      lo = series[0]; hi = series[0]; loG = 0; hiG = 0;
      for (g = 1; g < series.length; g++) {
        if (series[g] < lo) { lo = series[g]; loG = g; }
        if (series[g] > hi) { hi = series[g]; hiG = g; }
      }
      if (!maxShare || (hi - lo) > maxShare.cents) {
        maxShare = { cents: hi - lo, series: s, from: loG, to: hiG };
      }
    }
    for (g = 0; g < lat.length; g++) {
      for (s = 0; s < 2; s++) {
        gm = lat[g][s] - lat[g][s + 2];
        if (!minGrowth || gm < minGrowth.cents) minGrowth = { cents: gm, g: g, shield: s === 1 ? "book" : "cca" };
      }
      sh = abs(lat[g][0] - lat[g][1]);
      if (!maxShield || sh > maxShield.cents) maxShield = { cents: sh, g: g, growth: 3 };
      sh = abs(lat[g][2] - lat[g][3]);
      if (!maxShield || sh > maxShield.cents) maxShield = { cents: sh, g: g, growth: 2 };
    }
    return {
      min_growth_cents: minGrowth.cents,
      min_growth_g: minGrowth.g,
      min_growth_shield: minGrowth.shield,
      max_share_cents: maxShare.cents,
      max_share_series: maxShare.series,
      max_share_from: maxShare.from,
      max_share_to: maxShare.to,
      max_shield_cents: maxShield.cents,
      max_shield_g: maxShield.g,
      max_shield_growth: maxShield.growth,
      monotonic: monotonic,
      growth_beats_share: minGrowth.cents > maxShare.cents
    };
  }

  function presets(model) {
    var exp = model.anchors.expansion;
    var maint = model.anchors.maintenance;
    var n = model.nearest_g;
    var diagonal = exp.cca_cents - maint.cca_cents;
    var share2 = cell(model, n, 2, "cca") - cell(model, 0, 2, "cca");
    var share3 = cell(model, n, 3, "cca") - cell(model, 0, 3, "cca");
    var growth = cell(model, n, 3, "cca") - cell(model, n, 2, "cca");
    var price = model.price_cents;
    var relation = priceRelation(price, exp.cca_cents, maint.cca_cents);
    var shieldGap = exp.gap_cents > maint.gap_cents ? exp.gap_cents : maint.gap_cents;
    return {
      programme: {
        holds: share2 === diagonal || share3 === diagonal,
        diagonal: diagonal, share2: share2, share3: share3
      },
      price_above: { holds: relation === "above both estimates", relation: relation },
      shield: { holds: shieldGap >= abs(diagonal), shield_gap: shieldGap, diagonal: diagonal },
      owned_only: { holds: model.tax.owned_only >= 0, owned_only: model.tax.owned_only },
      terminal: { holds: model.anchors.expansion.tv_share_bp <= 500000, tv_share_bp: model.anchors.expansion.tv_share_bp },
      allocation: { holds: model.allocation.spread_cents >= 100, spread_cents: model.allocation.spread_cents },
      growth_over_share: {
        holds: growth > share2 && growth > share3,
        growth: growth, share2: share2, share3: share3
      }
    };
  }

  function run(model, c) {
    if (c.op === "quote") return quote(model, c.state);
    if (c.op === "bridge") return bridge(model, c.a, c.b);
    if (c.op === "claim") return testClaim(model, c.spec);
    if (c.op === "theorem") return theorem(model);
    if (c.op === "presets") return presets(model);
    if (c.op === "price") return priceRelation(c.price, c.a, c.b);
    if (c.op === "money") return money(c.cents);
    return { error: "unknown" };
  }

  function money(cents) {
    var neg = cents < 0;
    var n = neg ? -cents : cents;
    var whole = String(Math.floor(n / 100));
    var frac = String(n % 100);
    if (frac.length < 2) frac = "0" + frac;
    whole = whole.replace(/\B(?=(\d{3})+(?!\d))/g, ",");
    return (neg ? "-" : "") + "$" + whole + "." + frac;
  }

  return {
    idx: idx,
    fieldName: fieldName,
    cell: cell,
    quote: quote,
    priceRelation: priceRelation,
    bridge: bridge,
    moves: moves,
    testClaim: testClaim,
    theorem: theorem,
    presets: presets,
    money: money,
    shieldName: shieldName,
    run: run
  };
});

if (typeof module === "object" && module.exports && require.main === module) {
  var fs = require("fs");
  var model = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
  var cases = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
  var out = cases.map(function (c) { return module.exports.run(model, c); });
  process.stdout.write(JSON.stringify(out));
}
