# -*- coding: utf-8 -*-
"""Write disappearing-exception.html and disappearing-exception.csv from
content/exception-case.json.

An inventory test on a synthetic file: which products sit in stock at an
average cost above their average selling price? The file is generated from a
seed, and the same test is run four ways: every price line counted equally or
weighted by its units, and the averages rounded to the cent before they are
compared or not at all. Averages are exact fractions, so no difference on the
page is floating-point noise.

The page is written as an audit workpaper: objective, population, procedure,
four-method results, a multi-stage reconciliation, materiality and
rounding-cutoff sensitivity, a modeled net-realizable-value screen, and the
auditor's judgment. Materiality and the cost-to-sell rate are declared
modeled assumptions in the content file.

The module refuses a file that no longer shows what the page says: rounding
early drops at least one product from each list and adds none (rounding keeps
order, so it never can), and weighting changes which products are listed.

Check 65 in build/build_site.py generates the file again and refuses the build
when the page or the CSV differs.

Run:  python3 build/exception_case.py
"""
import json, math, os, random
from fractions import Fraction
import case_page as cp
from case_page import esc, num

PAGE = "disappearing-exception.html"
CSV = "disappearing-exception.csv"
TITLE = "The disappearing exception"
DATA = os.path.join(cp.ROOT, "content", "exception-case.json")
WHO = "exception_case"
METHODS = (("plain", 0), ("plain", 1), ("units", 0), ("units", 1))
WEIGH = {"plain": "Every line equally", "units": "Weighted by units"}
ROUND = {0: "At the end", 1: "Each average first"}


# The page's own voice, laid over the shared shell's stylesheet (which
# build/case_page.py owns and two other pages share). write() keeps this block
# directly after the shell's and stale() holds the page to it.
OWN_START = '<style id="exception-case">'
OWN = OWN_START + r"""
/* Grounds and inks are the site's own tokens, copied from site.css (this page
   does not load it), so it sits on the home page's ground in both themes. */
:root{
  --paper:#faf9f6;--panel:#f2f0e9;--panel-2:#ebe8df;
  --ink:#16150f;--ink-2:#55524a;--ink-3:#66635a;
  --rule:#ddd9cf;--rule-strong:#bfb9aa;--edge:#8a847c;
  --accent:#14509b;--accent-2:#1a5fb4;--tool:#0f6b58;--selection:#cfe0f6;
  --serif:"SourceSerif4","Iowan Old Style",Georgia,serif;
}
@media (prefers-color-scheme:dark){
  :root:not([data-theme="light"]){
    --paper:#0d0e11;--panel:#15161a;--panel-2:#1c1d22;
    --ink:#f3f3f0;--ink-2:#b9bbc1;--ink-3:#8f929a;
    --rule:#26282d;--rule-strong:#3c3e45;--edge:#6f727b;
    --accent:#8fb6ee;--accent-2:#b2ccf5;--tool:#4fc4a6;--selection:#223b5c;
  }
}
:root[data-theme="dark"]{
  --paper:#0d0e11;--panel:#15161a;--panel-2:#1c1d22;
  --ink:#f3f3f0;--ink-2:#b9bbc1;--ink-3:#8f929a;
  --rule:#26282d;--rule-strong:#3c3e45;--edge:#6f727b;
  --accent:#8fb6ee;--accent-2:#b2ccf5;--tool:#4fc4a6;--selection:#223b5c;
}

/* Labels: sentence case Inter. */
.cm-wrap{font-variant-numeric:lining-nums}
.cm-kicker,.cm-rail,.cm-rail b{font-family:inherit;font-size:.875rem;letter-spacing:0;text-transform:none}
.cm-kicker{font-size:.95rem}
.cm-rail{color:var(--ink-3)}
.cm-rail b{color:var(--ink)}
.cm-tblwrap th,.cm-tblwrap thead th{font-family:inherit;font-size:.8125rem;letter-spacing:0;text-transform:none}
.cm-tblwrap td.num{font-family:inherit;font-size:.92rem}

/* Headlines and large figures in the serif. */
.cm-sec h2{font-family:var(--serif);font-weight:400;font-size:clamp(1.8rem,3.6vw,2.4rem);line-height:1.1;letter-spacing:-.022em}
.cp-big{font-family:var(--serif);font-weight:400;font-size:clamp(3rem,7vw,4.6rem);line-height:1;letter-spacing:-.03em;margin:4px 0 10px}

/* Lines and space, not boxes. */
header.cm-mast,.cm-sec{border-color:var(--rule)}
.cp-note{background:none;border:0;border-top:1px solid var(--rule-strong);padding:16px 0 0}
.cp-set button{border-radius:0}
@media (max-width:40rem){
.cm-tblwrap thead th{font-size:.75rem}
.cm-tblwrap td.num{font-size:.8125rem}
}
""" + cp.CSS_END


