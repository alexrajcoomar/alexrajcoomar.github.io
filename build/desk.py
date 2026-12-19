# -*- coding: utf-8 -*-
"""The Dollarama desk: which assumption moves the valuation, read off its own record.

Writes dollarama-desk.html from content/valuation-output.json. Nothing here
recomputes a cash flow. The recorded surfaces (the lattice of four series
over every whole growth share of capital spending, the grid of terminal
growth against growth share, the allocation bounds, the two readings and
the close) are copied as integer cents, and every figure the page prints is
a difference, a bound or a cell of those cents, or a percentage the record
states.

The page carries a small engine (ENGINE below) that the browser runs for
the scenario control. Check 46 in build/build_site.py reads the engine and
the model back out of the finished page, runs the engine under node, and
requires every figure it returns to equal parity() here; requires the
bridge this module derives from the lattice to equal the bridge that
build/valuation.py recorded on its own; requires every dollar figure the
desk shares with canadian-dcf-cca.html to be printed there too; and
requires the numerals on the page to be exactly a fresh render's.

First drafted on claude/fpa-door-on-main (PR 37), itself rebuilt from Grok's
study on grok/explore-workstation (PR 29). Rebuilt here on the corrected
record: the answer comes first, as a tornado of the recorded drivers, then
the bridge, then what the record cannot show.

Run:  python3 build/desk.py        (after build/valuation.py, if it moved)
"""
import html as H
import json, os, re
from decimal import Decimal, ROUND_HALF_UP

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "content", "valuation-output.json")
OUT = os.path.join(ROOT, "dollarama-desk.html")
WORKBOOK = "dollarama-model.xlsx"
SIBLING = "canadian-dcf-cca.html"
FIELDS = ("high", "high_book", "low", "low_book")      # 3% CCA, 3% book, 2% CCA, 2% book
# the cells of the workbook the page tells a reader to change; check 46
# holds that the workbook still labels them so
WORKBOOK_LABELS = ("Terminal growth, expansion reading", "Terminal growth, maintenance reading",
                   "Growth share of capital spending, maintenance reading")


def load():
    with open(SRC, encoding="utf-8") as fh:
        return json.load(fh, parse_float=Decimal)


def cents(d):
    return int(Decimal(d).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) * 100)


def hundredths(d):
    return None if d is None else cents(d)


def two(d):
    """A rate the record states to four places, printed to two."""
    return format(Decimal(d).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), "f")


def model(raw=None):
    """The record the page and its engine read. Integer cents throughout."""
    raw = raw or load()
    rows = raw["lattice"]["rows"]
    lattice = []
    for i, row in enumerate(rows):
        if int(row["g"]) != i:
            raise SystemExit("desk: lattice row %d is labelled %s" % (i, row["g"]))
        lattice.append([cents(row[k]) for k in FIELDS])
    by = {a["anchor"]: a for a in raw["anchors"]}
    exp, mnt = by["Expansion reading"], by["Maintenance reading"]
    exact = Decimal(raw["expansion_growth_capex_share"])
    br = raw["bridge"]
    step = int(br["corner_growth_share_percent"])
    if step != int(exact.quantize(Decimal("1"), rounding=ROUND_HALF_UP)):
        raise SystemExit("desk: the recorded bridge turns at %d%%, not at the published share's nearest step" % step)
    gr = raw["grid"]
    cases = raw["allocation_sensitivity"]["cases"]
    rev = {r["anchor"]: r for r in raw["reverse"]}
    coc = raw["cost_of_capital"]
    m = {
        "lattice": lattice,
        "step": step,
        "exact": two(exact),
        "price": cents(coc["share_price"]),
        "wacc": two(coc["wacc"]),
        "expansion": {"cca": cents(exp["value_per_share"]),
                      "book": cents(exp["value_per_share_on_book_depreciation"]),
                      "share": int(Decimal(exp["growth_capex_share"]).quantize(Decimal("1"), rounding=ROUND_HALF_UP)),
                      "growth": int(exp["terminal"]["growth"]),
                      "implied_wacc": two(rev["Expansion reading"]["implied_wacc"])},
        "maintenance": {"cca": cents(mnt["value_per_share"]),
                        "book": cents(mnt["value_per_share_on_book_depreciation"]),
                        "share": int(Decimal(mnt["growth_capex_share"])),
                        "growth": int(mnt["terminal"]["growth"]),
                        "implied_wacc": two(rev["Maintenance reading"]["implied_wacc"])},
        "grid": {"tg": [int(x) for x in gr["terminal_growth_tenths_of_a_percent"]],
                 "share": [int(x) for x in gr["growth_capex_share_percent"]],
                 "rows": [[cents(v) for v in r] for r in gr["rows"]],
                 "cross": [hundredths(x) for x in gr["price_crossing_growth_share_percent"]]},
        "alloc": sorted(cents(c["value_per_share"]) for c in cases.values()),
        "beta": {"low": two(coc["beta_regression"]["low"]), "high": two(coc["beta_regression"]["high"]),
                 "coe_low": two(coc["cost_of_equity_at_beta_low"]),
                 "coe_high": two(coc["cost_of_equity_at_beta_high"])},
    }
    m["alloc"] = [m["alloc"][0], m["alloc"][-1]]
    fy = re.search(r"\(fiscal (\d{4})\)", raw["base_year"]["fiscal_year"])
    if not fy:
        raise SystemExit("desk: the record does not name its fiscal year")
    m["fiscal"] = int(fy.group(1))
    # the readings, the grid and the lattice are one surface seen three ways:
    # refuse a record in which they no longer meet
    g = m["grid"]
    if (m["maintenance"]["share"], m["maintenance"]["growth"]) != (0, 2) or lattice[0][2] != m["maintenance"]["cca"]:
        raise SystemExit("desk: the maintenance reading is not lattice row 0 at 2% terminal growth")
    if m["expansion"]["growth"] != 3 or m["expansion"]["share"] != step:
        raise SystemExit("desk: the expansion reading is not at 3% terminal growth on its nearest step")
    if g["tg"][0] != 10 * m["maintenance"]["growth"] or g["tg"][-1] != 10 * m["expansion"]["growth"]:
        raise SystemExit("desk: the grid does not run from one reading's terminal growth to the other's")
    if g["rows"][0][0] != m["maintenance"]["cca"]:
        raise SystemExit("desk: the grid's first cell is not the maintenance reading")
    for j, s in enumerate(g["share"]):
        if s <= len(lattice) - 1 and (g["rows"][0][j], g["rows"][-1][j]) != (lattice[s][2], lattice[s][0]):
            raise SystemExit("desk: the grid and the lattice disagree at a %d%% growth share" % s)
    if any(b - a != 1 for a, b in zip(g["tg"], g["tg"][1:])):
        raise SystemExit("desk: the grid's terminal growth does not step by a tenth of a point")
    if len({b - a for a, b in zip(g["share"], g["share"][1:])}) != 1:
        raise SystemExit("desk: the grid's growth share does not step evenly")
    seen = False
    for c in g["cross"]:
        if c is None and seen:
            raise SystemExit("desk: the close is crossed at a lower terminal growth and not at a higher one")
        seen = seen or c is not None
    if not seen or g["cross"][0] is not None:
        raise SystemExit("desk: the page is written for a close that some, not all, terminal growth rates reach")
    if not (m["alloc"][0] <= m["expansion"]["cca"] <= m["alloc"][1]):
        raise SystemExit("desk: the published reading lies outside the allocation bounds")
    return m


