# -*- coding: utf-8 -*-
"""The Dollarama desk: the valuation's fork, read off its own record.

Writes dollarama-desk.html from content/valuation-output.json. Nothing here
recomputes a cash flow. The four recorded series (terminal growth of 2 or 3
per cent, with capital cost allowance or book depreciation, at every whole
growth share of capital spending), the two published readings and the close
are copied as integer cents, and every figure the page prints is a
difference or an average of those cents.

The page carries a small engine (ENGINE below) that the browser runs to
move the cursor and answer the question. Check 44 in build/build_site.py
reads the engine and the model back out of the finished page, runs the
engine under node, and requires every figure it returns to equal parity()
here, cell by cell. So the browser cannot show a number this module and the
recorded output do not agree on.

Rebuilt compactly from Grok's study on grok/explore-workstation (PR 29):
the lattice reading, the two orders of the bridge and the parity engine are
that study's; the order-independent split and the one-question tester are
the review's.

Run:  python3 build/desk.py        (after build/valuation.py, if it moved)
"""
import html as H
import json, os, re
from decimal import Decimal, ROUND_HALF_UP

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "content", "valuation-output.json")
OUT = os.path.join(ROOT, "dollarama-desk.html")
FIELDS = ("high", "high_book", "low", "low_book")      # 3% CCA, 3% book, 2% CCA, 2% book


def load():
    with open(SRC, encoding="utf-8") as fh:
        return json.load(fh, parse_float=Decimal)


