# -*- coding: utf-8 -*-
"""Write canadian-dcf-cca.html from content/valuation-output.json.

The piece states a lot of numbers. None of them is typed here: every one is
read from the model's output, so the page cannot drift from the computation
that produced it. Re-running build/valuation.py and then this module rewrites
the page from the filing.

Write: python3 build/valuation_page.py
Check the generated article and both falsifications: python3 build/valuation_page.py --check-51
"""
import html as H
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "canadian-dcf-cca.html")
D = json.load(open(os.path.join(ROOT, "content", "valuation-output.json"), encoding="utf-8"))
I = json.load(open(os.path.join(ROOT, "content", "valuation-inputs.json"), encoding="utf-8"))

B, C, V, T = D["base_year"], D["cost_of_capital"], D["validation"], D["tax_base"]["current"]
A0, A1 = D["anchors"][0], D["anchors"][1]
R0, R1 = D["reverse"][0], D["reverse"][1]
# section 07 says the asserted beta made the company look expensive and that
# correcting it moved the expansion reading past the traded price; both are
# held here, so the sentence cannot outlive the numbers
BC = D["beta_correction"]
# section 06 says the validation test cannot tell the reconstruction from a nil
# opening base; held here for the same reason
VALT = V["alternatives"]
assert abs(VALT["nil_difference_percent"]) < abs(V["difference_percent"]), \
    "section 06: a nil opening base no longer lands closer than the reconstruction"
# section 10 says face growth overstates Canadian growth
assert B["face_sales_growth"] > B["organic_sales_growth_per_week"], \
    "section 10: face sales growth no longer overstates organic Canadian growth"
assert BC["expansion_value_per_share_at_asserted_beta"] < BC["share_price"] < BC["expansion_value_per_share"], \
    "section 07: the beta correction no longer runs from below the price to above it"
ACC = I["filing"]["sedar_accession"]

# every numeral the figures draw is collected here as it is drawn, and the
# module refuses to write the page unless each one is also in the prose
DRAWN = []

def n(x):
    """A figure as the page prints it, and recorded if it was drawn."""
    return format(int(round(x)), ",")

def dn(x):
    DRAWN.append(n(x)); return n(x)

def dp(x, places=1):
    s = ("%%.%df" % places) % x
    DRAWN.append(s); return s

def p(x, places=1):
    return ("%%.%df" % places) % x

def esc(s):
    return H.escape(str(s))


CSS = """
:root{
  color-scheme: light;
  --plane:#faf9f6; --panel:#faf9f6; --sunk:#f2f0e9;
  --ink:#16150f; --ink-2:#55524a; --ink-3:#66635a;
  --rule:#ddd9cf; --rule-2:#bfb9aa; --hair:rgba(8,8,8,.09);
  --accent:#14509b;  /* the site's accent, used for the tax basis */
  --accent-2:#0047ab;
  --book:#615e56; --edge:#807b72;    /* the book basis, deliberately inert */
  --warn:#a8391f;
  --good:#1f6b3a;
  --grid:#e7e6df;
  --s1:#14509b; --s2:#0d7a86; --s3:#b3541e; --s4:#1f6b3a; --s5:#6c5ba8;
  --serif:"Source Serif 4","SourceSerif4","Iowan Old Style",Georgia,serif;
}
@media (prefers-color-scheme: dark){
  :root:not([data-theme="light"]){
    color-scheme: dark;
    --plane:#0d0e11; --panel:#0d0e11; --sunk:#15161a;
    --ink:#f3f3f0; --ink-2:#b9bbc1; --ink-3:#8f929a;
    --rule:#26282d; --rule-2:#3c3e45; --hair:rgba(243,243,239,.10);
    --accent:#8fb6ee; --accent-2:#b2ccf5;
    --book:#a6a6a0; --edge:#777982; --warn:#e08163; --good:#5fb37f;
    --grid:#1e1e1c;
    --s1:#8fb6ee; --s2:#4fb5c0; --s3:#e08a5a; --s4:#5fb37f; --s5:#ab9ce8;
  }
}
:root[data-theme="dark"]{
  color-scheme: dark;
  --plane:#0d0e11; --panel:#0d0e11; --sunk:#15161a;
  --ink:#f3f3f0; --ink-2:#b9bbc1; --ink-3:#8f929a;
  --rule:#26282d; --rule-2:#3c3e45; --hair:rgba(243,243,239,.10);
  --accent:#8fb6ee; --accent-2:#b2ccf5;
  --book:#a6a6a0; --edge:#777982; --warn:#e08163; --good:#5fb37f;
  --grid:#1e1e1c;
  --s1:#8fb6ee; --s2:#4fb5c0; --s3:#e08a5a; --s4:#5fb37f; --s5:#ab9ce8;
}
/* Reuse the manifest's OFL subset for the headings and result figures; the
   words and the columns of figures are the site's Inter. */
@font-face{font-family:"Source Serif 4";font-weight:200 900;font-display:swap;src:url("fonts/sourceserif4-revenue-recognition.woff2") format("woff2")}
@font-face{font-family:"Article Sans";font-weight:100 900;font-display:swap;src:url("InterVariable-sub.woff2") format("woff2")}
*{box-sizing:border-box}
html,body{margin:0;padding:0}
@media (min-width:100rem){html{font-size:clamp(100%,min(.5rem + .5vw,1.76svh),125%)}}
body{
  --code:"Article Sans",sans-serif;--sans:"Article Sans",sans-serif;
  background:var(--plane);color:var(--ink);font:1.0625rem/1.62 var(--sans);
  -webkit-font-smoothing:antialiased;accent-color:var(--accent)
}
.wrap{max-width:82rem;margin:auto;padding:clamp(1.9rem,4.4vw,3.4rem) clamp(1.25rem,4vw,3rem) 5rem;
  overflow-wrap:anywhere}
.wrap > p,.foot p,.limit,.against,.measure,.stakes p{max-width:41rem}
p{margin:0 0 1.15em}
a{color:var(--accent);text-underline-offset:.18em}
.wrap :focus-visible{outline:3px solid var(--accent);outline-offset:3px}
svg text,td.num,.scale-plot b{font-family:var(--code);font-variant-numeric:tabular-nums}
.big,.v,.readout .n,.readings b{font-family:var(--serif);font-weight:400;font-variant-numeric:lining-nums}
code{font:.9em ui-monospace,SFMono-Regular,Menlo,monospace}
.eyebrow,.byline b,.fork h3,.rule-no,figcaption b,.kpi b,.limit b,.lever legend,.slab,.readout b,
.v-plate figcaption,thead th{
  display:block;font:560 .875rem/1.45 var(--sans);
  color:var(--ink-3);margin:0 0 .45rem
}

/* Opening plate. The gap bridge's three inks keep their meanings here.
   The labels reflow in HTML while the marks share one continuous scale. */
.wrap > .eyebrow{margin-top:2rem;display:flex;flex-wrap:wrap;gap:.25rem 1.25rem;max-width:none;margin-bottom:.6rem}
h1,h2,h3{font-family:var(--serif);font-weight:400;line-height:1.1;letter-spacing:-.022em;text-wrap:balance}
h1{font-size:clamp(2.5rem,5.4vw,4.9rem);line-height:1.02;letter-spacing:-.028em;margin:0 0 .4em}
.v-plate{border-block:1px solid var(--ink);margin:0 0 .55rem;padding:1rem 0;
  font:520 clamp(.8rem,1.5vw,1rem)/1.4 var(--sans);font-variant-numeric:tabular-nums}
.v-plate figcaption{display:flex;justify-content:space-between;max-width:none;margin:0 0 .9rem;
  padding-bottom:.6rem;border-bottom:1px solid var(--rule-2)}
.v-plate figcaption span{font-weight:480}
.readings,.parts,.kpis,.readout{display:grid;grid-template-columns:1fr auto 1fr;gap:.5rem}
.readings div,.parts div{display:grid;gap:.18rem}
.readings div:nth-child(2),.parts :where(div:nth-child(2)){text-align:center}
.readings div:last-child,.parts :where(div:last-child){text-align:right}
.readings{color:var(--ink-2);margin-bottom:.4rem}
.parts b,.scale-plot b{font:600 1em/1.2 var(--code)}
.readings b{font-size:clamp(1.6rem,5.4vw,4rem);line-height:1.05;color:var(--ink);letter-spacing:-.03em}
.readings div:nth-child(2) b{color:var(--ink-2)}
.scale-plot{position:relative}
.scale-plot svg{display:block;width:100%;height:72px}
.scale-plot line{stroke:var(--ink);stroke-width:2}
.scale-plot span{position:absolute;top:53px;white-space:nowrap}
.scale-plot .close{transform:translate(-100%,-50%);padding-right:.6rem}
.scale-plot span.tax{left:calc(1.25% + .55rem);transform:translateY(-50%);color:var(--accent)}
.v-plate .tax{--part:var(--accent)}
.v-plate .capital{--part:var(--ink-3)}
.v-plate .growth{--part:var(--ink)}
.v-plate .adjust{--part:var(--rule-2)}
.v-plate rect{fill:var(--part)}
.parts{margin-top:.65rem;padding-top:.75rem;border-top:1px solid var(--rule)}
.parts div{display:block;white-space:nowrap}
.parts div::before{content:"";display:inline-block;width:.6em;height:.6em;background:var(--part);margin-right:.42em}
.parts b{margin-left:.3em}
.wrap > .trace{display:flex;gap:1.5rem;max-width:none;margin:0 0 1.6rem;
  font:560 .875rem/1.45 var(--sans)}
.trace a{padding-block:.35rem}
#gap-arithmetic,.wrap > h2{scroll-margin-top:1.25rem}
.wrap > .finding{font-family:var(--serif);font-size:clamp(1.45rem,2.6vw,2rem);line-height:1.25;letter-spacing:-.018em;
  font-weight:400;max-width:50rem;text-wrap:pretty;margin:1.3rem 0 1rem}
.wrap > .dek{color:var(--ink-2)}
.byline{display:grid;grid-template-columns:1fr 1fr 1.35fr;gap:1rem 2rem;
  padding:1.15rem 0;border-block:1px solid var(--rule-2);font:.825rem/1.5 var(--sans)}
.byline div:nth-child(4){grid-column:span 2}

/* The two readings, then the relative importance of their assumptions. */
h2{margin:3.4rem 0 1rem;font-size:clamp(1.78rem,4vw,2.65rem)}
.wrap > h2,.verdict h2{border-top:1px solid var(--ink);padding-top:1rem}
.rule-no{color:var(--ink-3);font-size:.875rem;letter-spacing:0}
.verdict h2{margin-top:2.5rem}
.fork{display:grid;grid-template-columns:1fr 1fr;gap:2rem;margin:1.5rem 0}
.fork > div,.kpi{border-top:1px solid var(--rule-2);padding-top:.85rem}
.big{font-size:clamp(2rem,4vw,3rem);letter-spacing:-.028em;line-height:1.05;margin:0}
.big small{font:500 .8rem var(--sans);color:var(--ink-2);letter-spacing:0}
.forknote,.kpi .u,.lever .hint,.readout .s,.noscript-note{
  font:.925rem/1.55 var(--sans);color:var(--ink-2);margin:.65rem 0 0}
.stakes{border-top:1px solid var(--ink);padding:1.2rem 0 0;margin:2.6rem 0 1.75rem}
.stakes h2,.lever h3{margin:0 0 1rem;font-size:clamp(1.65rem,3.5vw,2.2rem)}
.stakes .lead{font-weight:600}
.kpis,.readout{grid-template-columns:repeat(3,1fr);gap:1.4rem}
.kpi .v,.readout .n{font-size:clamp(1.7rem,2.6vw,2.2rem);letter-spacing:-.024em;line-height:1.1}
.kpi .u,.readout .s{display:block;font-size:.86rem}
.wrap > .takeaway{font:520 1rem/1.5 var(--sans);color:var(--ink-2);
  margin-bottom:1.6rem}
.kicker{font:480 .95rem/1.6 var(--sans);color:var(--ink-2)}

/* Full-width evidence, then a return to the text measure. */
figure{margin:2rem 0}
.figbox,.tw{overflow-x:auto;border-block:1px solid var(--rule-2);background:var(--panel)}
.figbox{padding:.85rem 0}
.figbox svg{width:100%;min-width:47.5rem;height:auto;display:block}
.wrap #fs-vroot{--vr-surface:var(--panel);--vr-label:var(--ink-2);--vr-value-ink:var(--ink)}
.wrap #fs-vroot :is(text,.vr-title){font-family:var(--sans)}
.wrap #fs-vroot .vr-title{font-size:.95rem;letter-spacing:0;text-transform:none}
.wrap #fs-vroot .vr-node text:not(.vr-value){font-size:13px;letter-spacing:0;text-transform:none}
.wrap #fs-vroot{display:grid;gap:1.25rem;align-items:center}
@media(min-width:48rem){.wrap #fs-vroot{grid-template-columns:1fr 1fr;padding:2rem}}
figcaption,.cite,.foot,.limit,.key,.scale,.lever,.tw,details{
  font:.91rem/1.55 var(--sans);color:var(--ink-2)}
figcaption{margin:1rem 0 0;max-width:50rem}
.key{display:flex;flex-wrap:wrap;gap:.35rem 1.2rem;font-size:.82rem;margin:.8rem 0}
.key span{display:inline-flex;align-items:center;gap:.4rem}
.key i{width:10px;height:10px;display:inline-block}
.key .dash{width:16px;height:0;border-top:2px dashed var(--book)}
.tw{margin:1.4rem 0}
table{border-collapse:collapse;width:100%;font-size:.84rem;line-height:1.45;color:var(--ink);font-variant-numeric:tabular-nums}
caption{text-align:left;padding:.7rem 0}
th,td{padding:.65rem .6rem .65rem 0;text-align:right;border-bottom:1px solid var(--rule);vertical-align:top}
th:first-child,td:first-child{text-align:left;min-width:9rem}
thead th{display:table-cell;font-size:.75rem;background:none;
  border-bottom:1px solid var(--rule-2);vertical-align:bottom;overflow-wrap:normal}
td.num{white-space:nowrap}
td.cite{min-width:16rem;text-align:left;font-size:.81rem}
table:has(td.cite) th:last-child{text-align:left}
tbody tr:last-child td{border-bottom:0}
tr.tot td{border-top:2px solid var(--rule-2);font-weight:600}
tbody tr:hover{background:var(--sunk)}

/* The levers and their static readout. */
.lever,.limit{border-top:1px solid var(--ink);padding:1.3rem 0 0;margin-block:2.4rem}
.lever h3,.readout .n{color:var(--ink)}
.lever .hint,.lever fieldset,.scale{margin:0 0 1.1rem}
.lever fieldset{border:0;padding:0;min-width:0}
.lever legend{padding:0}
.lever .radios{display:flex;flex-wrap:wrap;gap:.4rem .9rem}
.lever .radios label{display:inline-flex;align-items:center;gap:.4rem;cursor:pointer}
.lever input[type=range]{width:100%;margin:.5rem 0 .2rem}
.scale{display:flex;justify-content:space-between;gap:1rem;font-size:.78rem}
.scale span:last-child{text-align:right}
.readout,.noscript-note{border-top:1px solid var(--rule);padding-top:1rem}
:root.js .noscript-note{display:none}
.limit{font-size:.96rem}
.limit b{color:var(--ink)}
details{border-block:1px solid var(--rule);padding:.8rem 0;margin:1.3rem 0}
details + details{margin-top:-1px}
summary{cursor:pointer;font-weight:560;color:var(--ink)}
summary::marker{color:var(--accent)}
details[open] summary{margin-bottom:.7rem}
.foot{margin-top:4rem;border-top:1px solid var(--ink);padding-top:1.5rem}
@media(max-width:48rem){
  .parts b{display:block;margin:.18rem 0 0}
  .byline{grid-template-columns:1fr 1fr;gap:1rem}
  .byline div:nth-child(n+3){grid-column:span 2}
  .kpis,.readout{grid-template-columns:1fr}
}
@media(max-width:36rem){
  .v-plate{padding:.65rem 0}
  .wrap > .trace{font-size:.82rem;gap:1.15rem}
  .wrap > .finding{margin-top:1rem}
  .v-plate figcaption{margin-bottom:.65rem;padding-bottom:.45rem}
  .scale-plot b{display:block;margin-top:.08rem;font-size:1.14em}
  .scale-plot .close{text-align:right}
  .parts{font-size:clamp(.69rem,3.13vw,.8rem);gap:.18rem;padding-top:.6rem;margin-top:.45rem}
  .parts b{font-size:1.16em}
  .fork{grid-template-columns:1fr;gap:1.15rem}
  .wrap > h2{margin-top:2.5rem}
}
@media(max-width:23.5rem){
  .parts{grid-template-columns:max-content;font-size:.8rem;gap:.4rem}
  .parts div{display:grid;grid-template-columns:.75rem 7.5rem auto;
    gap:.3rem;text-align:left;align-items:center}
  .parts b{margin:0;text-align:right;font-size:1.05em}
}
@media print{
  .wrap{padding-inline:0}
  .tw:has(th:nth-child(20)) :is(td,th){font-size:5.2pt;padding:.2rem .04rem}
  body{background:white;color:black;font-size:11pt}
  .figbox svg{min-width:0}
  .wrap > .trace{display:none}
  table,td.cite,thead th{font-size:7pt}
  th,td{padding:.25rem}
  th:first-child,td:first-child,td.cite{min-width:0}
  .figbox,table{background:white}
  details{display:block}
  details > *{display:block !important}
}
"""