def recorded_bridge(raw=None):
    """The bridge as build/valuation.py recorded it, in cents: the desk
    derives its own from the lattice, and check 46 holds the two equal."""
    b = (raw or load())["bridge"]
    return {"from": cents(b["from_value"]), "to": cents(b["to_value"]), "gap": cents(b["gap"]),
            "share2": cents(b["growth_share_first"]["growth_share"]),
            "growthN": cents(b["growth_share_first"]["terminal_growth"]),
            "growth0": cents(b["terminal_growth_first"]["terminal_growth"]),
            "share3": cents(b["terminal_growth_first"]["growth_share"]),
            "share_avg": cents(b["growth_share_average"]),
            "growth_avg": cents(b["terminal_growth_average"]),
            "adj": cents(b["adjustment"])}


# ------------------------------------------------------------ arithmetic --
# The same functions, line for line, are ENGINE below. The order-independent
# split is kept in half-cents (twice the cents) so that nothing is rounded.

def cell(m, g, growth, shield):
    return m["lattice"][g][(0 if growth == 3 else 2) + (1 if shield == "book" else 0)]


def split(m):
    n = m["step"]
    share2 = cell(m, n, 2, "cca") - cell(m, 0, 2, "cca")
    share3 = cell(m, n, 3, "cca") - cell(m, 0, 3, "cca")
    growth0 = cell(m, 0, 3, "cca") - cell(m, 0, 2, "cca")
    growthN = cell(m, n, 3, "cca") - cell(m, n, 2, "cca")
    adj = m["expansion"]["cca"] - cell(m, n, 3, "cca")
    total = m["expansion"]["cca"] - m["maintenance"]["cca"]
    return {"share2": share2, "share3": share3, "growth0": growth0, "growthN": growthN,
            "adj": adj, "total": total, "interaction": share3 - share2,
            "share_x2": share2 + share3, "growth_x2": growth0 + growthN,
            "ties": (share2 + growthN + adj == total) and (growth0 + share3 + adj == total)
                    and (share3 - share2 == growthN - growth0)}


def bounds(m):
    L = m["lattice"]
    last = len(L) - 1
    min_growth, max_share = None, None
    for g in range(len(L)):
        for s in (0, 1):
            d = L[g][s] - L[g][s + 2]
            if min_growth is None or d < min_growth[0]:
                min_growth = (d, g, s)
    for s in range(4):
        d = L[last][s] - L[0][s]
        if max_share is None or d > max_share[0]:
            max_share = (d, s)
    falls = 0
    for s in range(4):
        for g in range(last):
            if L[g + 1][s] < L[g][s]:
                falls += 1
    return {"min_growth": min_growth[0], "min_growth_g": min_growth[1], "min_growth_book": min_growth[2],
            "max_share": max_share[0], "max_share_series": max_share[1], "last": last, "falls": falls}


def answer(m):
    b = bounds(m)
    return "growth" if b["min_growth"] > b["max_share"] else ("share" if b["max_share"] > b["min_growth"] else "neither")


def tornado(m):
    """Each recorded driver over the range the record holds for it, every
    other input as the expansion reading publishes it; widest first."""
    n, last = m["step"], len(m["lattice"]) - 1
    rows = [{"id": "growth", "lo": cell(m, n, 2, "cca"), "hi": cell(m, n, 3, "cca")},
            {"id": "share", "lo": cell(m, 0, 3, "cca"), "hi": cell(m, last, 3, "cca")},
            {"id": "shield", "lo": min(m["expansion"]["book"], m["expansion"]["cca"]),
             "hi": max(m["expansion"]["book"], m["expansion"]["cca"])},
            {"id": "alloc", "lo": m["alloc"][0], "hi": m["alloc"][1]}]
    for r in rows:
        r["swing"] = r["hi"] - r["lo"]
    order = ["growth", "share", "shield", "alloc"]
    rows.sort(key=lambda r: (-r["swing"], order.index(r["id"])))
    return rows