def cents(d):
    return int(Decimal(d).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) * 100)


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
    step = int(exact.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    m = {
        "lattice": lattice,
        "step": step,
        "exact": format(exact, "f"),
        "price": cents(raw["cost_of_capital"]["share_price"]),
        "wacc": format(Decimal(raw["cost_of_capital"]["wacc"]), "f"),
        "expansion": {"cca": cents(exp["value_per_share"]),
                      "book": cents(exp["value_per_share_on_book_depreciation"]),
                      "share": int(Decimal(exp["growth_capex_share"]).quantize(Decimal("1"), rounding=ROUND_HALF_UP)),
                      "growth": int(exp["terminal"]["growth"])},
        "maintenance": {"cca": cents(mnt["value_per_share"]),
                        "book": cents(mnt["value_per_share_on_book_depreciation"]),
                        "share": int(Decimal(mnt["growth_capex_share"])),
                        "growth": int(mnt["terminal"]["growth"])},
    }
    # the two readings sit on the lattice: maintenance is row 0 at 2%, and
    # expansion is the published share at 3%, a few cents off its whole step
    if (m["maintenance"]["share"], m["maintenance"]["growth"]) != (0, 2) or lattice[0][2] != m["maintenance"]["cca"]:
        raise SystemExit("desk: the maintenance reading is not lattice row 0 at 2% terminal growth")
    if m["expansion"]["growth"] != 3 or m["expansion"]["share"] != step:
        raise SystemExit("desk: the expansion reading is not at 3% terminal growth on its nearest step")
    return m


# ------------------------------------------------------------ arithmetic --
# The same functions, line for line, are ENGINE below. Shapley shares are
# kept in half-cents (twice the cents) so that nothing is rounded away.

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
    for s in range(4):
        for g in range(last):
            if L[g + 1][s] < L[g][s]:
                raise SystemExit("desk: series %d falls between steps %d and %d" % (s, g, g + 1))
    return {"min_growth": min_growth[0], "min_growth_g": min_growth[1], "min_growth_book": min_growth[2],
            "max_share": max_share[0], "max_share_series": max_share[1], "last": last}


def answer(m):
    b = bounds(m)
    return "growth" if b["min_growth"] > b["max_share"] else ("share" if b["max_share"] > b["min_growth"] else "neither")


def at(m, g):
    return list(m["lattice"][g])


def parity(m):
    """Everything the engine is asked for, as this module computes it."""
    return {"cells": [at(m, g) for g in range(len(m["lattice"]))],
            "split": split(m), "bounds": bounds(m), "answer": answer(m),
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
    var L=m.lattice, last=L.length-1, mg=null, ms=null, g, s, d;
    for(g=0;g<L.length;g++) for(s=0;s<2;s++){ d=L[g][s]-L[g][s+2]; if(mg===null||d<mg[0]) mg=[d,g,s]; }
    for(s=0;s<4;s++){ d=L[last][s]-L[0][s]; if(ms===null||d>ms[0]) ms=[d,s]; }
    return {min_growth:mg[0],min_growth_g:mg[1],min_growth_book:mg[2],max_share:ms[0],max_share_series:ms[1],last:last};
  }
  function answer(m){ var b=bounds(m);
    return b.min_growth>b.max_share?"growth":(b.max_share>b.min_growth?"share":"neither"); }
  function at(m,g){ return m.lattice[g].slice(); }
  function parity(m){ var c=[],g; for(g=0;g<m.lattice.length;g++) c.push(at(m,g));
    return {cells:c,split:split(m),bounds:bounds(m),answer:answer(m),
      above_maintenance:m.price-m.maintenance.cca,below_expansion:m.expansion.cca-m.price}; }
  function money(c){ var s=c<0?"−":"", n=Math.abs(c), d=Math.floor(n/100), r=n%100;
    return s+"$"+String(d).replace(/\B(?=(\d{3})+(?!\d))/g,",")+"."+(r<10?"0":"")+r; }
  var api={cell:cell,split:split,bounds:bounds,answer:answer,at:at,parity:parity,money:money};
  if(typeof module==="object"&&module.exports) module.exports=api;
  root.DeskEngine=api;
})(typeof globalThis!=="undefined"?globalThis:this);"""


UI = r"""(function(){
  var E=window.DeskEngine, el=document.getElementById('desk-model'); if(!E||!el) return;
  var m=JSON.parse(el.textContent), root=document.getElementById('desk');
  var X=JSON.parse(document.getElementById('desk-geo').textContent);
  var r=document.getElementById('desk-g'), now=document.getElementById('desk-now');
  var at=document.getElementById('desk-at'), v=root.querySelectorAll('[data-v]');
  function show(g){
    var c=E.at(m,g), x=X.x0+(X.x1-X.x0)*g/X.last;
    now.setAttribute('x1',x.toFixed(1)); now.setAttribute('x2',x.toFixed(1));
    at.textContent=g+'%';
    for(var i=0;i<v.length;i++) v[i].textContent=E.money(c[+v[i].getAttribute('data-v')]);
    root.classList.toggle('is-moved',g!==m.step);
  }
  r.addEventListener('input',function(){ show(+r.value); });
  var bs=root.querySelectorAll('.desk-pick'), out=document.getElementById('desk-answer');
  var won=E.answer(m), yes=document.getElementById('desk-yes'), no=document.getElementById('desk-no');
  for(var j=0;j<bs.length;j++) bs[j].addEventListener('click',function(){
    for(var k=0;k<bs.length;k++) bs[k].setAttribute('aria-pressed',bs[k]===this?'true':'false');
    var right=this.getAttribute('data-pick')===won;
    yes.hidden=!right; no.hidden=right; out.removeAttribute('data-wait');
    root.classList.toggle('is-wrong',!right);
  });
  show(+r.value);
})();"""


CSS = r"""
/* The desk. No new hue: ink for the record, the accent for the close, and
   the site's danger red only for a pick the record does not support. */