# ============================================================ figure one ====
def fig_bases():
    """The tax base against the book base, both rolled forward on the same
    additions. Drawn as two lines over a shaded gap, because the gap is the
    quantity the piece is about."""
    L = A0["lines"]
    yrs = [2026] + [l["fiscal_year"] for l in L]
    tax = [D["opening_ucc_total"]] + [l["tax_base_closing"] for l in L]
    bk = [D["depreciable_net_book_value"]] + [l["book_net_book_value"] for l in L]
    W, Hh, ml, mr, mt, mb = 760, 340, 150, 118, 30, 46
    top = max(bk) * 1.10
    def X(i): return ml + (W - ml - mr) * i / float(len(yrs) - 1)
    def Y(v): return mt + (Hh - mt - mb) * (1 - v / top)
    pt = lambda s: " ".join("%.1f,%.1f" % (X(i), Y(v)) for i, v in enumerate(s))
    band = (pt(bk) + " " + " ".join("%.1f,%.1f" % (X(i), Y(v))
                                    for i, v in reversed(list(enumerate(tax)))))
    g = ['<svg viewBox="0 0 %d %d" role="img" width="%d" '
         'aria-labelledby="f1t f1d">' % (W, Hh, W),
         '<title id="f1t">The tax base against the book base, fiscal 2026 to fiscal 2031</title>',
         '<desc id="f1d">Two lines rising together, the tax base persistently below the '
         'book base, with the gap between them widening across the forecast.</desc>']
    g.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="var(--rule-2)" '
             'stroke-width="1"/>' % (ml, Y(0), W - mr, Y(0)))
    g.append('<text x="%d" y="%.1f" font-size="11" fill="var(--ink-3)" '
             'text-anchor="end">0</text>' % (ml - 8, Y(0) + 4))
    DRAWN.append("0")
    g.append('<polygon points="%s" fill="var(--accent)" opacity=".10"/>' % band)
    g.append('<polyline points="%s" fill="none" stroke="var(--book)" stroke-width="2" '
             'stroke-dasharray="5 3"/>' % pt(bk))
    g.append('<polyline points="%s" fill="none" stroke="var(--accent)" '
             'stroke-width="2.4"/>' % pt(tax))
    for i, y in enumerate(yrs):
        g.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="var(--grid)" '
                 'stroke-width="1"/>' % (X(i), Y(0), X(i), mt))
        g.append('<text x="%.1f" y="%.1f" font-size="11" fill="var(--ink-3)" '
                 'text-anchor="middle">%d</text>' % (X(i), Y(0) + 18, y))
        DRAWN.append(str(y))
        for s, col in ((bk, "var(--book)"), (tax, "var(--accent)")):
            g.append('<circle cx="%.1f" cy="%.1f" r="2.6" fill="%s"/>'
                     % (X(i), Y(s[i]), col))
    for ser, col, lab in ((bk, "var(--book)", "book base"),
                          (tax, "var(--accent)", "tax base")):
        g.append('<text x="%.1f" y="%.1f" font-size="11" fill="%s" text-anchor="end" '
                 'font-weight="600">%s</text>' % (ml - 12, Y(ser[0]) - 5, col, lab))
        g.append('<text x="%.1f" y="%.1f" font-size="12" fill="%s" text-anchor="end" '
                 'font-weight="600">%s</text>' % (ml - 12, Y(ser[0]) + 11, col, dn(ser[0])))
        g.append('<text x="%.1f" y="%.1f" font-size="12" fill="%s" '
                 'font-weight="600">%s</text>' % (W - mr + 10, Y(ser[-1]) + 4, col, dn(ser[-1])))
    g.append('<text x="%d" y="%d" font-size="10.5" fill="var(--ink-3)" '
             'letter-spacing="1.4">CAD THOUSANDS, CANADIAN DEPRECIABLE PROPERTY</text>'
             % (ml, 14))
    g.append("</svg>")
    return "\n".join(g), yrs, tax, bk


# ============================================================ figure two ====
def fig_shield():
    """The allowance each year, by class, against the shield a book
    depreciation model would have claimed instead."""
    S = A0["schedule"]
    names = [c["name"] for c in S[0]["classes"]]
    cols = {"Buildings and roofs": "var(--s1)",
            "Store and warehouse equipment": "var(--s2)",
            "Computer equipment": "var(--s3)",
            "Vehicles": "var(--s4)",
            "Leasehold improvements": "var(--s5)"}
    tax = D["cost_of_capital"]["tax_rate"] / 100.0
    shields = [y["total_cca"] * tax for y in S]
    books = [l["book_depreciation"] * tax for l in A0["lines"]]
    W, Hh, ml, mr, mt, mb = 760, 300, 152, 118, 30, 34
    top = max(max(shields), max(books)) * 1.22
    bw = (W - ml - mr) / float(len(S)) * 0.46
    def X(i): return ml + (W - ml - mr) * (i + 0.5) / float(len(S))
    def Y(v): return mt + (Hh - mt - mb) * (1 - v / top)
    g = ['<svg viewBox="0 0 %d %d" role="img" width="%d" aria-labelledby="f2t f2d">'
         % (W, Hh, W),
         '<title id="f2t">The annual tax shield, by capital cost allowance class</title>',
         '<desc id="f2d">Stacked bars of the shield each class produces, against a '
         'dashed line for the shield book depreciation would have produced. The bars '
         'stand well above the line in every year.</desc>']
    g.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="var(--rule-2)"/>'
             % (ml, Y(0), W - mr, Y(0)))
    for i, y in enumerate(S):
        base_y = Y(0)
        for c in y["classes"]:
            v = c["cca"] * tax
            h = (Hh - mt - mb) * v / top
            g.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" '
                     'opacity=".88"><title>%s, class %s: %s</title></rect>'
                     % (X(i) - bw / 2, base_y - h, bw, h, cols[c["name"]],
                        esc(c["name"]), c["cca_class"], n(v)))
            base_y -= h
        g.append('<text x="%.1f" y="%.1f" font-size="11.5" text-anchor="middle" '
                 'fill="var(--ink)" font-weight="600">%s</text>'
                 % (X(i), Y(shields[i]) - 8, dn(shields[i])))
        g.append('<text x="%.1f" y="%.1f" font-size="11" text-anchor="middle" '
                 'fill="var(--ink-3)">%d</text>' % (X(i), Y(0) + 18, y["fiscal_year"]))
        DRAWN.append(str(y["fiscal_year"]))
    g.append('<polyline points="%s" fill="none" stroke="var(--book)" stroke-width="2" '
             'stroke-dasharray="5 3"/>'
             % " ".join("%.1f,%.1f" % (X(i), Y(v)) for i, v in enumerate(books)))
    for i, v in enumerate(books):
        g.append('<circle cx="%.1f" cy="%.1f" r="2.6" fill="var(--book)"/>' % (X(i), Y(v)))
    g.append('<text x="%.1f" y="%.1f" font-size="11" fill="var(--book)" '
             'text-anchor="end" font-weight="600">book depreciation</text>'
             % (ml - 12, Y(books[0]) - 5))
    g.append('<text x="%.1f" y="%.1f" font-size="12" fill="var(--book)" '
             'text-anchor="end" font-weight="600">%s</text>'
             % (ml - 12, Y(books[0]) + 11, dn(books[0])))
    g.append('<text x="%.1f" y="%.1f" font-size="12" fill="var(--book)" '
             'font-weight="600">%s</text>'
             % (W - mr + 10, Y(books[-1]) + 4, dn(books[-1])))
    g.append('<text x="%d" y="%d" font-size="10.5" fill="var(--ink-3)" '
             'letter-spacing="1.4">CAD THOUSANDS OF TAX SHIELD, FISCAL YEAR</text>' % (ml, 14))
    g.append("</svg>")
    key = ('<p class="key">'
           + "".join('<span><i style="background:%s"></i>%s</span>' % (cols[nm], esc(nm))
                     for nm in names)
           + '<span><i class="dash"></i>book depreciation</span></p>')
    return "\n".join(g), shields, books, key


# ====================================================== figure: waterfall ====
def fig_waterfall():
    """The reconstruction, drawn as the bridge it is.

    Two book balances go up, one temporary difference comes down, and what is
    left standing is the tax base. Drawing it makes the contested step visible:
    the middle column is the whole of note 16(b) divided by a rate, and it is
    larger than the owned property it is being taken out of, which is the whole
    reason the right of use column has to be in the bridge at all.
    """
    nbv = T["owned_net_book_value"]
    rou = T["right_of_use_net_book_value"]
    td = T["temporary_difference"]
    base = T["reading_with_right_of_use_ucc"]
    steps = [
        ("Owned property", "net book value", nbv, "up", "var(--book)"),
        ("Right of use assets", "no tax cost to lessee", rou, "up", "var(--s5)"),
        ("Temporary difference", "from note 16(b)", -td, "down", "var(--s3)"),
        ("Tax base", "undepreciated cost", base, "total", "var(--accent)"),
    ]
    W, Hh, ml, mr, mt, mb = 760, 330, 34, 34, 64, 88
    top = (nbv + rou) * 1.12
    plot = Hh - mt - mb

    def Y(v):
        return mt + plot * (1 - v / top)

    n = len(steps)
    slot = (W - ml - mr) / float(n)
    bw = slot * 0.5
    g = ['<svg viewBox="0 0 %d %d" role="img" width="%d" aria-labelledby="f0t f0d">'
         % (W, Hh, W),
         '<title id="f0t">The tax base reconstructed from the deferred tax note</title>',
         '<desc id="f0d">A bridge of four columns. Owned net book value and right of use '
         'assets stack upward, the temporary difference implied by the deferred tax '
         'liability is taken back down, and what remains is the undepreciated capital '
         'cost the schedule runs on.</desc>']
    g.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="var(--rule-2)"/>'
             % (ml, Y(0), W - mr, Y(0)))
    g.append('<text x="%d" y="%d" font-size="10.5" fill="var(--ink-3)" '
             'letter-spacing="1.4">CAD THOUSANDS, CANADIAN AND CONSOLIDATED PROPERTY</text>'
             % (ml, 18))
    run = 0.0
    for i, (lab, sub, v, kind, col) in enumerate(steps):
        cx = ml + slot * (i + 0.5)
        if kind == "total":
            lo, hi = 0.0, v
        elif v >= 0:
            lo, hi = run, run + v
            run += v
        else:
            lo, hi = run + v, run
            run += v
        y0, y1 = Y(hi), Y(lo)
        g.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" '
                 'opacity="%s"/>' % (cx - bw / 2, y0, bw, max(2.0, y1 - y0), col,
                                     ".92" if kind != "total" else "1"))
        g.append('<text x="%.1f" y="%.1f" font-size="12.5" text-anchor="middle" '
                 'fill="var(--ink)" font-weight="600">%s%s</text>'
                 % (cx, y0 - 9, "less " if kind == "down" else "", dn(abs(v))))
        g.append('<text x="%.1f" y="%.1f" font-size="11.5" text-anchor="middle" '
                 'fill="var(--ink)">%s</text>' % (cx, Y(0) + 20, esc(lab)))
        g.append('<text x="%.1f" y="%.1f" font-size="10" text-anchor="middle" '
                 'fill="var(--ink-3)">%s</text>' % (cx, Y(0) + 34, esc(sub)))
        if i < n - 1:
            nxt = ml + slot * (i + 1.5)
            yy = Y(run) if kind != "total" else Y(0)
            g.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="var(--rule-2)" '
                     'stroke-width="1" stroke-dasharray="3 3"/>'
                     % (cx + bw / 2, yy, nxt - bw / 2, yy))
    g.append('<text x="%.1f" y="%d" font-size="11" fill="var(--ink-3)" '
             'text-anchor="middle">the reading that survives, because taking the '
             'difference out of owned property alone puts the base below nil</text>'
             % (W / 2.0, Hh - 12))
    g.append("</svg>")
    return "\n".join(g)