def steps(m):
    """The grid's own sensitivities: what one step of each driver is worth,
    least and most, anywhere on the grid."""
    R = m["grid"]["rows"]
    tg = [R[i + 1][j] - R[i][j] for i in range(len(R) - 1) for j in range(len(R[0]))]
    sh = [R[i][j + 1] - R[i][j] for i in range(len(R)) for j in range(len(R[0]) - 1)]
    return {"tg_lo": min(tg), "tg_hi": max(tg), "share_lo": min(sh), "share_hi": max(sh)}


def threshold(m):
    """The lowest terminal growth on the grid at which some growth share
    reaches the close, the one below it, and the shares that reach it."""
    c = m["grid"]["cross"]
    k = next(i for i, x in enumerate(c) if x is not None)
    return {"first": k, "tg_first": m["grid"]["tg"][k], "tg_below": m["grid"]["tg"][k - 1],
            "share_first": c[k], "share_top": c[-1]}


def at(m, i, j):
    """One grid cell and its distance from the close: the scenario control."""
    v = m["grid"]["rows"][i][j]
    return {"v": v, "vs": v - m["price"]}


def parity(m):
    """Everything the engine is asked for, as this module computes it."""
    G = m["grid"]
    return {"split": split(m), "bounds": bounds(m), "answer": answer(m),
            "tornado": tornado(m), "steps": steps(m), "threshold": threshold(m),
            "scenarios": [[at(m, i, j) for j in range(len(G["share"]))] for i in range(len(G["tg"]))],
            "above_maintenance": m["price"] - m["maintenance"]["cca"],
            "below_expansion": m["expansion"]["cca"] - m["price"]}


def leaves(x):
    if isinstance(x, dict):
        return sum(leaves(v) for v in x.values())
    if isinstance(x, list):
        return sum(leaves(v) for v in x)
    return 1


ENGINE = r"""(function(root){
  "use strict";
  function cell(m,g,growth,shield){ return m.lattice[g][(growth===3?0:2)+(shield==="book"?1:0)]; }
  function split(m){
    var n=m.step;
    var share2=cell(m,n,2,"cca")-cell(m,0,2,"cca"), share3=cell(m,n,3,"cca")-cell(m,0,3,"cca");
    var growth0=cell(m,0,3,"cca")-cell(m,0,2,"cca"), growthN=cell(m,n,3,"cca")-cell(m,n,2,"cca");
    var adj=m.expansion.cca-cell(m,n,3,"cca"), total=m.expansion.cca-m.maintenance.cca;
    return {share2:share2,share3:share3,growth0:growth0,growthN:growthN,adj:adj,total:total,
      interaction:share3-share2,share_x2:share2+share3,growth_x2:growth0+growthN,
      ties:(share2+growthN+adj===total)&&(growth0+share3+adj===total)&&(share3-share2===growthN-growth0)};
  }
  function bounds(m){
    var L=m.lattice, last=L.length-1, mg=null, ms=null, falls=0, g, s, d;
    for(g=0;g<L.length;g++) for(s=0;s<2;s++){ d=L[g][s]-L[g][s+2]; if(mg===null||d<mg[0]) mg=[d,g,s]; }
    for(s=0;s<4;s++){ d=L[last][s]-L[0][s]; if(ms===null||d>ms[0]) ms=[d,s]; }
    for(s=0;s<4;s++) for(g=0;g<last;g++) if(L[g+1][s]<L[g][s]) falls++;
    return {min_growth:mg[0],min_growth_g:mg[1],min_growth_book:mg[2],max_share:ms[0],max_share_series:ms[1],last:last,falls:falls};
  }
  function answer(m){ var b=bounds(m);
    return b.min_growth>b.max_share?"growth":(b.max_share>b.min_growth?"share":"neither"); }
  function tornado(m){
    var n=m.step, last=m.lattice.length-1, E=m.expansion, order=["growth","share","shield","alloc"];
    var rows=[{id:"growth",lo:cell(m,n,2,"cca"),hi:cell(m,n,3,"cca")},
      {id:"share",lo:cell(m,0,3,"cca"),hi:cell(m,last,3,"cca")},
      {id:"shield",lo:Math.min(E.book,E.cca),hi:Math.max(E.book,E.cca)},
      {id:"alloc",lo:m.alloc[0],hi:m.alloc[1]}];
    rows.forEach(function(r){ r.swing=r.hi-r.lo; });
    rows.sort(function(a,b){ return (b.swing-a.swing)||(order.indexOf(a.id)-order.indexOf(b.id)); });
    return rows;
  }
  function steps(m){
    var R=m.grid.rows, tg=[], sh=[], i, j;
    for(i=0;i<R.length-1;i++) for(j=0;j<R[0].length;j++) tg.push(R[i+1][j]-R[i][j]);
    for(i=0;i<R.length;i++) for(j=0;j<R[0].length-1;j++) sh.push(R[i][j+1]-R[i][j]);
    return {tg_lo:Math.min.apply(null,tg),tg_hi:Math.max.apply(null,tg),
      share_lo:Math.min.apply(null,sh),share_hi:Math.max.apply(null,sh)};
  }
  function threshold(m){
    var c=m.grid.cross, k=0; while(c[k]===null) k++;
    return {first:k,tg_first:m.grid.tg[k],tg_below:m.grid.tg[k-1],share_first:c[k],share_top:c[c.length-1]};
  }
  function at(m,i,j){ var v=m.grid.rows[i][j]; return {v:v,vs:v-m.price}; }
  function parity(m){
    var G=m.grid, sc=[], i, j, row;
    for(i=0;i<G.tg.length;i++){ row=[]; for(j=0;j<G.share.length;j++) row.push(at(m,i,j)); sc.push(row); }
    return {split:split(m),bounds:bounds(m),answer:answer(m),tornado:tornado(m),steps:steps(m),
      threshold:threshold(m),scenarios:sc,
      above_maintenance:m.price-m.maintenance.cca,below_expansion:m.expansion.cca-m.price};
  }
  function money(c){ var n=Math.abs(c), d=Math.floor(n/100), r=n%100;
    return "$"+String(d).replace(/\B(?=(\d{3})+(?!\d))/g,",")+"."+(r<10?"0":"")+r; }
  var api={cell:cell,split:split,bounds:bounds,answer:answer,tornado:tornado,steps:steps,
    threshold:threshold,at:at,parity:parity,money:money};
  if(typeof module==="object"&&module.exports) module.exports=api;
  root.DeskEngine=api;
})(typeof globalThis!=="undefined"?globalThis:this);"""