.desk{--tuned:#c0392b}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme="light"])) .desk{--tuned:#e66767}}
:root[data-theme="dark"] .desk{--tuned:#e66767}
.desk-head{padding:2.2rem 0 0}
.desk-kick{margin:0;font-size:var(--meta-size);letter-spacing:var(--meta-track);text-transform:uppercase;
  font-weight:var(--meta-weight);color:var(--ink-3)}
.desk-kick a{color:var(--ink);border-bottom:1px solid var(--rule-strong)}
.desk h1{margin:.35rem 0 0;font-size:clamp(1.5rem,3vw,2.15rem);line-height:1.12;letter-spacing:-.02em;max-width:24ch}
.desk-first{display:grid;gap:1rem 2.75rem;margin-top:1.1rem;min-width:0}
.desk-a,.desk-b{min-width:0}
.desk-count{margin:0;font-size:clamp(3rem,10vw,6rem);line-height:.86;letter-spacing:-.05em;font-weight:640;
  font-variant-numeric:tabular-nums;color:var(--ink)}
.desk-unit,.desk-close{margin:.55rem 0 0;max-width:36rem;line-height:1.45;color:var(--ink)}
.desk-close{color:var(--ink-2);font-size:.95rem}
.desk-plot{min-width:0;margin:0}
.desk-plot svg{display:block;width:100%;height:auto;overflow:visible}
.desk-plot .ax{stroke:var(--rule)}
.desk-plot .ax-base{stroke:var(--ink-3)}
.desk-plot .tk{fill:var(--ink-3);font-size:11px;font-variant-numeric:tabular-nums}
.desk-plot .s{fill:none;stroke:var(--ink);stroke-width:2}
.desk-plot .s2{stroke:var(--ink-2);stroke-width:1.6}
.desk-plot .bk{stroke-dasharray:5 4;stroke-width:1.2}
.desk-plot .lb{fill:var(--ink);font-size:12px;font-weight:600}
.desk-plot .lb2{fill:var(--ink-2)}
.desk-plot .px{stroke:var(--accent);stroke-width:1.5}
.desk-plot .pxl{fill:var(--accent);font-size:12px;font-weight:600}
.desk-plot .pt{fill:var(--ink);stroke:var(--paper);stroke-width:2}
.desk-plot .ptl{fill:var(--ink);font-size:11.5px;font-weight:600}
.desk-plot .now{stroke:var(--ink);stroke-width:1;stroke-dasharray:2 3}
.desk.is-moved .desk-plot .now{stroke-width:1.5;stroke-dasharray:none}
.desk-plot figcaption{margin-top:.4rem;font-size:.82rem;color:var(--ink-3);line-height:1.4}
.desk-ctl{display:none}
.js .desk-ctl{display:grid;gap:.2rem;margin-top:.6rem;font-size:var(--meta-size);letter-spacing:var(--meta-track);
  text-transform:uppercase;font-weight:var(--meta-weight);color:var(--ink-3)}
.desk-ctl input{width:100%;min-height:44px;margin:0;accent-color:var(--accent)}
.desk-read{width:100%;margin-top:.4rem;border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:.92rem}
.desk-read caption{text-align:left;font-size:.82rem;color:var(--ink-3);padding-bottom:.25rem}
.desk-read th,.desk-read td{padding:.32rem .4rem;border-top:1px solid var(--rule);text-align:right}
.desk-read th:first-child{text-align:left;font-weight:600}
.desk-read thead th{font-weight:560;color:var(--ink-3);font-size:.78rem;border-top:0}
.desk-ask{margin-top:1.6rem;padding-top:1rem;border-top:2px solid var(--ink)}
.desk-q{margin:0;font-size:1.12rem;font-weight:600;color:var(--ink)}
.desk-picks{display:flex;flex-wrap:wrap;gap:.6rem;margin-top:.7rem}
.desk-pick{min-height:44px;padding:.5rem .9rem;border:1px solid var(--edge);background:transparent;color:var(--ink);
  font:inherit;font-size:.92rem;text-align:left;cursor:pointer;border-radius:var(--radius)}
.desk-pick[aria-pressed="true"]{border-color:var(--ink);box-shadow:inset 3px 0 0 var(--ink)}
.desk.is-wrong .desk-pick[aria-pressed="true"]{border-color:var(--tuned);box-shadow:inset 3px 0 0 var(--tuned)}
.js .desk-answer[data-wait]{display:none}
.desk-answer{margin:.8rem 0 0;max-width:42rem;line-height:1.5}
.desk-answer b{font-weight:650}
.desk.is-wrong #desk-no{color:var(--tuned)}
.desk-sec{margin-top:2.6rem;max-width:46rem}
.desk-sec h2{margin:0;font-size:1.15rem;letter-spacing:-.01em}
.desk-sec p{margin:.6rem 0 0;line-height:1.55;color:var(--ink-2)}
.desk-bar{display:flex;height:2.1rem;margin-top:1rem;border:1px solid var(--ink)}
.desk-bar span{display:block;height:100%}
.desk-bar .b-g{background:var(--ink)}
.desk-bar .b-s{background:var(--ink-3)}
.desk-bar .b-a{background:var(--accent)}
.desk-key{display:grid;grid-template-columns:auto 1fr auto;gap:.35rem .7rem;margin:.6rem 0 0;padding:0;list-style:none;
  font-size:.92rem;font-variant-numeric:tabular-nums}
.desk-key li{display:contents}
.desk-key i{width:.8rem;height:.8rem;margin-top:.3rem;display:block}
.desk-key b{text-align:right;font-weight:640}
.desk-orders{width:100%;margin-top:1.2rem;border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:.9rem}
.desk-orders caption{text-align:left;font-size:.82rem;color:var(--ink-3);padding-bottom:.25rem}
.desk-orders th,.desk-orders td{padding:.42rem .45rem;border-top:1px solid var(--rule);text-align:right;vertical-align:top}
.desk-orders th[scope=row]{text-align:left;font-weight:600}
.desk-orders thead th{font-weight:560;color:var(--ink-3);font-size:.78rem;border-top:0}
.desk-orders tr.avg th,.desk-orders tr.avg td{border-top:2px solid var(--ink);font-weight:650;color:var(--ink)}
.desk-orders small{display:block;font-size:.76rem;color:var(--ink-3);font-weight:400}
.desk-src{margin-top:2.4rem;font-size:.88rem;color:var(--ink-3);max-width:46rem;line-height:1.5}
@media (min-width:64rem){
  .desk-first{grid-template-columns:minmax(0,.8fr) minmax(0,1.2fr);grid-template-rows:auto 1fr;align-items:start}
  .desk-a{grid-column:1;grid-row:1}
  .desk-b{grid-column:1;grid-row:2}
  .desk-plot{grid-column:2;grid-row:1 / span 2}
}
@media (max-width:40rem){
  .desk-plot .tk{font-size:17px}
  .desk-plot .lb,.desk-plot .pxl,.desk-plot .ptl{font-size:18px}
  /* at this size the label would sit on the 2% line as it rises; lift it clear */
  .desk-plot .ptl.mn{transform:translateY(-12px)}
}
@media (max-width:30rem){
  .desk-orders{font-size:.8rem}
  .desk-orders th,.desk-orders td{padding:.38rem .2rem}
}
@media (max-width:22rem){
  .desk-orders{font-size:.7rem}
  .desk-orders th,.desk-orders td{padding:.34rem .1rem}
  .desk-orders thead th{font-size:.66rem}
}
@media print{.desk-ctl,.desk-picks{display:none}}
"""


# ---------------------------------------------------------------- render --

def esc(s):
    return H.escape(str(s))


def money(c):
    s = "−" if c < 0 else ""
    n = abs(int(c))
    return "%s$%s.%02d" % (s, format(n // 100, ","), n % 100)


def money2(x2):
    """A figure held in half-cents: the half is kept, not rounded."""
    if x2 % 2:
        n = abs(x2)
        return "%s$%s.%02d5" % ("−" if x2 < 0 else "", format(n // 200, ","), (n % 200) // 2)
    return money(x2 // 2)


def plus(c):
    return ("+" if c > 0 else "") + money(c)


def pct(x):
    return "%s%%" % x


def chart(m):
    L = m["lattice"]
    last = len(L) - 1
    lo = min(min(r) for r in L + [[m["price"]]])
    hi = max(max(r) for r in L + [[m["price"], m["expansion"]["cca"]]])
    ylo, yhi = (lo // 2000) * 2000, -(-hi // 2000) * 2000
    W, Hh, x0, x1, t, b = 560, 330, 40, 552, 26, 296

    def X(g):
        return x0 + (x1 - x0) * float(g) / last

    def Y(c):
        return b - (b - t) * float(c - ylo) / (yhi - ylo)

    o = ['<svg viewBox="0 0 %d %d" role="img" aria-labelledby="desk-ct desk-cd">' % (W, Hh),
         '<title id="desk-ct">Four recorded series against the close</title>',
         '<desc id="desk-cd">Value per share at every growth share of capital spending from 0%% to %d%%. '
         'At 3%% terminal growth the estimate runs from %s to %s; at 2%% from %s to %s. '
         'The close of %s is drawn across all four. The expansion reading, %s, and the maintenance reading, %s, are marked.</desc>'
         % (last, money(L[0][0]), money(L[last][0]), money(L[0][2]), money(L[last][2]),
            money(m["price"]), money(m["expansion"]["cca"]), money(m["maintenance"]["cca"]))]
    v = ylo
    while v <= yhi:
        o.append('<line class="ax" x1="%d" x2="%d" y1="%.1f" y2="%.1f"/>' % (x0, x1, Y(v), Y(v)))
        o.append('<text class="tk" x="%d" y="%.1f" text-anchor="end">$%d</text>' % (x0 - 6, Y(v) + 4, v // 100))
        v += 2000
    o.append('<line class="ax-base" x1="%d" x2="%d" y1="%d" y2="%d"/>' % (x0, x1, b, b))
    for g in (0, 25, 50, 75, 100):
        if g <= last:
            o.append('<text class="tk" x="%.1f" y="%d" text-anchor="%s">%d%%</text>'
                     % (X(g), b + 16, "end" if g == last else "middle", g))
    for s, cls in ((0, "s"), (1, "s bk"), (2, "s s2"), (3, "s s2 bk")):
        pts = " ".join("%.1f,%.1f" % (X(g), Y(L[g][s])) for g in range(last + 1))
        o.append('<polyline class="%s" points="%s"/>' % (cls, pts))
    o.append('<text class="lb" x="%d" y="%.1f" text-anchor="end">3%% growth</text>' % (x1, Y(L[last][0]) - 9))
    o.append('<text class="lb lb2" x="%d" y="%.1f" text-anchor="end">2%% growth</text>' % (x1, Y(L[last][2]) - 9))
    yp = Y(m["price"])
    o.append('<line class="px" x1="%d" x2="%d" y1="%.1f" y2="%.1f"/>' % (x0, x1, yp, yp))
    o.append('<text class="pxl" x="%d" y="%.1f" text-anchor="end">close %s</text>' % (x1, yp + 17, money(m["price"])))
    xe, ye = X(Decimal(m["exact"])), Y(m["expansion"]["cca"])
    xm, ym = X(0), Y(m["maintenance"]["cca"])
    o.append('<rect class="pt" x="%.1f" y="%.1f" width="9" height="9"/>' % (xe - 4.5, ye - 4.5))
    o.append('<text class="ptl" x="%.1f" y="%.1f" text-anchor="end">expansion %s</text>' % (xe - 8, ye - 9, money(m["expansion"]["cca"])))
    o.append('<rect class="pt" x="%.1f" y="%.1f" width="9" height="9"/>' % (xm - 4.5, ym - 4.5))
    o.append('<text class="ptl mn" x="%.1f" y="%.1f">maintenance %s</text>' % (xm + 2, ym - 22, money(m["maintenance"]["cca"])))
    xs = X(m["step"])
    o.append('<line class="now" id="desk-now" x1="%.1f" x2="%.1f" y1="%d" y2="%d"/>' % (xs, xs, t, b))
    o.append("</svg>")
    geo = json.dumps({"x0": x0, "x1": x1, "last": last}, separators=(",", ":"))
    return "\n".join(o), geo


def render(m=None):
    m = m or model()
    sp, bd, win = split(m), bounds(m), answer(m)
    if not sp["ties"]:
        raise SystemExit("desk: the two orders of the bridge do not tie to the published difference")
    if win != "growth":
        raise SystemExit("desk: the page's answer is written for terminal growth, and the record now says %s" % win)
    E, M, P, n = m["expansion"], m["maintenance"], m["price"], m["step"]
    svg, geo = chart(m)
    c0 = at(m, n)
    names = ("3% growth, capital cost allowance", "3% growth, book depreciation",
             "2% growth, capital cost allowance", "2% growth, book depreciation")
    total = sp["total"]
    w_g = 100.0 * sp["growth_x2"] / (2 * total)
    w_s = 100.0 * sp["share_x2"] / (2 * total)
    w_a = 100.0 - w_g - w_s
    series = "%s growth, %s" % ("3%" if bd["max_share_series"] < 2 else "2%",
                                "book depreciation" if bd["max_share_series"] % 2 else "capital cost allowance")
    mg_where = "%d%% growth share, %s" % (bd["min_growth_g"], "book depreciation" if bd["min_growth_book"] else "capital cost allowance")
    data = json.dumps(m, separators=(",", ":")).replace("<", "\\u003c")
    n_par = leaves(parity(m))

    body = f"""<main id="main">
<div class="doc">
<article class="desk" id="desk">
<header class="desk-head">
<p class="desk-kick">FP&amp;A · Dollarama Inc., fiscal 2026 · from <a href="canadian-dcf-cca.html">The tax base nobody discloses</a></p>
<h1 id="the-dollarama-desk">The Dollarama desk</h1>
</header>
<div class="desk-first">
<div class="desk-a">
<p class="desk-count">{money(total)}</p>
<p class="desk-unit">between the two published readings of one undisclosed line: {money(E["cca"])} a share if the capital spending builds new stores, {money(M["cca"])} if it only keeps the old ones trading.</p>
</div>
<figure class="desk-plot">
{svg}
<figcaption>Value per share against the growth share of capital spending. Solid lines carry the tax shield on capital cost allowance; dashed lines on book depreciation. Every point is a recorded cell, one per whole growth share.</figcaption>
<label class="desk-ctl" for="desk-g">Growth share of capital spending
<input id="desk-g" type="range" min="0" max="{bd["last"]}" step="1" value="{n}">
</label>
<table class="desk-read">
<caption>Value per share at a growth share of <span id="desk-at">{n}%</span></caption>
<thead><tr><th scope="col">Terminal growth</th><th scope="col">Capital cost allowance</th><th scope="col">Book depreciation</th></tr></thead>
<tbody>
<tr><th scope="row">{pct(E["growth"])}</th><td data-v="0">{money(c0[0])}</td><td data-v="1">{money(c0[1])}</td></tr>
<tr><th scope="row">{pct(M["growth"])}</th><td data-v="2">{money(c0[2])}</td><td data-v="3">{money(c0[3])}</td></tr>
</tbody>
</table>
</figure>
<div class="desk-b">
<p class="desk-close">The shares closed at {money(P)}, {money(E["cca"] - P)} below the first reading and {money(P - M["cca"])} above the second. The readings change two things at once: the growth share of capital spending, {pct(M["share"])} to {pct(m["exact"])}, and terminal growth, {pct(M["growth"])} to {pct(E["growth"])}.</p>
<section class="desk-ask" aria-labelledby="desk-q">
<p class="desk-q" id="desk-q">Which is worth more?</p>
<div class="desk-picks" role="group" aria-labelledby="desk-q">
<button type="button" class="desk-pick" data-pick="share" aria-pressed="false">The growth share of capital spending</button>
<button type="button" class="desk-pick" data-pick="growth" aria-pressed="false">Terminal growth, {pct(M["growth"])} or {pct(E["growth"])}</button>
</div>
<p class="desk-answer" id="desk-answer" aria-live="polite" data-wait><b id="desk-yes" hidden>Right.</b><b id="desk-no" hidden>No.</b> <b>Terminal growth, at every point on the record.</b> Switching it from {pct(M["growth"])} to {pct(E["growth"])} moves the estimate by at least {money(bd["min_growth"])} (at {mg_where}). Moving the growth share all the way from 0% to {bd["last"]}% moves it by at most {money(bd["max_share"])} ({series}).</p>
</section>
</div>
</div>
<script type="application/json" id="desk-geo">{geo}</script>

<section class="desk-sec" aria-labelledby="where-it-goes">
<h2 id="where-it-goes">Where the {money(total)} goes</h2>
<p>Walk from one reading to the other and the answer depends on which lever you move first. The growth share is worth {money(sp["share2"])} at {pct(M["growth"])} growth and {money(sp["share3"])} at {pct(E["growth"])}; terminal growth is worth {money(sp["growth0"])} at a {pct(M["share"])} share and {money(sp["growthN"])} at {pct(n)}. The two orders differ by {money(sp["interaction"])}, the interaction: each lever is worth more when the other is already pulled. Averaging the two orders splits it evenly, so the split below keeps its half-cents.</p>
<div class="desk-bar" aria-hidden="true"><span class="b-g" style="width:{w_g:.3f}%"></span><span class="b-s" style="width:{w_s:.3f}%"></span><span class="b-a" style="width:{w_a:.3f}%"></span></div>
<ul class="desk-key">
<li><i class="b-g" style="background:var(--ink)"></i><span>Terminal growth, {pct(M["growth"])} to {pct(E["growth"])}</span><b>{money2(sp["growth_x2"])}</b></li>
<li><i class="b-s" style="background:var(--ink-3)"></i><span>Growth share, {pct(M["share"])} to {pct(n)}</span><b>{money2(sp["share_x2"])}</b></li>
<li><i class="b-a" style="background:var(--accent)"></i><span>Published case, {pct(m["exact"])} rather than {pct(n)}</span><b>{money(sp["adj"])}</b></li>
<li><i></i><span><b style="text-align:left">Between the readings</b></span><b>{money(total)}</b></li>
</ul>
<table class="desk-orders">
<caption>The bridge in both orders, per share</caption>
<thead><tr><th scope="col">Order</th><th scope="col">Growth share</th><th scope="col">Terminal growth</th><th scope="col">Published case</th><th scope="col">Total</th></tr></thead>
<tbody>
<tr><th scope="row">Share first</th><td>{plus(sp["share2"])}<small>at {pct(M["growth"])}</small></td><td>{plus(sp["growthN"])}<small>at {pct(n)}</small></td><td>{plus(sp["adj"])}</td><td>{money(total)}</td></tr>
<tr><th scope="row">Growth first</th><td>{plus(sp["share3"])}<small>at {pct(E["growth"])}</small></td><td>{plus(sp["growth0"])}<small>at {pct(M["share"])}</small></td><td>{plus(sp["adj"])}</td><td>{money(total)}</td></tr>
<tr class="avg"><th scope="row">Order-independent</th><td>{money2(sp["share_x2"])}</td><td>{money2(sp["growth_x2"])}</td><td>{money(sp["adj"])}</td><td>{money(total)}</td></tr>
</tbody>
</table>
</section>

<section class="desk-sec" aria-labelledby="what-it-cannot-show">
<h2 id="what-it-cannot-show">What it cannot show</h2>
<p>Every value here is a cell the model stored at one discount rate, {pct(m["wacc"])}. The desk recomputes no cash flow. Whether terminal growth still outranks the capital programme at another discount rate is a question this record cannot answer, and the page does not guess.</p>
</section>

<p class="desk-src">Read from <a href="content/valuation-output.json">content/valuation-output.json</a>, which <a href="build/valuation.py">build/valuation.py</a> writes from the audited filing. The script on this page reads the same {bd["last"] + 1} rows; on every build it is run outside the browser against that file, and {n_par} figures must agree to the cent.</p>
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