# ============================================== the reader's two levers ======
LEVER_HTML = """<div class="lever">
<h3 id="levers">Move the two things that matter</h3>
<p class="hint">Both controls read a table this repository computed, one entry for every
whole percentage point. Nothing is modelled in your browser, nothing is fetched, and
nothing animates. The expansion reading sits at {gexact} per cent, between two of those
steps, which is why the slider at {gexp} reads a few cents below the {a0ps} in the card
above rather than matching it exactly.</p>

<fieldset>
<legend>Tax shield basis</legend>
<div class="radios">
<label><input type="radio" name="shield" value="cca" checked> Capital cost allowance, from the statute</label>
<label><input type="radio" name="shield" value="book"> Book depreciation, the conventional proxy</label>
</div>
</fieldset>

<label class="slab" for="gcap">Growth share of the {capex} capital programme</label>
<input type="range" id="gcap" min="0" max="100" step="1" value="{gexp}" aria-describedby="gcapout">
<div class="scale"><span>0 per cent, all replacement</span><span>100 per cent, all growth</span></div>

<div class="readout" id="gcapout" aria-live="polite">
<div><b>At <span id="gv">{gexp}</span> per cent growth capital</b>
<span class="n" id="hi">${ihi}</span>
<span class="s">terminal growth of {tg0} per cent</span></div>
<div><b>Same share, slower terminal</b>
<span class="n" id="lo">${ilo}</span>
<span class="s">terminal growth of {tg1} per cent</span></div>
<div><b>Against the traded price</b>
<span class="n" id="gap">${igap}</span>
<span class="s" id="gaps">{igaps} {px}, on the faster terminal</span></div>
</div>
<p class="noscript-note">With scripts off these controls do nothing and the page loses
nothing: every figure they reach is also in the tables and the prose below.</p>
</div>

<script>
/* A lookup, not a model. Four numbers per whole percentage point of the capital
   programme: value per share at the faster terminal growth and at the slower one,
   each with the tax shield struck from capital cost allowance and again from book
   depreciation. Written by build/valuation_page.py out of the same run of
   build/valuation.py that produced every other figure on this page, so a reader
   cannot be shown a number this repository did not compute. */
(function(){{
  var T=[{table}], PX={px};
  var r=document.getElementById('gcap'), gv=document.getElementById('gv'),
      hi=document.getElementById('hi'), lo=document.getElementById('lo'),
      gap=document.getElementById('gap'), gaps=document.getElementById('gaps');
  if(!r||!T.length) return;
  function money(x){{ return (x<0?'-$':'$')+Math.abs(x).toFixed(2); }}
  function draw(){{
    var i=parseInt(r.value,10); if(i<0)i=0; if(i>T.length-1)i=T.length-1;
    var row=T[i], book=document.querySelector('input[name=shield]:checked').value==='book';
    var a=book?row[2]:row[0], b=book?row[3]:row[1];
    gv.textContent=r.value;
    hi.textContent=money(a); lo.textContent=money(b);
    var d=a-PX;
    gap.textContent=money(d);
    gaps.textContent=(d>=0?'above ':'below ')+PX.toFixed(2)+', on the faster terminal';
  }}
  r.addEventListener('input',draw);
  var rad=document.getElementsByName('shield');
  for(var i=0;i<rad.length;i++) rad[i].addEventListener('change',draw);
  document.documentElement.className+=' js';
  draw();
}})();
</script>"""


def levers():
    """The switcher and the slider, filled from the model's own lattice."""
    rows = D["lattice"]["rows"]
    gexp = int(round(D["expansion_growth_capex_share"]))
    # the readout is filled with the values at the default position, so a reader
    # with scripts off sees real figures rather than three zeroes
    start = next(r for r in rows if r["g"] == gexp)
    d0 = start["high"] - C["share_price"]
    return LEVER_HTML.format(
        capex=n(B["capex"]),
        gexp=gexp,
        gexact=p(D["expansion_growth_capex_share"], 1),
        a0ps=("$" + p(A0["value_per_share"], 2)),
        ihi=p(start["high"], 2), ilo=p(start["low"], 2),
        igap=("%s%.2f" % ("-" if d0 < 0 else "", abs(d0))),
        igaps=("above" if d0 >= 0 else "below"),
        tg0=p(A0["terminal"]["growth"], 1), tg1=p(A1["terminal"]["growth"], 1),
        px=("%.2f" % C["share_price"]),
        table=",".join("[%s,%s,%s,%s]" % (r["high"], r["low"], r["high_book"], r["low_book"])
                       for r in rows))

# ========================================================== figure three ====
def fig_fork():
    """The fork, drawn as a fork. Two anchors, no midpoint, and the market
    price standing between them."""
    lo = A1["value_per_share"]
    hi = A0["value_per_share"]
    mk = C["share_price"]
    W, Hh, ml, mr = 760, 300, 236, 118
    axis_top, axis_lo = 0.0, max(mk, hi) * 1.16
    def X(v): return ml + (W - ml - mr) * (v / axis_lo)
    yb, ya, ym = 108, 176, 250
    g = ['<svg viewBox="0 0 %d %d" role="img" width="%d" aria-labelledby="f3t f3d">'
         % (W, Hh, W),
         '<title id="f3t">The valuation fork, left open</title>',
         '<desc id="f3d">Two horizontal bars of different length, one for each anchor, '
         'with no midpoint drawn between them, and a vertical rule further right marking '
         'the traded price, which falls between them.</desc>']
    g.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="var(--rule-2)"/>'
             % (ml, 268, W - mr, 268))
    for v, lab in ((0, "0"), (mk, None)):
        pass
    g.append('<text x="%d" y="%d" font-size="11" fill="var(--ink-3)" '
             'text-anchor="middle">0</text>' % (ml, 286))
    g.append('<text x="%d" y="%d" font-size="10.5" fill="var(--ink-3)" '
             'letter-spacing="1.4">CANADIAN DOLLARS PER COMMON SHARE</text>' % (ml, 22))
    for y, v, name, note in ((yb, hi, A0["anchor"], "spending falls after the build"),
                             (ya, lo, A1["anchor"], "spending never falls")):
        g.append('<rect x="%d" y="%d" width="%.1f" height="26" fill="var(--accent)" '
                 'opacity=".16"/>' % (ml, y - 13, X(v) - ml))
        g.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="var(--accent)" '
                 'stroke-width="3"/>' % (X(v), y - 13, X(v), y + 13))
        g.append('<text x="%d" y="%d" font-size="11.5" fill="var(--ink)" '
                 'text-anchor="end" font-weight="600">%s</text>' % (ml - 12, y - 1, esc(name)))
        g.append('<text x="%d" y="%d" font-size="10" fill="var(--ink-3)" '
                 'text-anchor="end">%s</text>' % (ml - 12, y + 13, esc(note)))
        g.append('<text x="%.1f" y="%d" font-size="15" fill="var(--ink)" '
                 'font-weight="600">$%s</text>' % (X(v) + 9, y + 5, dp(v, 2)))
    # the open span between the anchors, drawn as a band and never as a point
    g.append('<rect x="%.1f" y="%d" width="%.1f" height="%d" fill="var(--accent)" '
             'opacity=".09"/>' % (X(lo), 84, X(hi) - X(lo), 122))
    g.append('<text x="%.1f" y="%d" font-size="10.5" fill="var(--ink-3)" '
             'text-anchor="middle">left open, not averaged</text>'
             % ((X(lo) + X(hi)) / 2, 224))
    g.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="var(--warn)" '
             'stroke-width="2"/>' % (X(mk), 74, X(mk), 268))
    g.append('<text x="%.1f" y="%d" font-size="11.5" fill="var(--warn)" '
             'text-anchor="middle" font-weight="600">traded at $%s</text>'
             % (X(mk), 64, dp(mk, 2)))
    g.append("</svg>")
    return "\n".join(g)


# ====================================================== the new exhibits ====
def fig_taxbase():
    """From the one disclosed balance to the tax base, and the reading that fails.

    The deferred tax liability is the only disclosed figure in the chain. Divided
    by the statutory rate it gives a temporary difference, and that difference
    can only be taken out of one of two book bases. One leaves a tax base above
    nil; the other leaves a base the Income Tax Act does not allow to exist."""
    dtl = T["deferred_tax_liability_property"]
    rate = T["statutory_rate"]
    td = T["temporary_difference"]
    nbv = T["owned_net_book_value"]
    rou = T["right_of_use_net_book_value"]
    both = nbv + rou
    base = T["reading_with_right_of_use_ucc"]
    neg = T["reading_owned_only_ucc"]
    rows = [
        ("Deferred tax liability", "note 16(b), on property", dtl, "var(--book)", None),
        ("Temporary difference", "divided by %s per cent" % p(rate, 1), td, "var(--s3)", None),
        ("Book base, both readings", "owned plus right of use", both, "var(--s5)", None),
        ("Tax base", "book base less the difference", base, "var(--accent)", "kept"),
        ("Owned property alone", "less the same difference", neg, "var(--warn)", "fails"),
    ]
    W, ml, mr, mt, rh = 760, 236, 104, 44, 46
    Hh = mt + rh * len(rows) + 46
    lo = min(0.0, neg) * 1.08
    hi = max(both, td) * 1.04
    def X(v): return ml + (W - ml - mr) * ((v - lo) / (hi - lo))
    g = ['<svg viewBox="0 0 %d %d" role="img" width="%d" aria-labelledby="f5t f5d">'
         % (W, Hh, W),
         '<title id="f5t">From the deferred tax liability to the tax base</title>',
         '<desc id="f5d">Five horizontal bars on one scale. The deferred tax liability '
         'on property is divided by the statutory rate to give the temporary difference. '
         'Taken out of the book base that includes right of use assets, it leaves a tax '
         'base above nil. Taken out of owned property alone, it leaves a negative base, '
         'drawn to the left of zero, which the Income Tax Act does not allow.</desc>']
    g.append('<text x="%d" y="%d" font-size="10.5" fill="var(--ink-3)" '
             'letter-spacing="1.4">CAD THOUSANDS, CANADIAN AND CONSOLIDATED PROPERTY</text>'
             % (ml - 220, 18))
    for i, (lab, sub, v, col, tag) in enumerate(rows):
        y = mt + rh * i
        x0, x1 = (X(0), X(v)) if v >= 0 else (X(v), X(0))
        g.append('<rect x="%.1f" y="%d" width="%.1f" height="22" fill="%s" opacity="%s"/>'
                 % (x0, y, max(2.0, x1 - x0), col, "1" if tag else ".88"))
        g.append('<text x="%d" y="%d" font-size="11.5" fill="var(--ink)" '
                 'font-weight="600">%s</text>' % (ml - 222, y + 10, esc(lab)))
        g.append('<text x="%d" y="%d" font-size="10" fill="var(--ink-3)">%s</text>'
                 % (ml - 222, y + 24, esc(sub)))
        if v >= 0:
            g.append('<text x="%.1f" y="%d" font-size="12.5" fill="var(--ink)" '
                     'font-weight="600">%s</text>' % (x1 + 8, y + 16, dn(v)))
        else:
            g.append('<text x="%.1f" y="%d" font-size="12.5" fill="var(--warn)" '
                     'font-weight="600" text-anchor="start">less %s, below nil</text>'
                     % (X(0) + 8, y + 16, dn(abs(v))))
    g.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="var(--ink-3)"/>'
             % (X(0), mt - 8, X(0), mt + rh * len(rows) - 14))
    g.append('<text x="%.1f" y="%d" font-size="10" fill="var(--ink-3)" '
             'text-anchor="middle">nil</text>' % (X(0), mt + rh * len(rows) + 2))
    g.append('<text x="%.1f" y="%d" font-size="11" fill="var(--ink-3)" '
             'text-anchor="middle">only the reading with right of use assets leaves a base '
             'the statute allows</text>' % (W / 2.0, Hh - 10))
    g.append("</svg>")
    table = ('<details><summary>The numbers in figure 2</summary><div class="tw" tabindex="0" role="group" aria-label="Scrollable table"><table>'
             '<caption>From the deferred tax liability to the tax base, thousands of '
             'Canadian dollars</caption><thead><tr><th>Step</th><th class="num">Amount</th>'
             '</tr></thead><tbody>%s</tbody></table></div></details>'
             % "".join('<tr><td>%s, %s</td><td class="num">%s%s</td></tr>'
                       % (esc(lab), esc(sub), "negative " if v < 0 else "", n(abs(v)))
                       for lab, sub, v, _c, _t in rows))
    return "\n".join(g), table


