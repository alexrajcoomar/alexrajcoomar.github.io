# -*- coding: utf-8 -*-
"""Write disappearing-exception.html and disappearing-exception.csv from
content/exception-case.json.

An inventory test on a synthetic file: which products sit in stock at an
average cost above their average selling price? The file is generated from a
seed, and the same test is run four ways: every price line counted equally or
weighted by its units, and the averages rounded to the cent before they are
compared or not at all. Averages are exact fractions, so no difference on the
page is floating-point noise.

The module refuses a file that no longer shows what the page says: rounding
early drops at least one product from each list and adds none (rounding keeps
order, so it never can), and weighting changes which products are listed.

Check 61 in build/build_site.py generates the file again and refuses the build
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
    return {"d": d, "P": P, "by": by, "res": res, "tot": tot, "lost": lost, "hid": hid, "found": found,
            "gone": sorted(plain - units), "new": sorted(units - plain),
            "lines": sum(len(p["cost"]) + len(p["sell"]) for p in P)}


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
    """The generated region of the page, exactly as check 61 expects it."""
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
          '<li>Which gaps are too small to matter? Decide that with a stated threshold after the test, not by rounding before it.</li></ul>')
    prow = "".join('<tr><th scope="row">%s</th><td class="num">%s</td><td class="num">%s</td><td class="num">%s</td><td class="num">%s</td><td class="num">%s</td></tr>'
                   % ((p["id"], num(p["stock"])) + tuple(price(_avg(p[k], h)) for h in ("plain", "units") for k in ("cost", "sell"))) for p in P)
    s4 = (f'<p>{n} products, {f["lines"]} price lines and every stock count were generated by a short program from a fixed seed, so anyone can make the same file again. Some products were given costs and prices that nearly meet, and some were given one large purchase and one large clearance sale. That is why the test finds so much here. The seed was also chosen because its file shows every effect at once, and most seeds do not. The size of the differences says nothing about a real company.</p>'
          f'\n<p><a href="{CSV}">Download the price lines (CSV)</a></p>'
          f'\n<details class="cp-more"><summary>Every product&#8217;s averages, to a hundredth of a cent</summary><div class="cm-tblwrap"><table><caption>Average cost and selling price, both ways</caption><thead><tr><th scope="col">Product</th><th scope="col" class="num">Stock</th><th scope="col" class="num">Cost, equal</th><th scope="col" class="num">Price, equal</th><th scope="col" class="num">Cost, weighted</th><th scope="col" class="num">Price, weighted</th></tr></thead><tbody>{prow}</tbody></table></div></details>')
    secs = [cp.section(i, rail, hid, t, b_) for i, (rail, hid, t, b_) in enumerate((
        ("The test", "test", "Run the test", s1), ("Compare", "compare", "Why the answers differ", s2),
        ("Judgment", "judgment", "Which answer to report", s3), ("Data", "data", "The synthetic file", s4)), 1)]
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
    path = os.path.join(cp.ROOT, CSV)
    if not os.path.exists(path) or open(path, encoding="utf-8").read() != csv_text():
        return "the file it offers, %s, is not the one the seed generates; run python3 build/exception_case.py" % CSV
    return ""


def write():
    moved = cp.write(PAGE, TITLE, region())
    path, text = os.path.join(cp.ROOT, CSV), csv_text()
    if not os.path.exists(path) or open(path, encoding="utf-8").read() != text:
        open(path, "w", encoding="utf-8").write(text)
        moved = True
    return moved


if __name__ == "__main__":
    print("%s: %s" % (PAGE, "written" if write() else "already current"))