UI = r"""(function(){
  var E=window.DeskEngine, el=document.getElementById('desk-model'); if(!E||!el) return;
  var m=JSON.parse(el.textContent);
  var tg=document.getElementById('desk-tg'), sh=document.getElementById('desk-sh');
  var tgo=document.getElementById('desk-tg-at'), sho=document.getElementById('desk-sh-at');
  var v=document.getElementById('desk-v'), vs=document.getElementById('desk-vs');
  if(!tg||!sh) return;
  function show(){
    var i=+tg.value, j=+sh.value, r=E.at(m,i,j), t=m.grid.tg[i];
    tgo.textContent=Math.floor(t/10)+'.'+(t%10)+'%';
    sho.textContent=m.grid.share[j]+'%';
    v.textContent=E.money(r.v);
    vs.textContent=r.vs===0?'at the close':E.money(r.vs)+(r.vs>0?' above the close':' below the close');
  }
  tg.addEventListener('input',show); sh.addEventListener('input',show);
  show();
})();"""


CSS = r"""
/* The desk. No new hue: ink for the record, ink-3 for the lesser lever,
   the accent for the close and for the published reading. */
.desk-head{padding:2.2rem 0 0}
.desk-kick{margin:0;font-size:var(--meta-size);letter-spacing:var(--meta-track);text-transform:uppercase;
  font-weight:var(--meta-weight);color:var(--ink-3)}
.desk-kick a{color:var(--ink);border-bottom:1px solid var(--rule-strong)}
.desk h1{margin:.4rem 0 0;font-size:clamp(1.45rem,3vw,2.1rem);line-height:1.14;letter-spacing:-.02em;max-width:26ch}
.desk-ans{margin:.9rem 0 0;font-size:clamp(2.4rem,8vw,4.6rem);line-height:.92;letter-spacing:-.045em;font-weight:640;color:var(--ink)}
.desk-why{margin:.7rem 0 0;max-width:40rem;line-height:1.5;color:var(--ink);font-size:1.05rem}
.desk-why b{font-weight:650;font-variant-numeric:tabular-nums}
.desk-first{display:grid;gap:1.4rem 2.75rem;margin-top:1.4rem;min-width:0}
.desk-first > *{min-width:0}
.desk-fig{margin:0;min-width:0}
.desk-fig figcaption{margin-top:.55rem;font-size:.84rem;color:var(--ink-3);line-height:1.45}
.tor{list-style:none;margin:0;padding:0;position:relative}
.tor li{padding:.55rem 0 .6rem;border-top:1px solid var(--rule)}
.tor li:first-child{border-top:2px solid var(--ink)}
.tor-lab{display:flex;flex-wrap:wrap;justify-content:space-between;gap:.1rem .8rem;font-size:.92rem;line-height:1.35}
.tor-lab b{font-weight:620;color:var(--ink)}
.tor-lab span{color:var(--ink-3);font-size:.84rem}
.tor-sw{font-variant-numeric:tabular-nums;font-weight:650;color:var(--ink);white-space:nowrap}
.trk{position:relative;height:1.35rem;margin-top:.35rem}
.trk i{position:absolute;top:0;bottom:0;display:block;min-width:2px}
.trk .b1{background:var(--ink)}
.trk .b2{background:var(--ink-3)}
.trk .px{left:var(--px);top:-.2rem;bottom:-.2rem;width:0;min-width:0;border-left:2px solid var(--accent)}
.trk .pub{left:var(--pub);top:-.2rem;bottom:-.2rem;width:0;min-width:0;border-left:2px dotted var(--ink)}
.tor-lab .tor-rng{color:var(--ink-2);font-variant-numeric:tabular-nums;white-space:nowrap}
.desk-axis{display:flex;justify-content:space-between;margin-top:.3rem;padding-top:.3rem;border-top:1px solid var(--ink-3);
  font-size:.76rem;color:var(--ink-3);font-variant-numeric:tabular-nums}
.desk-legend{display:flex;flex-wrap:wrap;gap:.3rem 1.1rem;margin:.5rem 0 0;padding:0;list-style:none;font-size:.82rem;color:var(--ink-2)}
.desk-legend i{display:inline-block;width:0;height:.85rem;margin-right:.4rem;vertical-align:-.1rem}
.desk-legend .lpx{border-left:2px solid var(--accent)}
.desk-legend .lpub{border-left:2px dotted var(--ink)}
.desk-dec{margin:0;padding-top:.9rem;border-top:2px solid var(--ink)}
.desk-dec h2{margin:0;font-size:var(--meta-size);letter-spacing:var(--meta-track);text-transform:uppercase;
  font-weight:var(--meta-weight);color:var(--ink-3)}
.desk-dec p{margin:.5rem 0 0;line-height:1.55;color:var(--ink)}
.desk-dec .wb{color:var(--ink-2);font-size:.95rem}
.desk-sec{margin-top:2.8rem;max-width:46rem}
.desk-sec h2{margin:0;font-size:1.2rem;letter-spacing:-.01em}
.desk-sec p{margin:.6rem 0 0;line-height:1.55;color:var(--ink-2)}
.desk-sec p b{color:var(--ink);font-weight:620}
.wf{list-style:none;margin:1rem 0 0;padding:0}
.wf li{padding:.5rem 0 .55rem;border-top:1px solid var(--rule)}
.wf li.end{border-top:2px solid var(--ink)}
.wf .tor-lab b{font-weight:600}
.wf .b0{background:var(--ink)}
.wf .bs{background:var(--ink-3)}
.wf .bg{background:var(--ink)}
.wf .ba{background:var(--accent)}
.wf .mk{width:0;min-width:0;border-left:3px solid var(--ink);top:-.15rem;bottom:-.15rem}
.desk-orders{width:100%;margin-top:1.2rem;border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:.9rem}
.desk-orders caption{text-align:left;font-size:.82rem;color:var(--ink-3);padding-bottom:.25rem}
.desk-orders th,.desk-orders td{padding:.42rem .45rem;border-top:1px solid var(--rule);text-align:right;vertical-align:top}
.desk-orders th[scope=row]{text-align:left;font-weight:600}
.desk-orders thead th:first-child,.desk-grid thead th:first-child{text-align:left}
.desk-orders thead th{font-weight:560;color:var(--ink-3);font-size:.78rem;border-top:0}
.desk-orders tr.avg th,.desk-orders tr.avg td{border-top:2px solid var(--ink);font-weight:650;color:var(--ink)}
.desk-orders small{display:block;font-size:.76rem;color:var(--ink-3);font-weight:400}
.desk-limits{margin:.8rem 0 0;padding:0;list-style:none}
.desk-limits li{padding:.6rem 0;border-top:1px solid var(--rule);line-height:1.55;color:var(--ink-2)}
.desk-limits li b{color:var(--ink);font-weight:620}
.desk-ctl{display:none}
.js .desk-ctl{display:grid;gap:.9rem;margin-top:1rem;padding:1rem 0 .2rem;border-top:2px solid var(--ink)}
.desk-ctl label{display:grid;gap:.15rem;font-size:var(--meta-size);letter-spacing:var(--meta-track);
  text-transform:uppercase;font-weight:var(--meta-weight);color:var(--ink-3)}
.desk-ctl label output{color:var(--ink);font-variant-numeric:tabular-nums;letter-spacing:0}
.desk-ctl input{width:100%;min-height:44px;margin:0;accent-color:var(--accent)}
.desk-out{margin:0;font-size:1.05rem;color:var(--ink);font-variant-numeric:tabular-nums}
.desk-out b{font-size:1.6rem;font-weight:650;letter-spacing:-.02em;margin-right:.5rem}
.desk-out span{color:var(--ink-2)}
.desk-grid{width:100%;margin-top:1.2rem;border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:.9rem}
.desk-grid caption{text-align:left;font-size:.82rem;color:var(--ink-3);padding-bottom:.25rem;line-height:1.4}
.desk-grid th,.desk-grid td{padding:.34rem .45rem;border-top:1px solid var(--rule);text-align:right}
.desk-grid th[scope=row]{text-align:left;font-weight:600}
.desk-grid thead th{font-weight:560;color:var(--ink-3);font-size:.78rem;border-top:0;vertical-align:bottom}
.desk-grid td.up{color:var(--ink);font-weight:620}
.desk-grid td.no{color:var(--ink-3)}
.desk-src{margin-top:2.6rem;font-size:.88rem;color:var(--ink-3);max-width:46rem;line-height:1.5}
@media (min-width:64rem){
  .desk-first{grid-template-columns:minmax(0,1.25fr) minmax(0,.75fr);align-items:start}
}
@media (max-width:30rem){
  .desk-axis span:nth-child(even){visibility:hidden}
  .desk-orders,.desk-grid{font-size:.8rem}
  .desk-orders th,.desk-orders td,.desk-grid th,.desk-grid td{padding:.36rem .2rem}
}
@media (max-width:22rem){
  .desk-orders,.desk-grid{font-size:.72rem}
  .desk-orders th,.desk-orders td,.desk-grid th,.desk-grid td{padding:.32rem .1rem}
  .desk-orders thead th,.desk-grid thead th{font-size:.66rem}
}
@media print{.desk-ctl{display:none}}
"""