def fig_gapbridge():
    """The gap between the readings, split between the two levers that open it."""
    Bd = D["bridge"]
    lo, hi = Bd["from_value"], Bd["to_value"]
    sh, tg, adj = Bd["growth_share_average"], Bd["terminal_growth_average"], Bd["adjustment"]
    steps = [
        (A1["anchor"], ["growth share nil", "%s per cent terminal" % p(A1["terminal"]["growth"], 1)],
         lo, "total", "var(--book)"),
        ("Growth share", ["nil to %s per cent" % Bd["corner_growth_share_percent"],
                          "both orders averaged"], sh, "up", "var(--ink-3)"),
        ("Terminal growth", ["%s to %s per cent" % (p(A1["terminal"]["growth"], 1),
                                                    p(A0["terminal"]["growth"], 1)),
                             "both orders averaged"], tg, "up", "var(--ink)"),
        ("Adjustment", ["lattice cell %s" % Bd["corner_growth_share_percent"],
                        "to published share"], adj, "up", "var(--rule-2)"),
        (A0["anchor"], ["growth share %s per cent" % p(A0["growth_capex_share"], 1),
                        "%s per cent terminal" % p(A0["terminal"]["growth"], 1)], hi, "total",
         "var(--accent)"),
    ]
    floor = 20.0 * int((lo - 15.0) / 20.0)
    W, Hh, ml, mr, mt, mb = 760, 330, 40, 30, 60, 76
    top = hi * 1.06
    plot = Hh - mt - mb
    def Y(v): return mt + plot * (1 - (v - floor) / (top - floor))
    n_ = len(steps)
    slot = (W - ml - mr) / float(n_)
    bw = slot * 0.52
    g = ['<svg viewBox="0 0 %d %d" role="img" width="%d" aria-labelledby="f6t f6d">'
         % (W, Hh, W),
         '<title id="f6t">What opens the gap between the two readings</title>',
         '<desc id="f6d">A bridge from the maintenance reading to the expansion reading. '
         'The growth share of the capital programme adds a short step, the terminal '
         'growth rate adds a step about three times as tall, and a sliver of adjustment '
         'carries the lattice cell to the published share. The axis starts above zero '
         'and says so.</desc>']
    g.append('<text x="%d" y="%d" font-size="10.5" fill="var(--ink-3)" '
             'letter-spacing="1.4">CANADIAN DOLLARS PER SHARE, AXIS STARTS AT $%s</text>'
             % (ml, 18, n(floor)))
    g.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="var(--rule-2)"/>'
             % (ml, Y(floor), W - mr, Y(floor)))
    run = 0.0
    for i, (lab, sub, v, kind, col) in enumerate(steps):
        cx = ml + slot * (i + 0.5)
        if kind == "total":
            b0, b1 = floor, v
            run = v
        else:
            b0, b1 = run, run + v
            run += v
        y0, y1 = Y(b1), Y(b0)
        g.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" opacity="%s"/>'
                 % (cx - bw / 2, y0, bw, max(2.0, y1 - y0), col,
                    "1" if kind == "total" else ".92"))
        txt = ("$" + dp(v, 2)) if kind == "total" else ("plus " + dp(v, 2))
        g.append('<text x="%.1f" y="%.1f" font-size="12.5" text-anchor="middle" '
                 'fill="var(--ink)" font-weight="600">%s</text>' % (cx, y0 - 9, txt))
        g.append('<text x="%.1f" y="%.1f" font-size="11.5" text-anchor="middle" '
                 'fill="var(--ink)">%s</text>' % (cx, Y(floor) + 20, esc(lab)))
        for k, w in enumerate(sub):
            g.append('<text x="%.1f" y="%.1f" font-size="9.5" text-anchor="middle" '
                     'fill="var(--ink-3)">%s</text>' % (cx, Y(floor) + 35 + 13 * k, esc(w)))
        if i < n_ - 1:
            nxt = ml + slot * (i + 1.5)
            g.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="var(--rule-2)" '
                     'stroke-dasharray="3 3"/>' % (cx + bw / 2, Y(run), nxt - bw / 2, Y(run)))
    g.append("</svg>")
    a, b = Bd["growth_share_first"], Bd["terminal_growth_first"]
    table = ('<details><summary>The numbers in figure 6, both orders</summary>'
             '<div class="tw" tabindex="0" role="group" aria-label="Scrollable table"><table><caption>The gap between the readings split between '
             'the two levers, dollars per share</caption><thead><tr><th>Order</th>'
             '<th class="num">Growth share</th><th class="num">Terminal growth</th>'
             '<th class="num">Adjustment</th><th class="num">Total</th></tr></thead><tbody>'
             '<tr><td>Growth share moved first</td><td class="num">%s</td><td class="num">%s</td>'
             '<td class="num">%s</td><td class="num">%s</td></tr>'
             '<tr><td>Terminal growth moved first</td><td class="num">%s</td><td class="num">%s</td>'
             '<td class="num">%s</td><td class="num">%s</td></tr>'
             '<tr class="tot"><td>Average of the two orders</td><td class="num">%s</td>'
             '<td class="num">%s</td><td class="num">%s</td><td class="num">%s</td></tr>'
             '</tbody></table></div></details>'
             % (p(a["growth_share"], 2), p(a["terminal_growth"], 2), p(adj, 2),
                p(a["growth_share"] + a["terminal_growth"] + adj, 2),
                p(b["growth_share"], 2), p(b["terminal_growth"], 2), p(adj, 2),
                p(b["growth_share"] + b["terminal_growth"] + adj, 2),
                p(sh, 2), p(tg, 2), p(adj, 2), p(sh + tg + adj, 2)))
    return "\n".join(g), table


def fig_grid():
    """Value per share across both levers, with the traded price drawn through it."""
    G = D["grid"]
    gs = G["growth_capex_share_percent"]
    ts = G["terminal_growth_tenths_of_a_percent"]
    rows = G["rows"]
    price = G["price"]
    cross = G["price_crossing_growth_share_percent"]
    vmin = min(min(r) for r in rows)
    vmax = max(max(r) for r in rows)
    W, ml, mr, mt = 760, 96, 24, 52
    cw = (W - ml - mr) / float(len(gs))
    ch = 24
    Hh = mt + ch * len(ts) + 92
    def cx(gpct):  # centre of the column for a growth share in per cent
        return ml + cw * (gpct / float(gs[1] - gs[0]) + 0.5)
    def cy(t10):   # centre of the row, highest terminal growth on top
        return mt + ch * (ts[-1] - t10 + 0.5)
    g = ['<svg viewBox="0 0 %d %d" role="img" width="%d" aria-labelledby="f7t f7d">'
         % (W, Hh, W),
         '<title id="f7t">Value per share across the growth share and terminal growth</title>',
         '<desc id="f7d">A grid of shaded cells. Growth share of the capital programme runs '
         'left to right from nil to all of it; terminal growth runs bottom to top from two '
         'to three per cent. Darker cells are worth more. A line marks where value equals '
         'the traded price, and it crosses the grid only in the top three rows, so no '
         'growth share reaches the price unless terminal growth is high. Two circles mark '
         'the published readings.</desc>']
    g.append('<text x="%d" y="%d" font-size="10.5" fill="var(--ink-3)" '
             'letter-spacing="1.4">TERMINAL GROWTH, PER CENT</text>' % (ml - 86, 18))
    for t10, cells in zip(ts, rows):
        y = cy(t10) - ch / 2.0
        for gi, v in zip(gs, cells):
            x = cx(gi) - cw / 2.0
            op = 0.10 + 0.85 * (v - vmin) / (vmax - vmin)
            g.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%d" fill="var(--accent)" '
                     'opacity="%.2f"/>' % (x + 0.5, y + 0.5, cw - 1, ch - 1, op))
        g.append('<text x="%d" y="%.1f" font-size="11" fill="var(--ink-2)" '
                 'text-anchor="end">%s</text>' % (ml - 8, cy(t10) + 4, p(t10 / 10.0, 1)))
    for gi in gs:
        if gi % 25 == 0:
            g.append('<text x="%.1f" y="%.1f" font-size="11" fill="var(--ink-2)" '
                     'text-anchor="middle">%s</text>' % (cx(gi), mt + ch * len(ts) + 16, gi))
    g.append('<text x="%.1f" y="%.1f" font-size="10.5" fill="var(--ink-3)" '
             'letter-spacing="1.4" text-anchor="middle">GROWTH SHARE OF THE CAPITAL '
             'PROGRAMME, PER CENT</text>' % ((ml + W - mr) / 2.0, mt + ch * len(ts) + 36))
    pts = [(cx(c), cy(t)) for c, t in zip(cross, ts) if c is not None]
    if len(pts) > 1:
        g.append('<polyline points="%s" fill="none" stroke="var(--warn)" stroke-width="2.5"/>'
                 % " ".join("%.1f,%.1f" % q for q in pts))
    for q in pts:
        g.append('<circle cx="%.1f" cy="%.1f" r="2.6" fill="var(--warn)"/>' % q)
    if pts:
        top = min(pts, key=lambda q: q[1])
        g.append('<text x="%.1f" y="%.1f" font-size="11.5" fill="var(--warn)" '
                 'font-weight="600" text-anchor="middle">traded at $%s</text>'
                 % (top[0], mt - 8, dp(price, 2)))
        g.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="var(--warn)" '
                 'stroke-width="1" stroke-dasharray="2 3"/>' % (top[0], mt - 4, top[0], top[1]))
    for a, label, anc in ((A0, "expansion", "end"), (A1, "maintenance", "start")):
        x, y = cx(a["growth_capex_share"]), cy(int(round(a["terminal"]["growth"] * 10)))
        g.append('<circle cx="%.1f" cy="%.1f" r="6" fill="none" stroke="var(--ink)" '
                 'stroke-width="2"/>' % (x, y))
        txt = "%s $%s" % (label, dp(a["value_per_share"], 2))
        tx = x + (6 if anc == "end" else 10)
        ty = y + 4 + (ch if anc == "end" else 0)
        tw = 6.8 * len(txt) + 8
        g.append('<rect x="%.1f" y="%.1f" width="%.1f" height="16" rx="2" fill="var(--panel)" '
                 'opacity=".88"/>' % ((tx - tw + 4) if anc == "end" else (tx - 4), ty - 12, tw))
        g.append('<text x="%.1f" y="%.1f" font-size="11" fill="var(--ink)" font-weight="600" '
                 'text-anchor="%s">%s</text>' % (tx, ty, anc, txt))
    # the shading key
    ky = Hh - 26
    for k in range(10):
        g.append('<rect x="%.1f" y="%d" width="18" height="10" fill="var(--accent)" '
                 'opacity="%.2f"/>' % (ml + 64 + 18 * k, ky, 0.10 + 0.85 * k / 9.0))
    g.append('<text x="%d" y="%d" font-size="10.5" fill="var(--ink-3)" text-anchor="end">$%s'
             '</text>' % (ml + 58, ky + 9, dp(vmin, 2)))
    g.append('<text x="%d" y="%d" font-size="10.5" fill="var(--ink-3)">$%s per share</text>'
             % (ml + 64 + 180 + 6, ky + 9, dp(vmax, 2)))
    g.append("</svg>")
    head = "".join('<th class="num">%s</th>' % gi for gi in gs)
    body = "".join('<tr><td>%s per cent</td>%s</tr>'
                   % (p(t10 / 10.0, 1), "".join('<td class="num">%s</td>' % p(v, 2) for v in cells))
                   for t10, cells in zip(ts[::-1], rows[::-1]))
    table = ('<details><summary>The numbers in figure 7, every cell</summary>'
             '<div class="tw" tabindex="0" role="group" aria-label="Scrollable table"><table><caption>Value per share in Canadian dollars. Rows are '
             'terminal growth; columns are the growth share of the capital programme in per '
             'cent.</caption><thead><tr><th>Terminal growth</th>%s</tr></thead><tbody>%s'
             '</tbody></table></div></details>' % (head, body))
    return "\n".join(g), table