def load():
    return json.load(open(DATA, encoding="utf-8"))


def _hold(ok, why):
    if not ok:
        raise SystemExit("%s: %s" % (WHO, why))


def generate(d):
    """Products with their stock, cost lines and selling lines. Prices are
    whole cents. Only random.random() is drawn on, which is stable across
    Python versions."""
    rng = random.Random(d["seed"])
    pick = lambda lo, hi: lo + int(rng.random() * (hi - lo + 1))
    lo, hi = d["cost_range"]
    out = []
    for i in range(1, d["products"] + 1):
        base = int(round(math.exp(math.log(lo) + rng.random() * (math.log(hi) - math.log(lo)))))
        kind = rng.random() * 100
        near = kind < d["near_share"]
        split = not near and kind < d["near_share"] + d["split_share"]
        mark = (0.995 + 0.012 * rng.random()) if near else 1.06 + 0.4 * rng.random()
        costs, sells = [], []
        for _ in range(pick(3, 6)):
            wob = 1 + (rng.random() - 0.5) * (0.01 if near else 0.06)
            costs.append([pick(5, 60), max(1, int(round(base * wob)))])
        for _ in range(pick(3, 7)):
            wob = 1 + (rng.random() - 0.5) * (0.01 if near else 0.06)
            sells.append([pick(1, 40), max(1, int(round(base * mark * wob)))])
        if split:
            # one large late purchase at a higher cost, and one large
            # clearance sale: lines a plain average gives the same say as any
            costs.append([pick(300, 600), int(round(base * (1.15 + 0.15 * rng.random())))])
            sells.append([pick(200, 400), int(round(base * (0.9 + 0.15 * rng.random())))])
        out.append({"id": "P%02d" % i, "stock": pick(20, 900), "cost": costs, "sell": sells})
    return out


def _avg(lines, how):
    if how == "plain":
        return Fraction(sum(p for _u, p in lines), len(lines))
    return Fraction(sum(u * p for u, p in lines), sum(u for u, _p in lines))


def _cent(x):
    """To the nearest cent, halves up."""
    return Fraction(math.floor(x + Fraction(1, 2)))


def run(products, how, early):
    """The products the test lists under one method, with the cents at stake."""
    out = {}
    for p in products:
        c, s = _avg(p["cost"], how), _avg(p["sell"], how)
        if early:
            c, s = _cent(c), _cent(s)
        if c > s:
            out[p["id"]] = {"cost": c, "sell": s, "gap": c - s, "cents": (c - s) * p["stock"]}
    return out