# ---------------------------------------------------------------- render --

def esc(s):
    return H.escape(str(s))


def money(c):
    n = abs(int(c))
    return "$%s.%02d" % (format(n // 100, ","), n % 100)


def money2(x2):
    """A figure held in half-cents: the half is kept, not rounded."""
    if x2 % 2:
        n = abs(x2)
        return "$%s.%02d5" % (format(n // 200, ","), (n % 200) // 2)
    return money(x2 // 2)


def plus(c):
    return ("+" if c > 0 else ("\u2212" if c < 0 else "")) + money(c)


def pct(x):
    return "%s%%" % x


def tenths(t):
    return "%d.%d%%" % (t // 10, t % 10)


def share_pct(h):
    """A share the record states in hundredths of a per cent."""
    return "%d.%02d%%" % (h // 100, h % 100)


class Scale:
    """Positions on one dollar axis, as percentages of a track's width."""
    def __init__(self, lo, hi, tick):
        self.lo, self.hi, self.tick = (lo // tick) * tick, -(-hi // tick) * tick, tick

    def x(self, c):
        return 100.0 * (c - self.lo) / (self.hi - self.lo)

    def bar(self, a, b, cls):
        a, b = min(a, b), max(a, b)
        return '<i class="%s" style="left:%.3f%%;width:%.3f%%"></i>' % (cls, self.x(a), self.x(b) - self.x(a))

    def axis(self):
        v, out = self.lo, []
        while v <= self.hi:
            out.append("<span>$%d</span>" % (v // 100))
            v += self.tick
        return '<div class="desk-axis" aria-hidden="true">%s</div>' % "".join(out)


TORNADO = {
    "growth": ("Terminal growth", "{g0}% or {g1}%, at the {n}% growth share"),
    "share": ("Growth share of capital spending", "{s0}% to {last}%, at {g1}% terminal growth"),
    "shield": ("Tax shield method", "book depreciation or capital cost allowance"),
    "alloc": ("Tax base across the allowance classes", "fastest classes first, or slowest first"),
}


def render(m=None):
    m = m or model()
    sp, bd, win, tr = split(m), bounds(m), answer(m), tornado(m)
    st, th = steps(m), threshold(m)
    if not sp["ties"]:
        raise SystemExit("desk: the two orders of the bridge do not tie to the published difference")
    if bd["falls"]:
        raise SystemExit("desk: a series falls as the growth share rises, and the bounds assume it does not")
    if win != "growth" or tr[0]["id"] != "growth":
        raise SystemExit("desk: the page's answer is written for terminal growth, and the record now says %s" % win)
    E, M, P, n, G = m["expansion"], m["maintenance"], m["price"], m["step"], m["grid"]
    last = bd["last"]
    total = sp["total"]
    tw = {r["id"]: r["swing"] for r in tr}
    sstep = G["share"][1] - G["share"][0]

    # the tornado, on one axis that holds every bar and the close
    lo = min([r["lo"] for r in tr] + [P])
    hi = max([r["hi"] for r in tr] + [P])
    S = Scale(lo, hi, 1000)
    tor = []
    for k, r in enumerate(tr):
        name, rng = TORNADO[r["id"]]
        tor.append(
            '<li><div class="tor-lab"><b>%s</b><span class="tor-sw">%s</span></div>'
            '<div class="tor-lab"><span>%s</span><span class="tor-rng">%s to %s</span></div>'
            '<div class="trk" style="--px:%.3f%%;--pub:%.3f%%">%s<i class="px"></i><i class="pub"></i></div></li>'
            % (esc(name), money(r["swing"]), esc(rng.format(n=n, last=last, g0=M["growth"], g1=E["growth"], s0=M["share"])),
               money(r["lo"]), money(r["hi"]), S.x(P), S.x(E["cca"]),
               S.bar(r["lo"], r["hi"], "b1" if k == 0 else "b2")))
    mg_where = "%s, at a %d%% growth share" % ("book depreciation" if bd["min_growth_book"] else "capital cost allowance",
                                               bd["min_growth_g"])
    ms_series = "%s terminal growth, %s" % ("3%" if bd["max_share_series"] < 2 else "2%",
                                            "book depreciation" if bd["max_share_series"] % 2 else "capital cost allowance")

    # the bridge, as a waterfall on its own axis
    W = Scale(min(M["cca"], P), max(E["cca"], P), 1000)
    s_avg2, g_avg2 = sp["share_x2"], sp["growth_x2"]
    p1 = 2 * M["cca"] + s_avg2                         # in half-cents
    p2 = p1 + g_avg2

    def wbar(a2, b2, cls):
        a, b = min(a2, b2) / 2.0, max(a2, b2) / 2.0
        return '<i class="%s" style="left:%.3f%%;width:%.3f%%"></i>' % (cls, W.x(a), W.x(b) - W.x(a))

    def mark(c):
        return '<i class="mk" style="left:%.3f%%"></i>' % W.x(c)

    wf = [
        ('<li><div class="tor-lab"><b>Maintenance reading</b><span class="tor-sw">%s</span></div>'
         '<div class="tor-lab"><span>%s growth share, %s terminal growth</span></div>'
         '<div class="trk" style="--px:%.3f%%">%s<i class="px"></i></div></li>'
         % (money(M["cca"]), pct(M["share"]), pct(M["growth"]), W.x(P), mark(M["cca"]))),
        ('<li><div class="tor-lab"><b>Growth share, %s to %s</b><span class="tor-sw">%s</span></div>'
         '<div class="trk" style="--px:%.3f%%">%s<i class="px"></i></div></li>'
         % (pct(M["share"]), pct(n), "+" + money2(s_avg2), W.x(P), wbar(2 * M["cca"], p1, "bs"))),
        ('<li><div class="tor-lab"><b>Terminal growth, %s to %s</b><span class="tor-sw">%s</span></div>'
         '<div class="trk" style="--px:%.3f%%">%s<i class="px"></i></div></li>'
         % (pct(M["growth"]), pct(E["growth"]), "+" + money2(g_avg2), W.x(P), wbar(p1, p2, "bg"))),
        ('<li><div class="tor-lab"><b>Published share, %s rather than %s</b><span class="tor-sw">%s</span></div>'
         '<div class="trk" style="--px:%.3f%%">%s<i class="px"></i></div></li>'
         % (pct(m["exact"]), pct(n), plus(sp["adj"]), W.x(P), wbar(p2, 2 * E["cca"], "ba"))),
        ('<li class="end"><div class="tor-lab"><b>Expansion reading</b><span class="tor-sw">%s</span></div>'
         '<div class="tor-lab"><span>%s growth share, %s terminal growth</span></div>'
         '<div class="trk" style="--px:%.3f%%">%s<i class="px"></i></div></li>'
         % (money(E["cca"]), pct(m["exact"]), pct(E["growth"]), W.x(P), mark(E["cca"]))),
    ]

    # the two-way table: three growth shares and where the close is crossed
    cols = [j for j, s in enumerate(G["share"]) if s in (0, 50, 100)]
    grid_rows = []
    for i, t in enumerate(G["tg"]):
        tds = "".join('<td class="%s">%s</td>' % ("up" if G["rows"][i][j] >= P else "", money(G["rows"][i][j]))
                      for j in cols)
        cr = G["cross"][i]
        tds += ('<td>%s</td>' % share_pct(cr)) if cr is not None else '<td class="no">never</td>'
        grid_rows.append('<tr><th scope="row">%s</th>%s</tr>' % (tenths(t), tds))
    heads = "".join('<th scope="col">%s share</th>' % pct(G["share"][j]) for j in cols)

    data = json.dumps(m, separators=(",", ":")).replace("<", "\\u003c")
    n_par = leaves(parity(m))
    i0, j0 = 0, 0

    body = f"""<main id="main">
<div class="doc">
<article class="desk" id="desk">
<header class="desk-head">
<p class="desk-kick">The Dollarama desk · FP&amp;A · fiscal {m["fiscal"]} · from <a href="{SIBLING}">The tax base nobody discloses</a></p>
<h1 id="which-assumption-moves-the-value">Which assumption moves Dollarama&#8217;s value more?</h1>
</header>
<p class="desk-ans">Terminal growth.</p>
<p class="desk-why">Raising it from {pct(M["growth"])} to {pct(E["growth"])} adds at least <b>{money(bd["min_growth"])}</b> a share, wherever the model is read. Taking the growth share of capital spending across its whole range, {pct(M["share"])} to {last}%, adds at most <b>{money(bd["max_share"])}</b>.</p>
<div class="desk-first">
<figure class="desk-fig">
<ol class="tor" aria-label="Value per share across each driver's recorded range, widest first">
{chr(10).join(tor)}
</ol>
{S.axis()}
<ul class="desk-legend" aria-hidden="true"><li><i class="lpx"></i>close {money(P)}</li><li><i class="lpub"></i>expansion reading {money(E["cca"])}</li></ul>
<figcaption>A tornado of the four drivers the record varies. Each bar is the value per share, in Canadian dollars, across that driver&#8217;s recorded range with every other input as the expansion reading publishes it, at one discount rate. The smallest swing for terminal growth anywhere on the record is {money(bd["min_growth"])} ({mg_where}); the largest for the growth share is {money(bd["max_share"])} ({ms_series}).</figcaption>
</figure>
<section class="desk-dec" aria-labelledby="for-a-decision">
<h2 id="for-a-decision">What it means for a decision</h2>
<p>Test terminal growth before the capital split. It carries more value at every point the record holds. The tax work barely registers: {money(tw["shield"])} for the shield method, {money(tw["alloc"])} for the allocation.</p>
<p>The close of {money(P)} is a bet on terminal growth. At {tenths(th["tg_below"])} or below, no growth share from {pct(G["share"][0])} to {pct(G["share"][-1])} reaches it. At {tenths(th["tg_first"])} it takes a growth share of at least {share_pct(th["share_first"])}, and at {tenths(G["tg"][-1])} at least {share_pct(th["share_top"])}.</p>
<p class="wb">Change a driver yourself: <a href="{WORKBOOK}" download>{WORKBOOK}</a> is the same valuation with live formulas. The yellow cells on its Inputs sheet include terminal growth for each reading and the maintenance growth share, and both readings follow.</p>
</section>
</div>

<section class="desk-sec" aria-labelledby="where-the-gap-goes">
<h2 id="where-the-gap-goes">Where the {money(total)} goes</h2>
<p>A bridge from one reading to the other. The two readings change two drivers at once, so each step below is the average of moving it first and moving it second.</p>
<ol class="wf" aria-label="Bridge from the maintenance reading to the expansion reading, per share">
{chr(10).join(wf)}
</ol>
{W.axis()}
<ul class="desk-legend" aria-hidden="true"><li><i class="lpx"></i>close {money(P)}</li></ul>
<p>The order matters because the drivers compound. The growth share is worth {money(sp["share2"])} at {pct(M["growth"])} terminal growth and {money(sp["share3"])} at {pct(E["growth"])}; terminal growth is worth {money(sp["growth0"])} at a {pct(M["share"])} growth share and {money(sp["growthN"])} at {pct(n)}. The {money(sp["interaction"])} between the two orders is that interaction, and averaging the orders splits it evenly.</p>
<table class="desk-orders">
<caption>The bridge in both orders, per share</caption>
<thead><tr><th scope="col">Order</th><th scope="col">Growth share</th><th scope="col">Terminal growth</th><th scope="col">Published share</th><th scope="col">Total</th></tr></thead>
<tbody>
<tr><th scope="row">Share first</th><td>{plus(sp["share2"])}<small>at {pct(M["growth"])}</small></td><td>{plus(sp["growthN"])}<small>at {pct(n)}</small></td><td>{plus(sp["adj"])}</td><td>{money(total)}</td></tr>
<tr><th scope="row">Growth first</th><td>{plus(sp["share3"])}<small>at {pct(E["growth"])}</small></td><td>{plus(sp["growth0"])}<small>at {pct(M["share"])}</small></td><td>{plus(sp["adj"])}</td><td>{money(total)}</td></tr>
<tr class="avg"><th scope="row">Average</th><td>{money2(s_avg2)}</td><td>{money2(g_avg2)}</td><td>{money(sp["adj"])}</td><td>{money(total)}</td></tr>
</tbody>
</table>
</section>

<section class="desk-sec" aria-labelledby="what-the-desk-cannot-show">
<h2 id="what-the-desk-cannot-show">What the desk cannot show</h2>
<ul class="desk-limits">
<li><b>One discount rate.</b> Every value here is stored at {pct(m["wacc"])}. The regression behind its beta gives an interval of {m["beta"]["low"]} to {m["beta"]["high"]}, which puts the cost of equity anywhere from {pct(m["beta"]["coe_low"])} to {pct(m["beta"]["coe_high"])}. The record holds no value at those rates, so whether terminal growth still outranks the capital split there is not something this page can say. Run backwards, the close needs a discount rate of {pct(E["implied_wacc"])} under the expansion reading and {pct(M["implied_wacc"])} under the maintenance reading.</li>
<li><b>The forecast drivers.</b> Sales growth, margin, lease cost and working capital are held as published in both readings. The record does not vary them, so the desk does not rank them.</li>
<li><b>Grid points only.</b> The scenario below reads stored cells, in steps of a tenth of a point of terminal growth and {sstep} points of growth share; nothing between them is interpolated.</li>
<li><b>No plan and no actuals.</b> This is a sensitivity reading of one valuation. It is not a budget, a forecast against results or a variance analysis.</li>
</ul>
</section>

<section class="desk-sec" aria-labelledby="run-a-scenario">
<h2 id="run-a-scenario">Run a scenario</h2>
<p>On the stored grid, a tenth of a point of terminal growth is worth {money(st["tg_lo"])} to {money(st["tg_hi"])} a share, and {sstep} points of growth share {money(st["share_lo"])} to {money(st["share_hi"])}.</p>
<div class="desk-ctl">
<label for="desk-tg">Terminal growth <output id="desk-tg-at" for="desk-tg">{tenths(G["tg"][i0])}</output>
<input id="desk-tg" type="range" min="0" max="{len(G["tg"]) - 1}" step="1" value="{i0}"></label>
<label for="desk-sh">Growth share of capital spending <output id="desk-sh-at" for="desk-sh">{pct(G["share"][j0])}</output>
<input id="desk-sh" type="range" min="0" max="{len(G["share"]) - 1}" step="1" value="{j0}"></label>
<p class="desk-out" aria-live="polite"><b id="desk-v">{money(G["rows"][i0][j0])}</b><span id="desk-vs">{money(abs(G["rows"][i0][j0] - P))} below the close</span></p>
</div>
<table class="desk-grid">
<caption>Value per share by terminal growth and growth share, and the growth share at which the close of {money(P)} is reached. Values at or above the close are set in heavier type.</caption>
<thead><tr><th scope="col">Terminal growth</th>{heads}<th scope="col">Reaches the close at</th></tr></thead>
<tbody>
{chr(10).join(grid_rows)}
</tbody>
</table>
</section>

<p class="desk-src">Read from <a href="content/valuation-output.json">content/valuation-output.json</a>, which <a href="build/valuation.py">build/valuation.py</a> writes from the audited filing, and laid out by <a href="build/desk.py">build/desk.py</a>. The script on this page reads the same record; on every build it is run outside the browser and {n_par} figures must agree with the build to the cent, the bridge must equal the one the valuation recorded, and every reading must match <a href="{SIBLING}">the valuation page</a>.</p>
</article>
<script type="application/json" id="desk-model">{data}</script>
<script id="desk-engine">
{ENGINE}
</script>
<script>
{UI}
</script>
</div>
</main>"""
    return body


# figures this page prints that the valuation page prints too, so a reader
# who opens both reads the same number in both; check 46 holds each one
def shared_figures(m=None):
    m = m or model()
    sp = split(m)
    out = [m["expansion"]["cca"], m["maintenance"]["cca"], m["price"], sp["total"],
           sp["share2"], sp["share3"], sp["growth0"], sp["growthN"], sp["adj"]]
    for x2 in (sp["share_x2"], sp["growth_x2"]):
        if x2 % 2 == 0:
            out.append(x2 // 2)
    return [money(c) for c in out]


SHELL_HEAD = """<!DOCTYPE html>
<html lang="en-CA">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>The Dollarama desk</title>
<meta name="author" content="Leesharam Alexander Rajcoomar">
<link rel="preload" href="InterVariable-sub.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="site.css">
<style>%s</style>
<script>
(function(){try{var t=localStorage.getItem('theme');if(t)document.documentElement.setAttribute('data-theme',t);}catch(e){}
document.documentElement.className+=' js';})();
</script>
<!--__meta--><!--/__meta-->
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="top">
  <div class="bar">
    <a class="brand" href="index.html"><span class="mark" aria-hidden="true">A</span>Alex Rajcoomar <span class="sub">portfolio</span></a>
    <nav class="main" aria-label="Sections">
      <a href="index.html">Home</a>
      <a href="library.html">Work</a>
      <a href="atlas.html">Atlas</a>
      <a href="about.html">About</a>
      <a href="colophon.html">Notes</a>
    </nav>
    <div class="hbtns">
      <button class="iconbtn searchbtn" type="button" id="searchbtn" aria-label="Search all work">
        <span aria-hidden="true">&#9906;</span><span class="lbl">Search</span> <kbd>/</kbd>
      </button>
      <button class="iconbtn" type="button" id="themebtn" aria-label="Switch between light and dark">&#9686;</button>
    </div>
  </div>
</header>
"""

SHELL_FOOT = """
<!--__foot--><!--/__foot-->
<!--__tail--><!--/__tail-->
<script src="site.js" defer></script>
</body>
</html>
"""

_MAIN = re.compile(r"<main id=\"main\">.*?</main>", re.S)
_STYLE = re.compile(r"<style>\n/\* The desk\..*?</style>", re.S)


def write():
    """Write the page, or, once the build has dressed it, replace only what
    this module owns: the desk's style block and the main element. The
    head, foot and tail the build writes are left as they are, so a second
    run of either the build or this module rewrites nothing."""
    m = model()
    main = render(m)
    if os.path.exists(OUT):
        text = open(OUT, encoding="utf-8").read()
        if not (_MAIN.search(text) and _STYLE.search(text)):
            raise SystemExit("desk: %s has no main element or desk style to replace" % OUT)
        new = _STYLE.sub(lambda _: "<style>" + CSS + "</style>", text, count=1)
        new = _MAIN.sub(lambda _: main, new, count=1)
    else:
        new = SHELL_HEAD % CSS + main + SHELL_FOOT
    if not os.path.exists(OUT) or new != open(OUT, encoding="utf-8").read():
        open(OUT, "w", encoding="utf-8").write(new)
        print("desk: wrote %s" % os.path.relpath(OUT, ROOT))
    else:
        print("desk: %s already current" % os.path.relpath(OUT, ROOT))
    print("desk: %d figures for the engine to match" % leaves(parity(m)))


if __name__ == "__main__":
    write()