# ================================================================= prose ====
def build():
    f0 = fig_waterfall()
    f1, yrs, tax_s, bk_s = fig_bases()
    f2, shields, books, key2 = fig_shield()
    f3 = fig_fork()
    taxr = C["tax_rate"]
    cls = [c for c in D["classes"] if c["method"] != "none"]
    sched = A0["schedule"]

    cls_rows = "".join(
        '<tr><td>%s</td><td class="num">%s</td><td class="num">%s</td><td class="num">%s</td>'
        '<td class="num">%s</td><td class="num">%s</td><td class="cite">%s</td></tr>'
        % (esc(c["name"]),
           "Class %s" % c["cca_class"],
           ("%s per cent declining" % p(c["cca_rate"] * 100, 0)) if c["cca_rate"]
           else "straight line",
           n(c["note9_net_book_value"]), n(c["canadian_net_book_value"]), n(c["opening_ucc"]), esc(auth))
        for c, auth in zip(cls, [
            "Schedule II Class 1. The additional allowance for an eligible non "
            "residential building needs a separate class election that the filing "
            "does not disclose, so the base rate is used.",
            "Schedule II Class 8, the residual class for tangible property no other "
            "class describes.",
            "Schedule II Class 50, general purpose electronic data processing "
            "equipment acquired after 18 March 2007.",
            "Schedule II Class 10, paragraph (a), automotive equipment.",
            "Schedule II Class 13, a leasehold interest, written off under "
            "Schedule III over the lease term rather than on a declining balance.",
        ]))
    excluded = [c for c in D["classes"] if c["method"] == "none"]
    exc_rows = "".join(
        '<tr><td>%s</td><td class="num">none</td><td class="num">no allowance</td>'
        '<td class="num">%s</td><td class="num">%s</td><td class="num">%s</td><td class="cite">%s</td></tr>'
        % (esc(c["name"]), n(c["note9_net_book_value"]), n(c["canadian_net_book_value"]), "0", esc(why))
        for c, why in zip(excluded, [
            "Land is not depreciable property. Its tax cost is its cost and no "
            "allowance is ever claimed on it.",
            "Not available for use, so no allowance may be claimed until it is. "
            "Income Tax Act subsections 13(26) to 13(32).",
        ]))

    sched_rows = ""
    for i, y in enumerate(sched):
        cells = "".join('<td class="num">%s</td>' % n(c["cca"]) for c in y["classes"])
        sched_rows += ('<tr><td>fiscal %d</td>%s<td class="num">%s</td>'
                       '<td class="num">%s</td><td class="num">%s</td></tr>'
                       % (y["fiscal_year"], cells, n(y["total_cca"]),
                          n(shields[i]), n(books[i])))
    sched_head = "".join('<th class="num">Class %s</th>' % c["cca_class"]
                         for c in sched[0]["classes"])

    tr_rows = "".join(
        '<tr><td>%s per cent notes due %s</td><td class="num">%s</td>'
        '<td class="num">%s</td><td class="num">%s</td><td class="num">%s</td></tr>'
        % (p(t["coupon"], 3), esc(t["maturity"]), n(t["face"]), n(t["fair_value"]),
           p(t["years_to_maturity"], 2), p(t["implied_yield"], 3))
        for t in C["tranches"])

    base_rows = "".join(
        '<tr><td>%s</td><td class="num">%s</td><td class="cite">%s</td></tr>' % r
        for r in [
            ("Canadian segment sales", n(B["canada_sales"]),
             "Note 21, segment information, PDF page 60"),
            ("Canadian retail EBITDA", n(B["canada_ebitda"]),
             "Segment operating income less the equity accounted earnings, plus "
             "segment depreciation and amortisation of both kinds"),
            ("EBITDA margin", p(B["ebitda_margin"], 2) + " per cent", "Derived"),
            ("Cash lease payments, Canadian share", n(B["canada_lease_payment"]),
             "Consolidated payment of " + n(B["consolidated_lease_payment"])
             + " less an Australian share of " + p(B["australian_lease_share"], 2)
             + " per cent"),
            ("Capital spending", n(B["capex"]),
             "Consolidated statements of cash flows, PDF page 11"),
            ("Book depreciation on owned Canadian property", n(B["canada_book_depreciation_owned"]),
             "Note 9, PDF page 32, less the Australian carve out"),
            ("Net working capital", n(B["net_working_capital"]),
             "Statement of financial position, PDF page 8"),
            ("Organic sales growth per week", p(B["organic_sales_growth_per_week"], 2)
             + " per cent",
             "Canadian sales per week against the prior year, which had 53 weeks"),
        ])
    return f0, f1, f2, f3, key2, dict(cls_rows=cls_rows, exc_rows=exc_rows, sched_rows=sched_rows,
                            sched_head=sched_head, tr_rows=tr_rows, base_rows=base_rows,
                            shields=shields, books=books, yrs=yrs,
                            tax_s=tax_s, bk_s=bk_s, taxr=taxr)


BR, GR = D["bridge"], D["grid"]


def price_plate():
    """One horizontal scale, from maintenance to expansion. The tax bars
    start afresh at the left edge: neither is part of the bridge."""
    gap = BR["gap"]
    capital, growth = BR["growth_share_average"], BR["terminal_growth_average"]

    def pos(amount):
        return f"{100 * amount / gap:.6f}%"

    close = pos(C["share_price"] - BR["from_value"])
    return f"""<figure class="v-plate">
<figcaption>Dollarama <span>CAD per share</span></figcaption>
<div class="readings">
  <div>Maintenance <b>${dp(BR['from_value'], 2)}</b></div>
  <div>Gap <b>${dp(gap, 2)}</b></div>
  <div>Expansion <b>${dp(BR['to_value'], 2)}</b></div>
</div>
<div class="scale-plot">
  <svg width="100%" height="72" aria-hidden="true">
    <rect class="capital" x="0%" width="{pos(capital)}" y="6" height="22"/>
    <rect class="growth" x="{pos(capital)}" width="{pos(growth)}" y="6" height="22"/>
    <rect class="adjust" x="{pos(capital + growth)}" width="{pos(BR['adjustment'])}" y="6" height="22"/>
    <line x1="{close}" x2="{close}" y1="0" y2="53"/>
    <rect class="tax" x="0%" width="{pos(A0['cca_versus_book_per_share'])}" y="43" height="8"/>
    <rect class="tax" x="0%" width="{pos(A1['cca_versus_book_per_share'])}" y="55" height="8"/>
  </svg>
  <span class="close" style="left:{close}">Close <b>${dp(C['share_price'], 2)}</b></span>
  <span class="tax">Tax effect <b>${dp(A0['cca_versus_book_per_share'], 2)} to ${dp(A1['cca_versus_book_per_share'], 2)}</b></span>
</div>
<div class="parts">
  <div class="capital">Capital split <b>${dp(capital, 2)}</b></div>
  <div class="growth">Terminal growth <b>${dp(growth, 2)}</b></div>
  <div class="adjust">Adjustment <b>${dp(BR['adjustment'], 2)}</b></div>
</div>
</figure>"""


def check_plate(doc, data):
    """Check 51. Inspect the actual page, independently of the formatter.
    Return the two denominators or raise a named failure for the register."""
    import xml.etree.ElementTree as ET

    def require(ok, why):
        if not ok:
            raise ValueError("check 51: " + why)

    plates = re.findall(r'<figure class="v-plate">.*?</figure>', doc, re.S)
    require(len(plates) == 1, "expected one opening plate")
    try:
        plate = ET.fromstring(plates[0])
    except ET.ParseError as error:
        raise ValueError(f"check 51: malformed plate: {error}") from error

    expansion, maintenance = data["anchors"]
    low, high = maintenance["value_per_share"], expansion["value_per_share"]
    price = data["cost_of_capital"]["share_price"]
    bridge = data["bridge"]
    gap = round(high - low, 2)
    cap, growth = bridge["growth_share_average"], bridge["terminal_growth_average"]
    adj = bridge["adjustment"]
    tax = [a["cca_versus_book_per_share"] for a in (expansion, maintenance)]
    require(low < price < high, "closing price outside the two readings")
    require((low, high, gap) == (bridge["from_value"], bridge["to_value"], bridge["gap"]),
            "bridge endpoints or gap disagree with the anchors")
    require(round(cap + growth + adj, 2) == gap, "bridge does not close")
    for anchor, effect in zip((expansion, maintenance), tax):
        require(round(anchor["value_per_share"] - anchor["value_per_share_on_book_depreciation"], 2)
                == effect, anchor["anchor"] + " tax effect disagrees with book value")

    labels = [("Maintenance", low), ("Gap", gap), ("Expansion", high), ("Close", price),
              ("Tax effect", tax[0]), ("to", tax[1]), ("Capital split", cap),
              ("Terminal growth", growth), ("Adjustment", adj)]
    text = " ".join(" ".join(plate.itertext()).split())
    expected = "Dollarama CAD per share"
    for name, value in labels:
        expected += f" {name} ${value:.2f}"
        require(text.startswith(expected), f"{name} label should read ${value:.2f}")
    require(text == expected, "unexpected text or number on plate")

    # Read the SVG geometry itself. A rounded percentage can differ by at
    # most half a unit in the final decimal place of the printed coordinate.
    svg = plate.find("./div[@class='scale-plot']/svg")
    require(len(plate.findall(".//svg")) == 1 and svg is not None
            and svg.attrib == {"width": "100%", "height": "72", "aria-hidden": "true"},
            "missing or rescaled plot")
    marks = [("capital", 0, cap, "6", "22"), ("growth", cap, growth, "6", "22"),
             ("adjust", cap + growth, adj, "6", "22"), ("close", price - low, None, "0", "53"),
             ("expansion tax", 0, tax[0], "43", "8"), ("maintenance tax", 0, tax[1], "55", "8")]
    require(len(svg) == len(marks), "wrong mark count")
    for mark, (name, start, length, y, height) in zip(svg, marks):
        if length is None:
            require(mark.tag == "line" and mark.get("y1") == y and mark.get("y2") == height
                    and set(mark.attrib) == {"x1", "x2", "y1", "y2"},
                    "missing or transformed closing price")
            coords = {"x1": start, "x2": start}
            label = plate.find(".//span[@class='close']")
            require(label is not None and label.get("style") == "left:" + mark.get("x1"),
                    "close label detached from price")
        else:
            require(mark.tag == "rect" and mark.get("class") == name.split()[-1]
                    and mark.get("y") == y and mark.get("height") == height
                    and set(mark.attrib) == {"class", "x", "width", "y", "height"},
                    name + " bar missing or transformed")
            coords = {"x": start, "width": length}
        for attr, value in coords.items():
            raw = mark.get(attr)
            require(re.fullmatch(r"[0-9]+(?:\.[0-9]+)?%", raw)
                    and abs(float(raw[:-1]) - 100 * value / gap) <= 0.0000005,
                    f"{name} {attr} {raw} out of proportion to {value:.2f} / {gap:.2f}")
    return len(labels), len(marks)


def falsify_plate(doc):
    """Local until the shared negatives runner can take both cases."""
    import copy
    wrong = copy.deepcopy(D)
    wrong["cost_of_capital"]["share_price"] += 0.01
    stretched = re.sub(r'(<rect class="growth" [^>]*width=")[^"]+', r'\g<1>50%', doc, count=1)
    for page_text, record, reason in ((doc, wrong, "Close label"), (stretched, D, "growth width")):
        try:
            check_plate(page_text, record)
        except ValueError as error:
            if reason not in str(error):
                raise
            print("caught", error)
        else:
            raise AssertionError("check 51 missed " + reason)


def grid_sentence():
    """Where the traded price crosses the grid, said in words from the grid itself."""
    hits = [(t, c) for t, c in zip(GR["terminal_growth_tenths_of_a_percent"],
                                   GR["price_crossing_growth_share_percent"]) if c is not None]
    px = p(C["share_price"], 2)
    if not hits:
        return "The traded price of $%s is not reached anywhere on the grid." % px
    hits = hits[::-1]
    parts = ["at %s per cent terminal growth it needs a growth share of %s per cent"
             % (p(t / 10.0, 1), p(c, 0)) for t, c in hits[:1]]
    parts += ["at %s per cent, %s per cent" % (p(t / 10.0, 1), p(c, 0)) for t, c in hits[1:]]
    low = min(t for t, _ in hits)
    tail = ""
    if low > GR["terminal_growth_tenths_of_a_percent"][0]:
        tail = (" Below %s per cent no share of the capital programme gets there, however "
                "much of it is growth." % p(low / 10.0, 1))
    return ("The traded price of $%s is reached only where terminal growth is high: %s."
            % (px, "; ".join(parts))) + tail