def dollars(cents):
    """Cents, possibly a fraction of one, as dollars and cents."""
    n = int(_cent(cents))
    return "$%s.%02d" % (format(n // 100, ","), n % 100)


def price(cents, dp=4):
    return "$" + format(float(cents) / 100.0, ".%df" % dp)


def facts(d=None):
    d = d or load()
    P = generate(d)
    res = {m: run(P, *m) for m in METHODS}
    tot = {m: sum((x["cents"] for x in r.values()), Fraction(0)) for m, r in res.items()}
    for how in WEIGH:
        late, early = set(res[(how, 0)]), set(res[(how, 1)])
        _hold(early <= late, "rounding early added a product to the list, which rounding cannot do")
        _hold(late - early, "rounding early no longer drops a product from the %s list" % how)
    plain, units = set(res[("plain", 0)]), set(res[("units", 0)])
    _hold(units - plain and plain - units, "weighting no longer changes the list in both directions")
    by = {p["id"]: p for p in P}
    lost = sorted(plain - set(res[("plain", 1)]))
    # the product rounding hides whose stock makes the most of it, and the
    # one weighting finds with the most at stake
    hid = max(lost, key=lambda k: (res[("plain", 0)][k]["cents"], k))
    found = max(units - plain, key=lambda k: (res[("units", 0)][k]["cents"], k))
    wp = workpaper(d, P, res, tot)
    return {"d": d, "P": P, "by": by, "res": res, "tot": tot, "lost": lost, "hid": hid, "found": found,
            "gone": sorted(plain - units), "new": sorted(units - plain),
            "lines": sum(len(p["cost"]) + len(p["sell"]) for p in P), "wp": wp}


def workpaper(d, P, res, tot):
    """Stages, materiality, rounding bands and a modeled NRV screen.
    Called only after the four-method holds, so a seed that hides nothing
    still fails on the original rounding check."""
    _hold("materiality_dollars" in d and "nrv_cost_to_sell_percent" in d,
          "the workpaper assumptions are missing from the content file")
    mat = Fraction(int(d["materiality_dollars"]) * 100)
    cts = Fraction(int(d["nrv_cost_to_sell_percent"]), 100)
    bands = [Fraction(str(x)) for x in d["rounding_bands_cents"]]
    report = res[("units", 0)]
    stock_units = sum(p["stock"] for p in P)
    stock_at_cost = sum((_avg(p["cost"], "units") * p["stock"] for p in P), Fraction(0))
    # stage amounts, all on the weighted unrounded method unless named
    above_mat = {k: v for k, v in report.items() if v["cents"] >= mat}
    below_mat = {k: v for k, v in report.items() if v["cents"] < mat}
    rounded = res[("units", 1)]
    # modeled NRV: weighted average selling price less the declared cost to sell
    nrv = {}
    for p in P:
        cost = _avg(p["cost"], "units")
        sell = _avg(p["sell"], "units")
        nrv_px = sell * (1 - cts)
        if cost > nrv_px:
            nrv[p["id"]] = {"cost": cost, "sell": sell, "nrv": nrv_px,
                            "gap": cost - nrv_px, "cents": (cost - nrv_px) * p["stock"]}
    nrv_tot = sum((x["cents"] for x in nrv.values()), Fraction(0))
    # rounding-cutoff: products whose unrounded weighted gap is inside each band
    band_rows = []
    for b in bands:
        hit = []
        for p in P:
            gap = _avg(p["cost"], "units") - _avg(p["sell"], "units")
            if abs(gap) < b:
                hit.append(p["id"])
        band_rows.append({"band": b, "ids": sorted(hit), "n": len(hit)})
    # products early rounding drops from the weighted list, with the gap
    dropped = sorted(set(report) - set(rounded))
    # tie-out: listed amounts add to the reported total
    listed_sum = sum((report[k]["cents"] for k in report), Fraction(0))
    _hold(listed_sum == tot[("units", 0)], "the weighted list does not foot to its total")
    mat_sum = sum((above_mat[k]["cents"] for k in above_mat), Fraction(0))
    below_sum = sum((below_mat[k]["cents"] for k in below_mat), Fraction(0))
    _hold(mat_sum + below_sum == listed_sum, "materiality split does not foot to the weighted total")
    return {
        "mat": mat, "cts": cts, "stock_units": stock_units, "stock_at_cost": stock_at_cost,
        "above_mat": above_mat, "below_mat": below_mat, "mat_sum": mat_sum, "below_sum": below_sum,
        "nrv": nrv, "nrv_tot": nrv_tot, "bands": band_rows, "dropped": dropped,
        "plain_n": len(res[("plain", 0)]), "units_n": len(report),
        "rounded_n": len(rounded), "mat_n": len(above_mat), "nrv_n": len(nrv),
    }


def csv_text(f=None):
    f = f or facts()
    rows = ["product,stock_units,line_type,units,price_dollars"]
    for p in f["P"]:
        for kind, ls in (("cost", p["cost"]), ("selling price", p["sell"])):
            rows += ["%s,%d,%s,%d,%.2f" % (p["id"], p["stock"], kind, u, c / 100.0) for u, c in ls]
    return "\n".join(rows) + "\n"


def _names(ks):
    ks = list(ks)
    return ks[0] if len(ks) == 1 else ", ".join(ks[:-1]) + " and " + ks[-1]


def _result(f, m):
    r, (how, early) = f["res"][m], m
    top = sorted(r, key=lambda k: (-r[k]["cents"], k))
    rows = "".join('<tr><th scope="row">%s</th><td class="num">%s</td><td class="num">%s</td><td class="num">%s</td><td class="num">%s</td></tr>'
                   % (k, price(r[k]["cost"], 2 if early else 4), price(r[k]["sell"], 2 if early else 4), num(f["by"][k]["stock"]), dollars(r[k]["cents"]))
                   for k in top)
    return (f'<div class="cp-res" id="r-{how}-{early}"><h3>{WEIGH[how]}, rounded {"before comparing" if early else "only at the end"}</h3>'
            f'<p class="cp-big">{dollars(f["tot"][m])}</p><p>{len(r)} of {len(f["P"])} products listed.</p>'
            f'<div class="cm-tblwrap"><table><caption>Products with an average cost above their average selling price</caption><thead><tr><th scope="col">Product</th>'
            f'<th scope="col" class="num">Cost</th><th scope="col" class="num">Price</th><th scope="col" class="num">Stock</th><th scope="col" class="num">Amount</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div></div>')


def region(d=None):
    """The generated region of the page, exactly as check 65 expects it."""
    f = facts(d)
    P, res, tot = f["P"], f["res"], f["tot"]
    n = len(P)
    lo, hi = min(tot.values()), max(tot.values())

    def group(name, legend, opts):
        return '<fieldset><legend>%s</legend>%s</fieldset>' % (legend, "".join(
            '<button type="button" data-%s="%s" aria-pressed="%s">%s</button>' % (name, k, "true" if i == 0 else "false", t)
            for i, (k, t) in enumerate(opts)))
    s1 = ('<p class="cm-lede">Take each product&#8217;s cost lines and selling price lines, average each set, and list the product if cost is higher. Multiply the gap by the units in stock. Two choices are left open, and both look harmless.</p>\n'
          '<div class="cp-set" id="set" hidden>' + group("how", "How to average", WEIGH.items()) + group("early", "When to round to the cent", ROUND.items())
          + '</div>\n<div id="results" aria-live="polite">' + "\n".join(_result(f, m) for m in METHODS) + "</div>")

    rows = "".join('<tr><th scope="row">%s</th><td>%s</td><td class="num">%d</td><td class="num">%s</td></tr>'
                   % (WEIGH[h], ROUND[e], len(res[(h, e)]), dollars(tot[(h, e)])) for h, e in METHODS)
    a = res[("plain", 0)][f["hid"]]
    ph = f["by"][f["hid"]]
    b = res[("units", 0)][f["found"]]
    pf = f["by"][f["found"]]
    plain_c, plain_s = _avg(pf["cost"], "plain"), _avg(pf["sell"], "plain")
    bc, bs = max(pf["cost"], key=lambda x: x[0]), max(pf["sell"], key=lambda x: x[0])
    uc, us = sum(u for u, _c in pf["cost"]), sum(u for u, _c in pf["sell"])
    s2 = (f'<div class="cm-tblwrap"><table><caption>One file, four answers</caption><thead><tr><th scope="col">Averaging</th><th scope="col">Rounding</th><th scope="col" class="num">Products</th><th scope="col" class="num">Amount</th></tr></thead><tbody>{rows}</tbody></table></div>'
          f'\n<h3>Rounding early hides products</h3>\n<p>{f["hid"]} has an average cost of {price(a["cost"])} and an average price of {price(a["sell"])}. Round both to the cent and they are the same {price(_cent(a["cost"]), 2)}, so it leaves the list. On {num(ph["stock"])} units the gap was worth {dollars(a["cents"])}. '
          f'With lines counted equally, rounding first drops {_names(f["lost"])}.</p>'
          '\n<p>It only ever works in that direction. Rounding keeps two numbers in order or makes them equal, so it can remove a product from the list and never add one. The amounts on the products that stay can move either way, but the list can only get shorter.</p>'
          f'\n<h3>Weighting changes who is on the list</h3>\n<p>{f["found"]} passes when every line counts equally: cost averages {price(plain_c, 2)} and price {price(plain_s, 2)}. But {num(bc[0])} of the {num(uc)} units bought came in at {price(bc[1], 2)}, and {num(bs[0])} of the {num(us)} sold went for {price(bs[1], 2)}. Weighted by units, cost is {price(b["cost"], 2)}, price is {price(b["sell"], 2)}, and {dollars(b["cents"])} is in question.</p>'
          f'\n<p>Weighting adds {_names(f["new"])} to the list and removes {_names(f["gone"])}.</p>')
    best = ("units", 0)
    s3 = (f'<p>Carry forward the weighted result with no early rounding: {len(res[best])} products and {dollars(tot[best])}. Weighted average cost under IAS 2 uses the units behind each price, so a line for {num(bc[0])} units should not count the same as a line for five. Rounding belongs in the last step. Write the method beside the number, because a reader who reruns the test another way will get a different total.</p>'
          '\n<p>It is a list of leads, not a write-down. Three questions come first:</p>'
          '\n<ul><li>Is the cost field really cost? Match a sample to supplier invoices. If cost and price nearly agree across many products, the field may hold a list price.</li>'
          '<li>What will the stock sell for now? Inventory is carried at the lower of cost and net realizable value, which looks ahead to the expected selling price less the costs to finish and sell. An average of past prices only hints at it.</li>'
          '<li>Which gaps are too small to matter? Decide that with a threshold set in planning, before the result is known, not by rounding.</li></ul>')
    prow = "".join('<tr><th scope="row">%s</th><td class="num">%s</td><td class="num">%s</td><td class="num">%s</td><td class="num">%s</td><td class="num">%s</td></tr>'
                   % ((p["id"], num(p["stock"])) + tuple(price(_avg(p[k], h)) for h in ("plain", "units") for k in ("cost", "sell"))) for p in P)
    s4 = (f'<p>{n} products, {f["lines"]} price lines and every stock count were generated by a short program from a fixed seed, so anyone can make the same file again. Some products were given costs and prices that nearly meet, and some were given one large purchase and one large clearance sale. That is why the test finds so much here. The seed was also chosen because its file shows every effect at once, and most seeds do not. The size of the differences says nothing about a real company.</p>'
          f'\n<p><a href="{CSV}">Download the price lines (CSV)</a></p>'
          f'\n<details class="cp-more"><summary>Every product&#8217;s averages, to a hundredth of a cent</summary><div class="cm-tblwrap"><table><caption>Average cost and selling price, both ways</caption><thead><tr><th scope="col">Product</th><th scope="col" class="num">Stock</th><th scope="col" class="num">Cost, equal</th><th scope="col" class="num">Price, equal</th><th scope="col" class="num">Cost, weighted</th><th scope="col" class="num">Price, weighted</th></tr></thead><tbody>{prow}</tbody></table></div></details>')
    W = f["wp"]
    mat_d = dollars(W["mat"])
    cts_pct = int(f["d"]["nrv_cost_to_sell_percent"])
    pop_cost_lines = sum(len(p["cost"]) for p in P)
    pop_sell_lines = sum(len(p["sell"]) for p in P)
    s5 = (f'<p class="cm-lede">This is the working paper for the test above. The data are synthetic. The procedures, the tie-outs and the judgment are the ones an inventory file would carry.</p>'
          f'\n<h3>Objective</h3>\n<p>Identify products whose carrying cost sits above the price the stock has been selling for, quantify the gap on units in stock, and decide which of those gaps survive a stated materiality threshold and a modeled lower-of-cost-and-net-realizable-value screen. The paper does not propose a write-down. It records what the test found and what a reviewer still has to ask.</p>'
          f'\n<h3>Population</h3>\n<p>{n} products, {pop_cost_lines} cost lines, {pop_sell_lines} selling-price lines, {num(W["stock_units"])} units in stock. Stock at weighted average cost foots to {dollars(W["stock_at_cost"])}. Every line is in <a href="{CSV}">the downloadable file</a>. The seed is {f["d"]["seed"]}.</p>'
          f'\n<h3>Procedure</h3>\n<ol><li>Generate the file from the seed and refuse a file that no longer shows the four-method effects.</li>'
          f'<li>Run the cost-above-price test four ways: equal or unit-weighted averages, rounded at the end or rounded before the comparison.</li>'
          f'<li>Carry forward the unit-weighted, unrounded list: {W["units_n"]} products and {dollars(tot[("units", 0)])}.</li>'
          f'<li>Reconcile that list through rounding, materiality and a modeled NRV screen, footing each stage.</li>'
          f'<li>Record the judgment: method, threshold, and the questions that come before any write-down.</li></ol>')
    rec_rows = (
        f'<tr><th scope="row">1. Population</th><td class="num">{n}</td><td class="num">{num(W["stock_units"])}</td><td class="num">{dollars(W["stock_at_cost"])}</td><td>Stock at weighted average cost</td></tr>'
        f'<tr><th scope="row">2. Equal averages, round at the end</th><td class="num">{len(res[("plain", 0)])}</td><td class="num"></td><td class="num">{dollars(tot[("plain", 0)])}</td><td>Leads only; lines count equally</td></tr>'
        f'<tr><th scope="row">3. Equal averages, round first</th><td class="num">{len(res[("plain", 1)])}</td><td class="num"></td><td class="num">{dollars(tot[("plain", 1)])}</td><td>Rounding dropped {len(f["lost"])} products</td></tr>'
        f'<tr><th scope="row">4. Weighted, round at the end</th><td class="num">{W["units_n"]}</td><td class="num"></td><td class="num">{dollars(tot[("units", 0)])}</td><td>Carried-forward list</td></tr>'
        f'<tr><th scope="row">5. Weighted, round first</th><td class="num">{len(res[("units", 1)])}</td><td class="num"></td><td class="num">{dollars(tot[("units", 1)])}</td><td>Rounding dropped {_names(W["dropped"]) if W["dropped"] else "none"}</td></tr>'
        f'<tr><th scope="row">6. Weighted list at or above {mat_d}</th><td class="num">{W["mat_n"]}</td><td class="num"></td><td class="num">{dollars(W["mat_sum"])}</td><td>Modeled materiality</td></tr>'
        f'<tr><th scope="row">7. Weighted list below {mat_d}</th><td class="num">{len(W["below_mat"])}</td><td class="num"></td><td class="num">{dollars(W["below_sum"])}</td><td>Below the modeled threshold</td></tr>'
        f'<tr><th scope="row">8. Modeled NRV screen</th><td class="num">{W["nrv_n"]}</td><td class="num"></td><td class="num">{dollars(W["nrv_tot"])}</td><td>Cost above modeled NRV</td></tr>'
    )
    s6 = (f'<p>Each stage starts from the same {f["lines"]} price lines. The carried-forward total is the weighted, unrounded list. Stages 6 and 7 split that list at the modeled threshold and must add back to it. Stage 8 is a different test: it asks whether cost exceeds a modeled net realizable value, not whether cost exceeds the average of past prices.</p>'
          f'\n<div class="cm-tblwrap"><table><caption>Multi-stage reconciliation of the inventory exception</caption><thead><tr><th scope="col">Stage</th><th scope="col" class="num">Products</th><th scope="col" class="num">Stock units</th><th scope="col" class="num">Amount</th><th scope="col">Note</th></tr></thead><tbody>{rec_rows}</tbody></table></div>'
          f'\n<p>Tie-out: the {W["units_n"]} products on the carried-forward list add to {dollars(tot[("units", 0)])}. The materiality split adds {dollars(W["mat_sum"])} and {dollars(W["below_sum"])} to the same total.</p>')
    band_html = "".join(
        '<tr><th scope="row">under %s cent%s</th><td class="num">%d</td><td>%s</td></tr>'
        % (format(float(b["band"]), "g"), "" if float(b["band"]) == 1 else "s", b["n"],
           _names(b["ids"]) if b["ids"] else "none")
        for b in W["bands"])
    below_rows = "".join(
        '<tr><th scope="row">%s</th><td class="num">%s</td><td class="num">%s</td><td class="num">%s</td></tr>'
        % (k, price(W["below_mat"][k]["cost"], 4), price(W["below_mat"][k]["sell"], 4), dollars(W["below_mat"][k]["cents"]))
        for k in sorted(W["below_mat"], key=lambda k: (-W["below_mat"][k]["cents"], k)))
    above_rows = "".join(
        '<tr><th scope="row">%s</th><td class="num">%s</td><td class="num">%s</td><td class="num">%s</td></tr>'
        % (k, price(W["above_mat"][k]["cost"], 4), price(W["above_mat"][k]["sell"], 4), dollars(W["above_mat"][k]["cents"]))
        for k in sorted(W["above_mat"], key=lambda k: (-W["above_mat"][k]["cents"], k)))
    s7 = (f'<p class="cp-note"><b>MODELED threshold.</b> Materiality here is {mat_d}, declared in the content file. It is not a figure from a real engagement. It is set in planning, before the result is known, and applied once the list is drawn. A threshold chosen after seeing the list could be chosen to clear it, and rounding the averages first is a threshold nobody stated.</p>'
          f'\n<p>Of the {W["units_n"]} products on the carried-forward list, {W["mat_n"]} sit at or above {mat_d} and {len(W["below_mat"])} sit below it. The amounts below the threshold add to {dollars(W["below_sum"])}.</p>'
          f'\n<div class="cm-tblwrap"><table><caption>Carried-forward products at or above the modeled threshold of {mat_d}</caption><thead><tr><th scope="col">Product</th><th scope="col" class="num">Cost</th><th scope="col" class="num">Price</th><th scope="col" class="num">Amount</th></tr></thead><tbody>{above_rows}</tbody></table></div>'
          + (f'\n<div class="cm-tblwrap"><table><caption>Carried-forward products below the modeled threshold of {mat_d}</caption><thead><tr><th scope="col">Product</th><th scope="col" class="num">Cost</th><th scope="col" class="num">Price</th><th scope="col" class="num">Amount</th></tr></thead><tbody>{below_rows}</tbody></table></div>' if below_rows else "")
          + f'\n<h3>Rounding-cutoff sensitivity</h3>\n<p>A product whose weighted cost and weighted price differ by less than half a cent can leave the list if both averages are rounded to the cent before they are compared. The bands below count products whose unrounded weighted gap is smaller than the stated cutoff, whether or not cost is currently above price.</p>'
          f'\n<div class="cm-tblwrap"><table><caption>Products whose weighted cost and price sit inside each rounding band</caption><thead><tr><th scope="col">Band</th><th scope="col" class="num">Products</th><th scope="col">Which</th></tr></thead><tbody>{band_html}</tbody></table></div>'
          f'\n<p>Rounding first drops {_names(W["dropped"]) if W["dropped"] else "no product"} from the weighted list. Those products are the ones whose unrounded gap was real and whose rounded averages met.</p>')
    nrv_rows = "".join(
        '<tr><th scope="row">%s</th><td class="num">%s</td><td class="num">%s</td><td class="num">%s</td><td class="num">%s</td><td class="num">%s</td></tr>'
        % (k, price(W["nrv"][k]["cost"], 4), price(W["nrv"][k]["sell"], 4), price(W["nrv"][k]["nrv"], 4),
           num(f["by"][k]["stock"]), dollars(W["nrv"][k]["cents"]))
        for k in sorted(W["nrv"], key=lambda k: (-W["nrv"][k]["cents"], k)))
    only_nrv = sorted(set(W["nrv"]) - set(res[("units", 0)]))
    only_px = sorted(set(res[("units", 0)]) - set(W["nrv"]))
    s8 = (f'<p class="cp-note"><b>MODELED NRV.</b> IAS 2 carries inventory at the lower of cost and net realizable value. This file has no current selling prices and no costs to finish or sell. The screen below takes the weighted average of past selling prices, deducts a modeled {cts_pct}% cost to sell, and lists a product when weighted cost exceeds that modeled NRV. It is a sensitivity, not a measurement of a real inventory.</p>'
          f'\n<p>The modeled screen lists {W["nrv_n"]} products and {dollars(W["nrv_tot"])}. The cost-above-past-price test listed {W["units_n"]} products and {dollars(tot[("units", 0)])}.</p>'
          f'\n<p>On the NRV screen and not on the price screen: {_names(only_nrv) if only_nrv else "none"}. On the price screen and not on the NRV screen: {_names(only_px) if only_px else "none"}.</p>'
          f'\n<div class="cm-tblwrap"><table><caption>Modeled NRV screen: weighted cost above weighted past price less {cts_pct}% cost to sell</caption><thead><tr><th scope="col">Product</th><th scope="col" class="num">Cost</th><th scope="col" class="num">Past price</th><th scope="col" class="num">Modeled NRV</th><th scope="col" class="num">Stock</th><th scope="col" class="num">Amount</th></tr></thead><tbody>{nrv_rows}</tbody></table></div>')
    s9 = (f'<p>Carry forward the weighted, unrounded list, then apply the stated threshold. On this file that is {W["mat_n"]} products and {dollars(W["mat_sum"])} at or above {mat_d}, with {dollars(W["below_sum"])} left below it. Write the method, the rounding point and the threshold beside the number.</p>'
          f'\n<p>Judgment recorded on this paper:</p>\n<ul>'
          f'<li>Weight by units. IAS 2 weighted average cost uses the units behind each price. A line for hundreds of units does not count the same as a line for five.</li>'
          f'<li>Round at the end. Early rounding can only shorten the list, and on this file it hides {_names(f["lost"])} when lines count equally.</li>'
          f'<li>Set materiality in planning and apply it after the test. Rounding is not a substitute for a threshold.</li>'
          f'<li>Treat the modeled NRV screen as a follow-up question, not as the reported exception. Past prices only hint at net realizable value.</li>'
          f'<li>Do not call the list a write-down until cost is vouched to invoices and a current selling price, less costs to finish and sell, is on the file.</li></ul>'
          f'\n<p>The seed was chosen because its file shows every four-method effect at once. A seed that loses no product to early rounding is refused by the generator, which is the falsification the build holds.</p>')
    secs = [cp.section(i, rail, hid, t, b_) for i, (rail, hid, t, b_) in enumerate((
        ("The test", "test", "Run the test", s1), ("Compare", "compare", "Why the answers differ", s2),
        ("Judgment", "judgment", "Which answer to report", s3), ("Data", "data", "The synthetic file", s4),
        ("Workpaper", "workpaper", "Objective, population, procedure", s5),
        ("Reconcile", "reconcile", "Multi-stage reconciliation", s6),
        ("Cutoff", "cutoff", "Materiality and rounding cutoff", s7),
        ("NRV", "nrv", "Modeled net realizable value", s8),
        ("Conclusion", "conclusion", "Auditor judgment on the file", s9)), 1)]
    script = """
<script>
(function(){
  var set=document.getElementById("set"), how="plain", early="0";
  var all=document.querySelectorAll(".cp-res");
  function show(){
    for(var i=0;i<all.length;i++) all[i].hidden=(all[i].id!=="r-"+how+"-"+early);
    var b=set.querySelectorAll("button");
    for(i=0;i<b.length;i++) b[i].setAttribute("aria-pressed", String(b[i].dataset.how ? b[i].dataset.how===how : b[i].dataset.early===early));
  }
  set.addEventListener("click",function(e){
    var b=e.target.closest("button"); if(!b) return;
    if(b.dataset.how) how=b.dataset.how; else early=b.dataset.early;
    show();
  });
  set.hidden=false; show();
})();
</script>
"""
    reg = cp.region(
        ["Inventory test", "Synthetic data"], TITLE,
        f"One test asks which products sit in stock at more than they sell for. Run it on the same {f['lines']} price lines and the answer is anywhere from {dollars(lo)} to {dollars(hi)}. Nothing in the data changes, only how the averages are taken.",
        "<b>This data is synthetic.</b> There is no real company behind it. Alex ran a test like this on a course file in AFM 244, where two totals for the same data differed "
        "because one had been rounded first. That file belongs to the course, so none of it is here. An AI agent helped design the synthetic file, write the code and build this page.",
        "", secs)
    return reg[:-len(cp.END)] + script.lstrip("\n") + cp.END


def stale():
    why = cp.stale(PAGE, region(), "build/exception_case.py")
    if why:
        return why
    page = open(os.path.join(cp.ROOT, PAGE), encoding="utf-8").read()
    if cp.CSS_START + cp.CSS + cp.CSS_END + "\n" + OWN not in page:
        return "the page's stylesheet differs from build/exception_case.py"
    path = os.path.join(cp.ROOT, CSV)
    if not os.path.exists(path) or open(path, encoding="utf-8").read() != csv_text():
        return "the file it offers, %s, is not the one the seed generates; run python3 build/exception_case.py" % CSV
    return ""


def _write_own():
    """Put this page's stylesheet directly after the shell's. True when the
    file changed."""
    path = os.path.join(cp.ROOT, PAGE)
    old = open(path, encoding="utf-8").read()
    new = old
    i = new.find(OWN_START)
    if i >= 0:
        j = new.index(cp.CSS_END, i) + len(cp.CSS_END)
        new = new[:i].rstrip("\n") + new[j:]
    shell = cp.CSS_START + cp.CSS + cp.CSS_END
    _hold(shell in new, "the page has lost the shared stylesheet")
    new = new.replace(shell, shell + "\n" + OWN, 1)
    if new == old:
        return False
    open(path, "w", encoding="utf-8").write(new)
    return True


def write():
    moved = cp.write(PAGE, TITLE, region())
    moved = _write_own() or moved
    path, text = os.path.join(cp.ROOT, CSV), csv_text()
    if not os.path.exists(path) or open(path, encoding="utf-8").read() != text:
        open(path, "w", encoding="utf-8").write(text)
        moved = True
    return moved


if __name__ == "__main__":
    print("%s: %s" % (PAGE, "written" if write() else "already current"))