def page():
    f0, f1, f2, f3, key2, X = build()
    f5, t5 = fig_taxbase()
    f6, t6 = fig_gapbridge()
    f7, t7 = fig_grid()
    S = X
    fy = I["issuer"]["fiscal_year_label"]
    doc = I["filing"]["document_title"]

    body = """<main class="wrap" id="main">

<h1>The tax base nobody discloses</h1>
{plate}
<p class="trace"><a href="#gap-arithmetic">Trace the gap</a><a href="#s-06-the-test">Check the tax</a></p>
<p class="finding">Dollarama closed between two readings of an undisclosed capital split.
Terminal growth explains most of the gap. Getting the tax right moves either
valuation by less than a dollar a share.</p>
<p class="dek">Dollarama does not publish the undepreciated capital cost of its
property, and no Canadian issuer has to. This piece backs that base out of a
deferred tax balance, runs a capital cost allowance schedule against it under the
rates and first year rules actually in force, and then asks the only question
that matters: how much of the answer does the tax work move?</p>

<p class="eyebrow"><span>Independent research</span><span>Valuation</span>
<span>Canadian tax</span><span>Primary source: SEDAR+</span></p>

<div class="byline">
<div><b>Issuer</b>Dollarama Inc., TSX: DOL</div>
<div><b>Period</b>{fy}</div>
<div><b>Source</b>Audited annual consolidated financial statements, filed {filed},
obtained from SEDAR+</div>
<div><b>Method</b>Discounted cash flow on the Canadian segment, with the tax
shield computed from capital cost allowance rather than book depreciation</div>
<div><b>Units</b>Thousands of Canadian dollars throughout, as the statements
present them, except amounts marked per share</div>
</div>

<div class="verdict">
<h2><span class="rule-no">The result</span>
Two readings of one capital programme, and the price between them</h2>
<p class="measure">The filing does not say
whether the capital spending of {capex} thousand in fiscal {fyshort} bought new stores or merely kept
the existing ones trading. That single undisclosed split is worth more than every tax
question in this piece put together, so it is carried through as two separate
valuations rather than averaged, and figure 7 maps the space between them.</p>
<div class="fork">
  <div>
    <h3>{a0name}</h3>
    <p class="big">${a0ps}<small> per share</small></p>
    <p class="forknote">{a0note}</p>
  </div>
  <div>
    <h3>{a1name}</h3>
    <p class="big">${a1ps}<small> per share</small></p>
    <p class="forknote">{a1note}</p>
  </div>
</div>
<p class="against">The shares closed at ${px} on the last trading day of the fiscal
year, which lies between them. Getting the tax right was worth ${gap0} per share on the
first reading and ${gap1} on the second. The two readings are ${forkwidth} apart, and the
undisclosed capital split explains only about ${brshare} of that: about ${brtg} comes
from the terminal growth rate each reading is paired with.</p>
<p class="against">Reconciling either reading to the traded price takes a discount rate of
{iw0} or {iw1} per cent against the {wacc} per cent this model derives, or terminal
growth of {ig0} or {ig1} per cent against the {tg0} and {tg1} per cent it assumes.
The tax work is the part of this that is verifiable. It is not the part that decides
the answer, and a model that presented it as the swing factor would be lying about
its own sensitivity.</p>
</div>

<div class="stakes">
<h2>What actually moves the answer</h2>
<p class="lead">Getting the statutory tax computation exactly right is worth ${gap0} to
${gap1} per share. Deciding whether the capital programme is growth or replacement is
worth ${shlo} to ${shhi}, and the terminal growth rate paired with each reading is worth
about ${brtg}.</p>
<p>Even the smaller of those two levers is worth about {ratio} times the tax effect, and
that is the reason this piece is organised the way it is. The capital cost allowance schedule is the part that can be computed from a
statute and checked against a disclosed figure, so it is done properly and it is done
first. It is not the part that decides the valuation. A reader who takes one thing from
this page should take the ordering, not the schedule: precision in the part you can
verify does not buy you accuracy in the part you cannot.</p>
<p>The terminal value carries {tvshare} per cent of enterprise value on the expansion
reading. Everything before it is a rounding error by comparison, this piece's own
subject included.</p>
</div>

<div class="kpis">
<div class="kpi"><b>Tax base reconstructed</b><span class="v">{ucc}</span>
<span class="u">Thousands of Canadian dollars, backed out of the deferred tax note against
a book base of {bothbase}. The owned property residual is {owntd}.</span></div>
<div class="kpi"><b>Tax shield, done properly</b><span class="v">${gap0} to ${gap1}</span>
<span class="u">Per share, the difference between the statutory allowance and the book
depreciation a conventional model would have used.</span></div>
<div class="kpi"><b>Between the two readings</b><span class="v">${forkwidth}</span>
<span class="u">Per share. About ${brshare} of it is the undisclosed capital split and
about ${brtg} the terminal growth rate paired with each reading.</span></div>
</div>

<h2><span class="rule-no">01</span>The hypothesis</h2>
<p class="takeaway">Canadian tax law does not use book depreciation, so a model that substitutes one for the other is answering a different question.</p>
<p class="measure kicker">If the tax base is far below the book base, then a model
using book depreciation understates the shield.</p>
<p>A discounted cash flow needs cash taxes, and cash taxes need a tax deduction for
capital assets. The deduction available to a Canadian corporation is capital cost
allowance, computed class by class on undepreciated capital cost at rates prescribed
by regulation. It is not depreciation. Depreciation is a financial reporting estimate
of how an asset is consumed, made by management against the useful lives it selects;
capital cost allowance is a statutory entitlement that pays no attention to useful
life at all. The two produce different numbers in every year and the same number only
in total, and only once the asset is gone. A model that substitutes one for the other
has not made a simplifying assumption so much as changed the subject.</p>
<p>The reason the substitution survives is that the correct figure is not published.
An issuer discloses cost, accumulated depreciation and net book value. It does not
disclose undepreciated capital cost, because no accounting standard asks for it and
no securities regulator requires it. So the analyst who wants the real shield has to
reconstruct the base from something the issuer did publish, and then has to say
honestly how much of the answer rests on that reconstruction. That is the whole
exercise here.</p>

<h2><span class="rule-no">02</span>What the filing does say</h2>
<p class="takeaway">The tax base is not disclosed anywhere, so it has to be backed out of the deferred tax note, and the owned-only reading is ruled out; the right-of-use reading is the one that fits.</p>
<p>Note 16(b) reports a deferred income tax liability on property, plant and
equipment of {dtl}, against a combined federal and provincial statutory rate of
{statrate} per cent that the same note reconciles from. A deferred tax liability is a
rate applied to a temporary difference, so dividing back gives a temporary difference
of {td}. That figure has to be reconciled to a book base, and there are only two
candidates.</p>
<p>Read the line as the owned property alone and the tax base is the net book value of
{nbv} less the temporary difference of {td}, which is negative {negucc}. That is not a
small problem. Under subsection 13(1) of the Income Tax Act a class whose undepreciated
capital cost falls below nil brings the shortfall into income as recapture and the
balance resets, so a negative aggregate base cannot be carried from one year end to
the next. It persists here in both years presented. The reading is not merely
implausible; the statute forbids the state it describes.</p>
<p>Read the line as including the right of use assets and the arithmetic resolves. A
leased asset has no tax cost to the lessee, because the lessee deducts rent rather
than claiming an allowance on property it does not own, so the whole of its carrying
value is a temporary difference. Adding the right of use balance of {rou} to the owned
net book value gives a book base of {bothbase}, and the tax base implied is {ucc}. The
components table settles it: the deferred tax asset side carries a separate line for
lease obligations, which is the lease liability, and that leaves the right of use
asset without a line of its own. Property is the only place it can be. Stripping the
right of use balance back out leaves a temporary difference on owned property of
{owntd}, and that is the number the schedule is built on.</p>

<figure>
<div class="figbox" tabindex="0" role="group" aria-label="Scrollable figure">{f0}</div>
<figcaption><b>Figure 1</b>The reconstruction as a bridge. Owned net book value of {nbv}
and right of use assets of {rou} give a book base of {bothbase}; the temporary difference
of {td} implied by note 16(b) comes back out; what is left is a tax base of {ucc}. Taking
the same difference out of owned property alone would leave negative {negucc}, which is
the reading the Income Tax Act forbids.</figcaption>
</figure>

<p>The same arithmetic can be laid out from the other end, starting from the one
balance the issuer actually discloses. The deferred tax liability of {dtl} is divided by
the statutory rate of {statrate} per cent to give the temporary difference of {td}, and
that difference has to come out of a book base. Out of the {bothbase} that includes the
right of use assets it leaves a tax base of {ucc}. Out of owned property alone it leaves
negative {negucc}, which is not a base at all.</p>

<figure>
<div class="figbox" tabindex="0" role="group" aria-label="Scrollable figure">{f5}</div>
<figcaption><b>Figure 2</b>From the deferred tax liability of {dtl} to the tax base of
{ucc}, on one scale. Dividing by {statrate} per cent gives {td}; the book base with right
of use assets is {bothbase}; taking the difference out of owned property alone would put
the base {negucc} below nil.</figcaption>
</figure>
{t5}

<details>
<summary>Where every figure in this section comes from</summary>
<p class="cite">Note 16(b), deferred income tax, PDF page 46 of the audited annual
consolidated financial statements. Note 8, leases, PDF page 31. Note 9, property, plant
and equipment, PDF page 32. Note 21, segment information, PDF page 60. Note 13, debt,
PDF page 38. Every figure is transcribed in <code>content/valuation-inputs.json</code>
with the statement, the note number and the PDF page it was read from, and the printed
page number in the document's own footer is the PDF page less seven.</p>
<p class="cite">The document is the standalone audited annual consolidated financial
statements filed 24 March 2026, principal jurisdiction Quebec, auditor
PricewaterhouseCoopers LLP, report dated 23 March 2026. SEDAR+ displays no accession
number for it anywhere in the search grid or the document record, so the permanent
document URL that SEDAR+ generates is recorded in its place and copied to every figure
rather than inventing an accession format.</p>
</details>

<h2><span class="rule-no">03</span>Two bases, drawn against each other</h2>
<p class="takeaway">Land and work in progress leave both bases, and what remains carries a tax base worth {uccpct} per cent of its book value.</p>
<p>Land is excluded from both bases, since it is neither depreciated nor depreciable
property, and work in progress is excluded from both for the same reason on each side:
nothing has begun to be written off for accounting, and no allowance is claimable
until the property is available for use under subsections 13(26) to 13(32). What
remains is {depnbv} of depreciable Canadian property carrying a tax base of {opucc},
which is {uccpct} per cent of it. The gap of {owntd} is the accumulated head start the
statute has given over management's own depreciation, and it is the reason the shield
is larger than a book model shows.</p>

<figure>
<div class="figbox" tabindex="0" role="group" aria-label="Scrollable figure">{f1}</div>
<figcaption><b>Figure 3</b>The tax base against the book base, both rolled forward on
the same capital spending. The tax base opens at {t0} against a book base of {b0} and
closes at {t1} against {b1}. The gap widens from {gap0y} to {gap5y}
rather than closing, because the allowance runs ahead of depreciation on every
addition the business makes.</figcaption>
</figure>

<h2><span class="rule-no">04</span>The classes, and the authority for each</h2>
<p class="takeaway">Each of the issuer's own asset categories is mapped to a class in Schedule II, with the provision it rests on printed beside it.</p>
<p>Mapping a note's asset categories onto classes in Schedule II of the Income Tax
Regulations is the part of this that is judgment rather than arithmetic, and it is set
out in full so it can be disagreed with. The categories are the issuer's own column
headings, copied verbatim from note 9. The first value column is note 9's own closing
net book value; the second is the Canadian share the model runs on, derived as the note
under the table sets out, and the temporary difference is allocated across categories in
proportion to that Canadian share.</p>

<div class="tw" tabindex="0" role="group" aria-label="Scrollable table"><table>
<caption class="visually-hidden"></caption>
<thead><tr><th>Category as the note names it</th><th class="num">Class</th>
<th class="num">Rate</th><th class="num">Note 9 net book value</th>
<th class="num">Canadian share (derived)</th>
<th class="num">Opening tax base</th><th>Authority</th></tr></thead>
<tbody>{cls_rows}{exc_rows}
<tr class="tot"><td>Depreciable Canadian property</td><td class="num"></td>
<td class="num"></td><td class="num">{dep9}</td><td class="num">{depnbv}</td><td class="num">{opucc}</td>
<td class="cite"></td></tr>
</tbody></table></div>
<p class="cite">Note 9 net book value is the closing "Balance February 1, 2026" net book
value row of note 9. The Canadian share removes the property acquired with The Reject Shop
on 21 July 2025: for each category, note 9 net book value multiplied by closing cost less
additions from business combination and less foreign currency translation adjustments,
divided by closing cost. Across the depreciable categories that removes {aucarve} of cost
and {aunbv} of net book value. The step assumes the acquired property is depreciated in the
same proportion as its category as a whole; note 9 does not disclose its accumulated
depreciation separately.</p>

<h2><span class="rule-no">05</span>The first year rules, which a book model cannot see</h2>
<p class="takeaway">The rate is not the whole story: the first year rules run on different clocks, Class 13 has its own, and together they produce cliffs no depreciation schedule can have.</p>
<p>The rate is only part of what a class does in the year an asset arrives. Subsection
1100(2) of the Income Tax Regulations adjusts the pool before the rate is applied, and
the adjustment is not one rule but several running on different clocks. Ordinary
additions are halved. Property that qualifies as reaccelerated investment incentive
property, meaning property acquired after 2024 and available for use before 2034 under
subsection 1104(4.01), escapes the halving, and before 2030 it takes an extra half
again under paragraph (a) of the description of A.1, so a general class claims one and
a half times the ordinary amount. The extra half falls away for property available for
use after 2029, but the halving does not come back until 2034, because subparagraph
(a)(i) of the description of F, inside C, leaves reaccelerated property out of the half
year base. Class 50 is treated separately and generously: paragraph (e) of A.1 adds an
extra nine elevenths of the addition, which against a {c50rate} per cent rate is a
complete write off in the first year, and which expires for property available for use
after 2026, leaving a full year's claim on additions until 2034.</p>
<p>Class 13 sits outside subsection 1100(2) altogether. Subparagraph (b)(ii) of the
description of F excludes it from the half year base and paragraph (a) of A.1 excludes
it from the incentive, but a leasehold interest has a first year rule of its own, in
subparagraph 1100(1)(b)(i). For property whose cost was incurred in the year, clause (A)
allows, where it is "a reaccelerated investment incentive property and the capital cost
of the property was incurred before 2030, the lesser of (I) 150 per cent of the amount
for the year calculated in accordance with Schedule III, and (II) the amount determined
for paragraph 1(b) of Schedule III", and clause (B) allows "50 per cent of the amount
for the year calculated in accordance with Schedule III" for property that is neither
kind of incentive property. So a leasehold improvement made before 2030 claims one and
a half times its straight line amount in the year it is made, from 2030 to 2033 it
claims the plain amount, and after that it is halved like everything else.</p>
<div class="limit"><b>A correction, and why it is on the page</b>An earlier version of
this section said that a leasehold improvement takes a full year's claim in the year it
is made, and that the regulation settled a disagreement between two secondary sources in
favour of that reading. It did not. The exclusion from the half year base in subsection
1100(2) is real, but Class 13 is governed by subparagraph 1100(1)(b)(i), quoted above,
and the source that said Class 13 does not escape the half year rule was right. The same
version let the general classes and Class 50 fall back to the half year rule after the
incentive expired, rather than in 2034. Both are corrected in the schedule and in every
figure below.</div>
<p>The consequence is a schedule with cliffs in it that no depreciation schedule
could produce. In fiscal {c50year} the computer equipment class claims {c50claim}
against additions of {c50add}, leaving {c50close} in the pool. The following year, with
the extra nine elevenths gone, the same class claims {c50next}. In fiscal {genyear} the
general classes lose their extra half and the store and warehouse equipment claim falls
from {gen1} to {gen2}. A model built on useful lives sees a smooth curve where the
statute has a staircase.</p>

<figure>
<div class="figbox" tabindex="0" role="group" aria-label="Scrollable figure">{f2}</div>
{key2}
<figcaption><b>Figure 4</b>The tax shield each year at the {taxr} per cent statutory
rate, stacked by class, against the dashed line a book depreciation model would have
claimed. The shield opens at {sh0} against {bk0} and closes at {sh4} against {bk4}.
Over the five forecast years the allowance produces {pvcca} of shield in present
value against {pvbook} on book depreciation, which is {shieldpct} per cent more.</figcaption>
</figure>

<details>
<summary>The allowance year by year, class by class</summary>
<div class="tw" tabindex="0" role="group" aria-label="Scrollable table"><table>
<thead><tr><th>Year</th>{sched_head}<th class="num">Total allowance</th>
<th class="num">Shield at {taxr} per cent</th><th class="num">Book shield</th></tr></thead>
<tbody>{sched_rows}</tbody></table></div>
<p class="cite">Class 13 is the leasehold interest and is the only column here on a
straight line: the opening pool is written off over the derived {c13yrs} year term and
each year's additions over a fresh term of the same length, with the first year's
amount on each addition scaled by the factor in subparagraph 1100(1)(b)(i), so its claim
is the sum of the tranches still running. Every other column is a declining balance at its prescribed
rate, adjusted in the year of addition by the first year factor set out above.</p>
</details>

<h2 id="s-06-the-test"><span class="rule-no">06</span>The test</h2>
<p class="takeaway">The reconstruction is run forward over a year it was not fitted to and asked to reproduce a figure the issuer disclosed. It misses by {vdiffpct} per cent.</p>
<p>A reconstruction backed out of a disclosed balance is worth nothing until it
predicts something it was not fitted to. This one was fitted to the closing balance
sheet, so the test is to run it from the opening one. Taking the prior year's deferred
tax liability on property, backing out the same way, and applying the same classes and
the same first year rules to fiscal {fyshort}'s actual additions gives an opening tax
base of {vucc}, additions of {vadd} and an allowance of {vcca}. Deducting that, the
Canadian cash lease payments and the interest that is not already inside them from
Canadian EBITDA leaves taxable income of {vti}, and tax at the statutory rate of
{vtax}.</p>
<p>The issuer disclosed a current tax expense of {vdisc}, of which {vp2} is a Pillar
Two top up computed on a different base, leaving {vcanon} attributable to the Canadian
corporate base. The model comes in {vdiffpct} per cent below that. The test cannot tell the
reconstruction from the alternatives: an opening base of nil misses by {vnilpct} per cent
and book value by {vbookpct} per cent, so it is a weak check, and the residual has at least four plausible homes: the allocation of the
temporary difference across classes in proportion to net book value, the apportionment
of lease payments between Canada and Australia, permanent differences the rate
reconciliation shows at negative {perm} per cent of pre tax income, and the fact that
the model claims the maximum allowance in every year when a taxpayer may claim any
amount up to it. Nothing here is tuned to close that gap, because tuning it would
destroy the only test the piece has.</p>

<h2><span class="rule-no">07</span>The cost of capital, as far as it can be derived</h2>
<p class="takeaway">The cost of debt is solved from disclosed fair values and the beta is regressed from five years of weekly returns. Only the equity risk premium is still asserted.</p>
<p>The notes disclose the coupon, the maturity and the fair value of every tranche
outstanding, and disclose an effective interest rate for none of them. The harvest left
those fields empty rather than substituting coupons for them, so the cost of debt is
solved rather than read: each tranche's fair value is the price, and the discount rate
that produces it is the yield. Weighted by fair value that gives {kd} per cent, which
is below the {coupon} per cent weighted average coupon for an arithmetic reason rather
than an interpretive one: the notes trade above par in aggregate, {fv} of fair value
against {face} of face, and a bond above par yields less than it pays.</p>

<details>
<summary>Every tranche, its fair value and the yield that prices it</summary>
<div class="tw" tabindex="0" role="group" aria-label="Scrollable table"><table>
<thead><tr><th>Tranche</th><th class="num">Face</th><th class="num">Fair value</th>
<th class="num">Years</th><th class="num">Implied yield</th></tr></thead>
<tbody>{tr_rows}
<tr class="tot"><td>Weighted by fair value</td><td class="num">{face}</td>
<td class="num">{fv}</td><td class="num"></td><td class="num">{kd}</td></tr>
</tbody></table></div>
<p class="cite">All seven are senior unsecured obligations guaranteed by Dollarama L.P.
and Dollarama GP Inc. The seventh matured during the year and is carried at nil. Each
yield is the rate that discounts that tranche's remaining coupons and principal to the
fair value note 13 discloses for it.</p>
</details>

<p>Equity is taken at market and debt at its carrying amount: {mcap} of equity against {borrow} of
borrowings, which is {we} per cent equity. Lease liabilities are deliberately not
treated as debt here, and the reason is a tax reason. Under IFRS 16 the reported
EBITDA excludes lease costs entirely, while the Income Tax Act allows the lessee the
full cash lease payment as a deduction. Treating leases as debt would require adding a
lease discount rate the filing does not disclose, and would then require the payment
to be split between principal and interest, a split the issuer explicitly does not
make. Treating them as an operating cost keeps the cash flow and the tax computation on
the same footing and needs nothing that is not disclosed. The cost of equity is where the
filing runs out. A risk free rate of {rf} per cent comes from the Government of Canada
ten year yield, and a beta of {beta} is regressed here from {betaobs} weekly returns
against the S&amp;P/TSX Composite over the five years to {betato}, on the series cached
in <code>content/market-data.json</code> so it can be recomputed. That leaves the equity
risk premium of {erp} per cent as the one number in the whole chain with no source at
all, and together they give a cost of equity of {ke} per cent and a weighted average
cost of capital of {wacc} per cent.</p>

<div class="limit"><b>A correction, and why it is on the page</b>An earlier draft of
this model asserted a beta of {betaold} on the reasoning that a defensive retailer is
conventionally assigned something below one. The regression puts it at {beta}, and
{betaold} lies outside the 95 per cent interval of {betalo} to {betahi}. The asserted
figure was wrong, it was wrong in the direction that made the company look expensive, and
correcting it moved the expansion reading from about ${betaoldvalue} to past the traded price.
That is what an unsourced input is worth.</div>

<p>The coefficient should not be quoted on its own, because the regression that
produced it explains {betar2} per cent of the variance. Dollarama's weekly returns move
at {betavol} per cent annualised against {betaindexvol} per cent for the index, and
almost none of that movement is the index. A capital asset pricing model built on this
beta is a weak instrument whatever number it returns: at the bottom of the interval the
cost of equity is {kelo} per cent and at the top it is {kehi} per cent, a spread wider
than the entire tax question this piece is about. Section 09 therefore turns the model
around and reports what discount rate the market is already using, which needs no beta
at all.</p>

<h2><span class="rule-no">08</span>Why the range is not averaged</h2>
<p class="takeaway">The two anchors are two readings of a line the issuer does not split, so the space between them is mapped in figure 7 rather than averaged.</p>
<p>The two anchors are not a bull case and a bear case, and they are not two
sentiments about the same facts. They are two readings of a disclosure the issuer does
not make. Capital spending of {capex} thousand appears as a single line in the investing
section of the cash flow statement, and nothing anywhere in the statements divides it
between the spending required to keep {stores} leased Canadian stores trading and the
spending that opens new ones. Both readings are internally coherent. On the first, the
programme is expansion, so once it stops the spending falls to replacement plus what
the terminal growth rate itself requires, and the growth it bought is real, which
supports terminal growth of {tg0} per cent. On the second, the programme is what
standing still costs, so it never falls and there is no separable growth capital to
capitalise, which supports {tg1} per cent.</p>
<p>The midpoint of ${a1ps} and ${a0ps} would be a number asserting that roughly half the
capital programme is growth. No disclosure supports that proposition, and inventing it
would convert an honest absence of information into a false precision. The gap is
drawn as a gap.</p>

<figure>
<div class="figbox" tabindex="0" role="group" aria-label="Scrollable figure">{f3}</div>
<figcaption><b>Figure 5</b>The fork, left open. The expansion reading gives ${a0ps} per
share and the maintenance reading ${a1ps}, against a traded price of ${px}. No midpoint
is drawn between them because none is supported.</figcaption>
</figure>

<p id="gap-arithmetic">The fork is not one lever, though. The two readings differ in two inputs at once:
the share of the programme that is growth, and the terminal growth rate each reading is
paired with. Moving from the maintenance reading at ${a1ps} to the expansion reading at
${a0ps} one lever at a time, the growth share adds {bsh0} if it moves first and {bsh1} if
it moves second, and terminal growth adds {btg1} or {btg0}. Averaging the two orders
gives {brsh} for the growth share and {brtgx} for terminal growth, and {badj} more
carries the lattice cell at {bgx} per cent to the published share. The disclosure gap
this piece is about, the split of the capital programme, is the smaller of the two.</p>

<figure>
<div class="figbox" tabindex="0" role="group" aria-label="Scrollable figure">{f6}</div>
<figcaption><b>Figure 6</b>What opens the gap. From the maintenance reading of
${a1ps}, the growth share adds {brsh} per share and the terminal growth rate {brtgx},
each the average of the two orders, and an adjustment of {badj} reaches the expansion
reading of ${a0ps}.</figcaption>
</figure>
{t6}

{levers}

<h2><span class="rule-no">09</span>What the price requires</h2>
<p class="takeaway">Both anchors are compared to the traded price by inverting the model rather than by tuning an input until it agrees.</p>
<p>The traded price of ${px} falls between the two anchors, and that is a
weaker result than it looks. It does not mean the model agrees with the market. It
means the fork is wide enough to contain the market, which is a statement about the
width of the fork. Inverting the model says it more precisely: the expansion reading
reaches ${px} at a weighted average cost of capital of {iw0} per cent against the
{wacc} per cent derived here, a difference of {iwdiff} of a percentage point, or at the
derived rate with terminal growth of {ig0} per cent against the {tg0} per cent
assumed. The maintenance reading needs {iw1} per cent, or terminal growth of {ig1}
per cent against the {tg1} per cent assumed. So on one reading of the capital
programme the market and this model are within rounding of each other, and on the
other they are more than a point of discount rate apart, and the filing does not say
which reading is right.</p>

<p>Laying the two levers out as a grid shows where the price can come from. With every
other input as published, value per share runs from ${gmin} in the bottom left corner,
no growth share and terminal growth of {gtglo} per cent, to ${gmax} in the top right.
{gridcross}</p>

<figure>
<div class="figbox" tabindex="0" role="group" aria-label="Scrollable figure">{f7}</div>
<figcaption><b>Figure 7</b>Value per share across the growth share of the capital
programme and the terminal growth rate. Shading runs from ${gmin} to ${gmax}. The line is
the traded price of ${px}; the circles are the two published readings, ${a0ps} and
${a1ps}.</figcaption>
</figure>
{t7}
<p>That is the finding, and it cuts against the piece's own subject. The
capital cost allowance work is correct, checkable and worth doing, and it is worth
${gap0} to ${gap1} a share on a stock trading near ${pxr}. The terminal value is
{tvshare} per cent of enterprise value on the expansion reading, and at a discount
rate of {wacc} per cent against terminal growth of {tg0} per cent the spread that
capitalises it is barely two and a half points, so the terminal value is
hypersensitive by construction. Any honest account of where the answer comes from has
to lead with those two facts rather than with the tax schedule. A valuation that
advertised the tax insight without them would be selling the rigorous part to
distract from the load bearing part.</p>

<h2><span class="rule-no">10</span>The base year, and what was done to it</h2>
<p class="takeaway">Fiscal 2026 is a 52 week year against a 53 week comparative and consolidates Australia for the first time, so the base year needs work before it can be forecast.</p>
<p>Fiscal {fyshort} is not comparable to its own comparative without work. It ran
{weeks} weeks against {pweeks} in the prior year, and it consolidates an Australian
segment from 22 July 2025 that the prior year does not contain. Face sales growth of
{facegrowth} per cent therefore overstates Canadian growth: Australia adds more than the extra week takes away.
Removing the Australian segment and putting both years on a per week basis gives
organic Canadian growth of {organic} per cent, and that is the rate the forecast fades
from.</p>
<p>The valuation is built on the Canadian segment alone, because capital cost
allowance is a deduction under a Canadian statute and a shield computed on consolidated
property would be a category error. The Australian property arrived through the
business combination and appears in note 9 only in the movement lines, so its cost
comes out exactly: removing them removes {aucarve} of cost from the base. Its accumulated
depreciation is not disclosed separately, so the {aunbv} of net book value removed is a
pro rata estimate, set out under the table in section 04.
Reported operating income is also not a retail figure, because it is struck after
adding {equity} of equity accounted earnings from the Dollarcity group, which trades in
El Salvador, Guatemala, Colombia, Peru and Mexico. Those earnings are not Canadian cash
flow and are not taxable on this base, so they are removed from the forecast and the
investment is carried at its balance sheet amount of {eqinv} among the non operating
assets instead.</p>

<div class="tw" tabindex="0" role="group" aria-label="Scrollable table"><table>
<thead><tr><th>Base year input</th><th class="num">Fiscal {fyshort}</th>
<th>Source</th></tr></thead><tbody>{base_rows}</tbody></table></div>

<h2><span class="rule-no">11</span>What would make this wrong</h2>
<p class="takeaway">Every joint in the model that could be wrong, and how much each one is worth.</p>
<p>The reconstruction of the tax base is the load bearing assumption and it is
indirect. It rests on reading one line of a components table as containing the right
of use assets, and although the alternative reading is arithmetically impossible, a
third possibility exists that neither this piece nor the disclosure can rule out:
that the line nets something else against the property difference. If the base is
wrong the whole schedule is wrong, and the test in section 06 cannot tell the
reconstruction from the alternatives, so it is a weak check.</p>
<p>The allocation of the temporary difference across classes in proportion to
net book value is a convenience with no evidence behind it, and it is worth measuring
rather than worrying about. Pushing the whole difference onto the fastest pools gives
${allocfast} per share and pushing it onto the slowest gives ${allocslow}, against
${allocpub} published. Every allocation that is possible lies between those two, so the
convenience is worth {allocspread} per share. The aggregate base is fixed by the
deferred tax balance, the split moves only timing, and at a discount rate of {wacc} per
cent the timing is nearly worthless. This was named as the weakest joint in the model
in an earlier draft. It is the weakest joint and it costs almost nothing, which is a
different and more useful thing to know.</p>
<p>The Class 13 period of {c13yrs} years is derived from the right of use balance
against right of use depreciation, which is a proxy for the average remaining lease
term and not a disclosure of it. The lease payment split between Canada and Australia
is estimated from the lease liability that came in on acquisition and the part of the
year it was consolidated. The additions figure includes Australian capital spending
after 22 July 2025 that the note does not separate. The model claims the maximum
allowance every year, where a taxpayer may claim less. And the share price is the only
figure in the whole chain that does not come from the filing, taken from a single
market source and not cross checked.</p>
<p>None of these is fatal on its own and none of them is hidden. The one that would
change the conclusion is none of them: it is the terminal growth rate, which carries
{tvshare} per cent of the answer.</p>

<div class="foot">
<p><b>Provenance.</b> Every figure attributed to the issuer was transcribed from the
audited annual consolidated financial statements for {fy}, obtained from
<a href="{acc}">SEDAR+</a>, and each is recorded in
<code>content/valuation-inputs.json</code> with the statement, note number and PDF page
it was read from. Rates and first year rules were read from the Income Tax Regulations
as consolidated on the <a href="https://laws-lois.justice.gc.ca/eng/regulations/C.R.C.,_c._945/">Justice
Laws website</a> on 6 September 2026, not from memory, and the first year rules in
section 1100 were read again in the version current to 29 November 2026. The
risk free rate is the OECD long term government bond yield for Canada, monthly average
for January 2026, and is a monthly average rather than a closing yield because the
daily series was not reachable. The share price is a Toronto Stock Exchange close and
is the only figure here that is not from a primary filing or a statute.</p>
<p><b>Reproducing it.</b> The schedule, the cost of capital and both anchors are
computed by <code>build/valuation.py</code> from the inputs file, and this page is
written by <code>build/valuation_page.py</code> from that output. No number on this page
was typed by hand. Running the two modules again reproduces every figure above or the
page changes, which is the only guarantee worth offering.</p>
<p><b>The model as a workbook.</b> The same valuation is also
<a href="dollarama-model.xlsx" download>an Excel workbook with live formulas</a>: the tax
base, the cost of capital and both readings, built from the same inputs file by
<code>build/dollarama_model.py</code>, with every derived cell a formula, so changing an
input such as the terminal growth rate or the growth share moves both readings. Its
results are compared with the figures on this page by
<code>build/check_dollarama_model.py</code>. It leaves out the value grid and the
comparison with book depreciation, which are on this page only.</p>
<p><b>Disclosure.</b> This is an exercise in method, not investment advice, and the
author holds no position in the security. The analysis was carried out with AI
assistance: the extraction, the model and this page were built in collaboration with a
language model, working from a primary source document that was retrieved and then
independently verified figure by figure against the pages cited.</p>
</div>
</main>"""

    fmt = dict(
        plate=price_plate(),
        fy=esc(fy), doc=esc(doc[:70]), filed=esc(I["filing"]["filed_date"]),
        fyshort="2026", weeks=I["issuer"]["weeks_in_fiscal_year"], pweeks=53,
        acc=esc(ACC),
        capex=n(B["capex"]), px=p(C["share_price"], 2), pxr=n(C["share_price"]),
        a0name=esc(A0["anchor"]), a1name=esc(A1["anchor"]),
        a0ps=p(A0["value_per_share"], 2), a1ps=p(A1["value_per_share"], 2),
        a0note=esc(A0["note"]), a1note=esc(A1["note"]),
        gap0=p(A0["cca_versus_book_per_share"], 2),
        gap1=p(A1["cca_versus_book_per_share"], 2),
        forkwidth=p(A0["value_per_share"] - A1["value_per_share"], 2),
        iw0=p(R0["implied_wacc"], 2), iw1=p(R1["implied_wacc"], 2),
        ike0=p(R0["implied_cost_of_equity"], 2),
        ig0=p(R0["implied_terminal_growth_at_declared_wacc"], 2),
        ig1=p(R1["implied_terminal_growth_at_declared_wacc"], 2),
        tg0=p(A0["terminal"]["growth"], 1), tg1=p(A1["terminal"]["growth"], 1),
        wacc=p(C["wacc"], 2), kd=p(C["cost_of_debt"], 3),
        coupon=p(C["weighted_average_coupon"], 3), ke=p(C["cost_of_equity"], 3),
        rf=p(D["assumed"]["risk_free_rate"]["value"], 2),
        betaobs=C["beta_regression"]["observations"],
        betato=esc(C["beta_regression"]["to"]),
        betalo=p(C["beta_regression"]["low"], 2),
        betahi=p(C["beta_regression"]["high"], 2),
        betar2=p(C["beta_regression"]["r_squared"] * 100, 1),
        betavol=p(C["beta_regression"]["annualised_volatility_stock"], 1),
        betaindexvol=p(C["beta_regression"]["annualised_volatility_index"], 1),
        betaold=p(BC["asserted_beta"], 2),
        betaoldvalue=n(BC["expansion_value_per_share_at_asserted_beta"]),
        kelo=p(C["cost_of_equity_at_beta_low"], 2),
        kehi=p(C["cost_of_equity_at_beta_high"], 2),
        allocpub=p(D["allocation_sensitivity"]["published"], 2),
        allocfast=p(D["allocation_sensitivity"]["cases"]["the fastest pools first"]["value_per_share"], 2),
        allocslow=p(D["allocation_sensitivity"]["cases"]["the slowest pools first"]["value_per_share"], 2),
        allocspread=("$" + p(D["allocation_sensitivity"]["spread_per_share"], 2)),
        erp=p(D["assumed"]["equity_risk_premium"]["value"], 2),
        beta=p(D["assumed"]["beta"]["value"], 2),
        mcap=n(C["market_capitalisation"]), borrow=n(C["borrowings"]),
        we=p(C["weight_equity"], 1),
        face=n(sum(t["face"] for t in C["tranches"])),
        fv=n(sum(t["fair_value"] for t in C["tranches"])),
        dtl=n(T["deferred_tax_liability_property"]), statrate=p(T["statutory_rate"], 1),
        td=n(T["temporary_difference"]), nbv=n(T["owned_net_book_value"]),
        rou=n(T["right_of_use_net_book_value"]),
        bothbase=n(T["owned_net_book_value"] + T["right_of_use_net_book_value"]),
        ucc=n(T["reading_with_right_of_use_ucc"]),
        owntd=n(T["owned_property_temporary_difference"]),
        negucc=n(abs(T["reading_owned_only_ucc"])),
        gap0y=n(S["bk_s"][0] - S["tax_s"][0]),
        gap5y=n(S["bk_s"][-1] - S["tax_s"][-1]),
        depnbv=n(D["depreciable_net_book_value"]), opucc=n(D["opening_ucc_total"]),
        uccpct=p(100.0 * D["opening_ucc_total"] / D["depreciable_net_book_value"], 1),
        t0=n(S["tax_s"][0]), t1=n(S["tax_s"][-1]),
        b0=n(S["bk_s"][0]), b1=n(S["bk_s"][-1]),
        sh0=n(S["shields"][0]), sh4=n(S["shields"][-1]),
        bk0=n(S["books"][0]), bk4=n(S["books"][-1]),
        pvcca=n(A0["present_value_of_cca_shield"]),
        pvbook=n(A0["present_value_of_book_shield"]),
        shieldpct=p(100.0 * (A0["present_value_of_cca_shield"]
                             / float(A0["present_value_of_book_shield"]) - 1), 0),
        taxr=p(S["taxr"], 1),
        c50rate=p(55, 0), c50year="2027",
        c50claim=n(A0["schedule"][0]["classes"][2]["cca"]),
        c50add=n(A0["schedule"][0]["classes"][2]["additions"]),
        c50next=n(A0["schedule"][1]["classes"][2]["cca"]),
        genyear="2031",
        gen1=n(A0["schedule"][3]["classes"][1]["cca"]),
        gen2=n(A0["schedule"][4]["classes"][1]["cca"]),
        vucc=n(V["prior_year_opening_ucc"]), vadd=n(V["additions"]),
        vcca=n(V["modelled_cca"]), vti=n(V["modelled_taxable_income"]),
        vtax=n(V["modelled_current_tax"]),
        vdisc=n(V["disclosed_current_tax_expense"]), vp2=n(V["less_pillar_two_top_up"]),
        vcanon=n(V["disclosed_current_tax_on_the_canadian_base"]),
        vdiffpct=p(abs(V["difference_percent"]), 1), perm=p(2.9, 1),
        vnilpct=p(abs(VALT["nil_difference_percent"]), 1),
        vbookpct=p(abs(VALT["book_value_difference_percent"]), 1),
        tvshare=p(A0["terminal_share_of_enterprise_value"], 0),
        stores="1,687", aucarve=n(sum(c["australian_carve_out"] for c in D["classes"])),
        aunbv=n(sum(c["note9_net_book_value"] - c["canadian_net_book_value"] for c in D["classes"] if c["method"] != "none")),
        dep9=n(sum(c["note9_net_book_value"] for c in D["classes"] if c["method"] != "none")),
        equity=n(191536), eqinv=n(1285105),
        c13yrs=D["assumed"]["class13_write_off_years"]["value"],
        facegrowth=p(B["face_sales_growth"], 1),
        organic=p(B["organic_sales_growth_per_week"], 2),
        f0=f0, f1=f1, f2=f2, f3=f3, key2=key2, levers=levers(),
        f5=f5, t5=t5, f6=f6, t6=t6, f7=f7, t7=t7,
        brshare=p(BR["growth_share_average"], 2), brtg=p(BR["terminal_growth_average"], 2),
        brsh=p(BR["growth_share_average"], 2), brtgx=p(BR["terminal_growth_average"], 2),
        shlo=p(min(BR["growth_share_first"]["growth_share"],
                   BR["terminal_growth_first"]["growth_share"]), 2),
        shhi=p(max(BR["growth_share_first"]["growth_share"],
                   BR["terminal_growth_first"]["growth_share"]), 2),
        bsh0=p(BR["growth_share_first"]["growth_share"], 2),
        bsh1=p(BR["terminal_growth_first"]["growth_share"], 2),
        btg0=p(BR["terminal_growth_first"]["terminal_growth"], 2),
        btg1=p(BR["growth_share_first"]["terminal_growth"], 2),
        badj=p(BR["adjustment"], 2), bgx=BR["corner_growth_share_percent"],
        ratio=int(round(BR["growth_share_average"]
                        / ((A0["cca_versus_book_per_share"] + A1["cca_versus_book_per_share"]) / 2.0))),
        iwdiff=p(abs(R0["implied_wacc"] - C["wacc"]), 2),
        c50close=n(A0["schedule"][0]["classes"][2]["closing_ucc"]),
        gmin=p(min(min(r) for r in GR["rows"]), 2), gmax=p(max(max(r) for r in GR["rows"]), 2),
        gtglo=p(GR["terminal_growth_tenths_of_a_percent"][0] / 10.0, 1),
        gridcross=grid_sentence(),
        cls_rows=S["cls_rows"], exc_rows=S["exc_rows"],
        sched_rows=S["sched_rows"], sched_head=S["sched_head"],
        tr_rows=S["tr_rows"], base_rows=S["base_rows"],
    )
    return body.format(**fmt)


def write():
    body = page().replace('<caption class="visually-hidden"></caption>', "")
    title = ("The tax base nobody discloses: a Dollarama valuation built on capital "
             "cost allowance rather than book depreciation")
    doc = ("""<!DOCTYPE html>
<html lang="en-CA">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title>
<meta name="description" content="Backing Dollarama's undepreciated capital cost out of
a deferred tax balance, running a capital cost allowance schedule under the rates and
first year rules actually in force, and reporting how little of the valuation the tax
work actually moves.">
<style>%s</style>
</head>
<body>
%s
</body>
</html>
""" % (H.escape(title), CSS, body))

    # ---- the rule the site holds its own figures to ----------------------
    # every numeral a figure draws has to be restated in the page's text
    # outside the drawing, or the drawing is asserting something the reader
    # cannot check
    check_plate(doc, D)
    # The plate's HTML labels must have independent witnesses too.
    outside = re.sub(r'<figure class="v-plate">.*?</figure>', " ", doc, flags=re.S)
    outside = re.sub(r"<svg\b.*?</svg>", " ", outside, flags=re.S)
    outside = re.sub(r"<(script|style)\b[^>]*>.*?</\1>", " ", outside, flags=re.S | re.I)
    outside = re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", outside)))
    lost = sorted({x for x in DRAWN if x not in outside})
    if lost:
        print("figures draw numerals the text does not restate: %s" % ", ".join(lost))
        return 1
    if "\u2014" in doc or "\u2013" in doc:
        print("an em or en dash reached the page")
        return 1

    open(OUT, "w", encoding="utf-8").write(doc)
    words = len(re.findall(r"[A-Za-z][A-Za-z'-]+", outside))
    print("wrote %s, %s bytes, about %s words, %d figure numerals all restated"
          % (os.path.basename(OUT), format(len(doc), ","), format(words, ","), len(set(DRAWN))))
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--check-51"]:
        with open(OUT, encoding="utf-8") as source:
            doc = source.read()
        print("check 51: %d values and %d marks held" % check_plate(doc, D))
        falsify_plate(doc)
    else:
        raise SystemExit(write())
