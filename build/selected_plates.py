# -*- coding: utf-8 -*-
"""Selected: the seven plates.

One drawing for each piece on selected.html, each showing what that piece
found. They share one hand: a hairline for the scale, one stroke for one
recorded thing, the serif for a figure, blue for what is found, gold for the
one thing that is wrong or in doubt, a broken or hollow line for what is not
known. Nothing here is typed: every number is read from the piece or from the
record the piece is written from, and every place on a scale is worked out from
the number printed beside it.

Every shape is true from the first moment. site.js hands each figure one
number, --p, from 0, not yet inked, to 1, inked, as it comes up the window, and
the style sheet tones the marks by it and moves none of them; with no script,
on paper and with less motion asked for, --p is 1. Check 78 works every count and place out again from
the pieces, with patterns of its own.
"""
import csv
import html
import json
import math
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def esc(s):
    return html.escape(str(s), quote=True)


def _read(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as f:
        return f.read()


def _need(ok, why):
    if not ok:
        raise SystemExit("selected_plates: " + why)


def _minus(x, d=2):
    return ("\u2212" if x < 0 else "") + "%.*f" % (d, abs(x))


def _money(x):
    return "$" + format(x, ",.2f")


def _n(x):
    """A coordinate, short."""
    return ("%.3f" % x).rstrip("0").rstrip(".")


def _word(n):
    return ("none one two three four five six seven eight nine ten eleven twelve".split()[n]
            if 0 <= n <= 12 else str(n))


def _svg(w, h, body, cls=""):
    """Lines only, stretched to the room the page gives them: every stroke
    keeps its own weight, and no letter is ever drawn in here."""
    return ('<svg%s viewBox="0 0 %s %s" preserveAspectRatio="none" aria-hidden="true" focusable="false">%s</svg>'
            % (' class="%s"' % cls if cls else "", w, h, body))


def _figure(slug, kind, label, art, key):
    """The drawing, its text alternative, and the line that says how to read it."""
    return ('<div class="pl-art %s" role="img" aria-label="%s">%s</div>\n'
            '          <p class="pl-key">%s</p>' % (kind, esc(label), art, key))


# ---- 1. Flagged in Hindsight: three scores and the cut-off ----------------
M_LO, M_HI = -4.0, -1.0


def _at(v, lo, hi):
    return (v - lo) / (hi - lo) * 100.0


def flagged():
    rows = list(csv.DictReader(_read("mscore-results.csv").splitlines()))
    page = _read("flagged-in-hindsight.html")
    cut = float(re.search(r"standard cut-off of \u2212(\d\.\d\d)", page).group(1)) * -1
    lanes, said = [], []
    faint, runs = [], []
    lane_h, foot = 20, 14.4
    scored = [r for r in rows if re.match(r"^-?\d", r["M_score"])]
    why = {"model inapplicable": "no full year was filed", "inputs not retrievable": "filing not retrieved"}
    _need(all(r["M_score"] in why for r in rows if r not in scored), "a case is blank for a reason this plate has no words for")
    for i, r in enumerate(rows):
        year = r["test_year"].replace("FY", "")
        y = _n(i * lane_h + foot)
        name = '<span class="p1-n">%s <span>%s</span></span>' % (esc(r["case"]), year)
        if r in scored:
            m = float(r["M_score"])
            x = _at(m, M_LO, M_HI)
            faint.append("M0 %sH1000" % y)
            d = "M0 %sH%s" % (y, _n(x * 10))
            for k in range(int(math.floor((m - M_LO) * 10 + 1e-9)) + 1):
                d += "M%s %sv%d" % (_n(_at(M_LO + k / 10.0, M_LO, M_HI) * 10), y, 5 if k % 5 == 0 else 3)
            runs.append('<path class="p1-run" style="--i:%d" d="%s"/>' % (len(runs), d))
            lanes.append('<li>%s<b class="p1-m" data-m="%s" style="--x:%s">%s</b></li>'
                         % (name, r["M_score"], _n(x), _minus(m)))
            said.append("%s %s, %s" % (r["case"], year, _minus(m)))
        else:
            lanes.append('<li class="p1-none">%s<span class="p1-w">%s</span></li>' % (name, why[r["M_score"]]))
            said.append("%s %s, no score, %s" % (r["case"], year, why[r["M_score"]]))
    # the same filing read three other ways, from the table the piece prints
    # under its figure of the four readings; the first row is the score itself
    others = [float(x.replace("\u2212", "-")) for x in
              re.findall(r"<td>(?:Working-capital accruals|Timber as a hard asset),[^<]*</td>(?:<td class=\"num\">[^<]*</td>){2}"
                         r"<td class=\"num\">([^<]*)</td>", page)]
    _need(len(others) == 3, "the piece no longer reads Sino-Forest's last filing three other ways")
    first = next(i for i, x in enumerate(rows) if x["case"] == "Sino-Forest" and x["test_year"] == "FY2010")
    lanes[first] = lanes[first].replace("</li>", "".join('<i class="p1-q" data-m="%s" style="--x:%s"></i>' % (m, _n(_at(m, M_LO, M_HI)))
                                                         for m in others) + "</li>")
    over = sum(1 for m in others if m > cut)
    x_cut = _at(cut, M_LO, M_HI)
    near = [r for r in scored if float(r["M_score"]) > cut]
    art = ('<p class="p1-cut" style="--x:%s"><b>%s</b> <span>cut-off</span></p><p class="p1-over" style="--x:%s">flagged</p>'
           '<div class="p1-field" style="--x:%s"><i class="p1-zone"></i>%s<ol>%s</ol><i class="p1-gate"></i></div>'
           % (_n(x_cut), _minus(cut), _n(x_cut), _n(x_cut),
              _svg(1000, lane_h * len(rows), '<path class="pl-faint" d="%s"/>%s' % ("".join(faint), "".join(runs))),
              "".join(lanes)))
    label = ("Fraud-screen scores against the standard cut-off of %s. %s. %s of the %s scored years reaches it. "
             "Read three other ways, Sino-Forest 2010 comes to %s, and %s of those are over it."
             % (_minus(cut), ". ".join(said), "None" if not near else str(len(near)), _word(len(scored)),
                ", ".join(_minus(m) for m in others), _word(over)))
    key = "Each line runs to that year&#8217;s score. Higher is more suspicious. Gold: the same filing, read three other ways."
    return _figure("flagged-in-hindsight", "p1", label, art, key)


# ---- 2. The tax base nobody discloses: every dollar between two values ----
def tax_base():
    v = json.loads(_read("content/valuation-output.json"))
    a = {x["anchor"]: x for x in v["anchors"]}
    low, high = a[v["bridge"]["from_anchor"]], a[v["bridge"]["to_anchor"]]
    lo_v, hi_v, gap = low["value_per_share"], high["value_per_share"], v["bridge"]["gap"]
    t_lo, t_hi = low["cca_versus_book_per_share"], high["cca_versus_book_per_share"]
    close = v["beta_correction"]["share_price"]
    lo, hi = lo_v - t_lo, hi_v
    X = lambda d: _at(d, lo, hi)
    strokes = "".join("M%s %dV100" % (_n(X(d) * 10), 0 if d % 10 == 0 else 14)
                      for d in range(int(math.floor(lo_v)) + 1, int(math.floor(hi_v)) + 1))
    post = lambda d: "M%s 0V100" % _n(X(d) * 10)
    art = ('<p class="p2-v p2-a"><b>%s</b> <span>if spending only maintains its stores</span></p>'
           '<p class="p2-v p2-b"><b>%s</b> <span>if some of it opens new ones</span></p>'
           '<div class="p2-field">%s'
           '<i class="p2-tax" data-t="%.2f" style="--x:%s;--w:%s"></i><i class="p2-tax" data-t="%.2f" style="--x:%s;--w:%s"></i>'
           '<p class="p2-gap"><b>%s</b> <span>apart</span></p>'
           '<p class="p2-close" style="--x:%s"><span>closed at %s</span></p></div>'
           '<p class="p2-t p2-ta">tax effect <b>%s</b></p><p class="p2-t p2-tb">tax effect <b>%s</b></p>'
           % (_money(lo_v), _money(hi_v),
              _svg(1000, 100, '<path class="pl-faint" d="%s"/><path class="p2-ink" d="%s"/><path class="p2-post" d="%s%s"/>'
                   % (strokes, strokes, post(lo_v), post(hi_v))),
              t_lo, _n(X(lo_v - t_lo)), _n(X(lo_v) - X(lo_v - t_lo)),
              t_hi, _n(X(hi_v - t_hi)), _n(X(hi_v) - X(hi_v - t_hi)),
              _money(gap), _n(X(close)), _money(close), _money(t_lo), _money(t_hi)))
    label = ("Two values for one Dollarama share on one scale, %s and %s, %s apart, with a line for every dollar between them. "
             "The shares closed at %s. Working the tax out properly moved the first value by %s and the second by %s, less than the "
             "space between two lines." % (_money(lo_v), _money(hi_v), _money(gap), _money(close), _money(t_lo), _money(t_hi)))
    key = "Each line is one dollar. The blue is what the tax work is worth, on the same scale."
    return _figure("canadian-dcf-cca", "p2", label, art, key)


# ---- 3. IFRS 15 Judgment Trainer: the comb --------------------------------
STEP_WORD = {"step_1_contract": "Contract", "step_2_performance_obligations": "Obligations",
             "step_3_transaction_price": "Price", "step_4_allocation": "Allocation",
             "step_5_recognition": "Recognition", "adjacent_contract_costs": "Costs",
             "adjacent_presentation_disclosure": "Disclosure"}


def ifrs():
    page = _read("ifrs15-judgment-trainer.html")
    bank = json.loads(re.search(r'<script id="bank" type="application/json">(.*?)</script>', page, re.S).group(1))
    order = json.loads(re.search(r"var STEP_ORDER = (\[[^\]]*\]);", page).group(1))
    items = bank["items"]
    _need({i["step"] for i in items} == set(order) == set(STEP_WORD), "the trainer's steps are not the seven this plate names")
    one = sum(1 for i in items if i["type"] == "determinate")
    left = len(items) - one
    groups, k, said = "", 0, []
    for step in order:
        mine = [i for i in items if i["step"] == step]
        teeth = ""
        for i in mine:
            teeth += '<i%s style="--i:%d"></i>' % ("" if i["type"] == "determinate" else ' class="o"', k)
            k += 1
        sure = sum(1 for i in mine if i["type"] == "determinate")
        groups += '<li><span class="p3-g">%s</span><span class="p3-n">%s</span></li>' % (teeth, STEP_WORD[step])
        said.append("%s %d of %d" % (STEP_WORD[step].lower(), sure, len(mine)))
    art = ('<p class="p3-h"><span><b>%d</b> one right answer</span> <span class="p3-o"><b>%d</b> left to judgment</span></p>'
           '<ol class="p3-comb" style="--n:%d">%s</ol>' % (one, left, len(items), groups))
    label = ("%d revenue cases as %d teeth in %s groups, one group to a step. %d have one right answer and are drawn full; "
             "%d turn on judgment and are drawn open. Full teeth in each group: %s."
             % (len(items), len(items), _word(len(order)), one, left, ", ".join(said)))
    key = "Each tooth is one case. Full: the standard settles it. Open: it does not."
    return _figure("ifrs15-judgment-trainer", "p3", label, art, key)


# ---- 4. Would you sign?: four slips, four lines, one crossing -------------
def sign(sealed=False):
    """sealed: before the reader has chosen. The preparer matched amounts, so
    amounts are all it joins, and nothing in it says whose slip is whose."""
    d = json.loads(_read("content/sign-case.json"))
    slips, keyed = d["envelope"], d["keyed"]
    same = lambda a, b: (a["form"], a["issuer"]) == (b["form"], b["issuer"])
    cash = lambda c: format(c / 100.0, ",.2f")
    n = len(slips)
    _need(n == len(keyed), "the slips and the keyed lines are not the same number")
    seen, join = {}, []
    for j, row in enumerate(keyed):
        i = next(k for k, s in enumerate(slips) if same(s, row))
        join.append((i, j, i in seen))
        seen[i] = j
    lost = [i for i in range(n) if i not in seen]
    again = [j for _i, j, twice in join if twice]
    _need(len(lost) == 1 and again == lost, "the envelope no longer has one slip missed for one keyed twice")
    _need(slips[lost[0]]["cents"] == keyed[again[0]]["cents"], "the missed slip and the repeated line differ in amount")
    y = lambda i: i * 100 + 50
    total = lambda rows: "$" + cash(sum(r["cents"] for r in rows))
    if sealed:
        pairs, free = [], list(range(n))
        for j, row in enumerate(keyed):
            i = min((k for k in free if slips[k]["cents"] == row["cents"]), key=lambda k: abs(k - j))
            free.remove(i)
            pairs.append((i, j))
        side = lambda rows: "".join('<li><span class="p4-c">%s</span></li>' % cash(r["cents"]) for r in rows)
        art = ('<div class="p4-side"><p class="p4-k">The slips</p><ol>%s</ol><p class="p4-t"><span>Total</span> <b>%s</b></p></div>'
               '<div class="p4-mid">%s</div>'
               '<div class="p4-side p4-r"><p class="p4-k">The return</p><ol>%s</ol><p class="p4-t"><span>Total</span> <b>%s</b></p></div>'
               % (side(slips), total(slips),
                  _svg(100, n * 100, '<path class="p4-ok" d="%s"/>' % "".join("M0 %dL100 %d" % (y(i), y(j)) for i, j in pairs)),
                  side(keyed), total(keyed)))
        label = ("%s slips and the %s lines of a tax return, joined by amount. Each amount on the return has the same amount on a "
                 "slip, and both sides total %s." % (_word(n).capitalize(), _word(len(keyed)), total(slips)))
        return _figure("would-you-sign", "p4 p4-sealed", label, art,
                       "Each line joins an amount on the return to the same amount on a slip.")
    straight = "".join("M0 %dL100 %d" % (y(i), y(j)) for i, j, twice in join if not twice)
    i, j = next((i, j) for i, j, twice in join if twice)
    cross = "M0 %dC46 %d 54 %d 100 %d" % (y(i), y(i), y(j), y(j))
    li = lambda row, extra="", cls="": ('<li%s><span class="p4-s"><b>%s</b> <span>%s</span></span> <span class="p4-c">%s</span>%s</li>'
                                        % (cls, esc(row["form"]), esc(row["issuer"]), cash(row["cents"]), extra))
    left = "".join(li(s, "", ' class="p4-lost"' if k in lost else "") for k, s in enumerate(slips))
    right = "".join(li(r, "", ' class="p4-twice"' if k in again else "") for k, r in enumerate(keyed))
    art = ('<div class="p4-side"><p class="p4-k">The slips</p><ol>%s</ol><p class="p4-t"><span>Total</span> <b>%s</b></p></div>'
           '<div class="p4-mid" style="--y:%s">%s<i class="p4-ring"></i><p class="p4-no">never entered</p></div>'
           '<div class="p4-side p4-r"><p class="p4-k">The return</p><ol>%s</ol><p class="p4-t"><span>Total</span> <b>%s</b></p></div>'
           % (left, total(slips), _n(y(lost[0]) / (n * 100.0) * 100),
              _svg(100, n * 100, '<path class="p4-ok" d="%s"/><path class="p4-x" style="--o:%s" d="%s"/>'
                   % (straight, _n(y(j)), cross)), right, total(keyed)))
    name = lambda r: "%s from %s" % (r["form"], r["issuer"])
    label = ("%s slips joined to the %s lines of a tax return, both totalling %s. Matched by name, the %s was entered twice and "
             "the %s, for the same %s, was never entered."
             % (_word(n).capitalize(), _word(len(keyed)), total(slips), name(slips[i]), name(slips[lost[0]]), "$" + cash(slips[lost[0]]["cents"])))
    key = "Each line joins an entry to the slip it came from. The gold one leads to a slip already used."
    return _figure("would-you-sign", "p4", label, art, key)


# ---- 5. The disappearing exception: forty products, four lists ------------
def exception():
    import exception_case as xc
    f = xc.runs()
    prods = [p["id"] for p in f["P"]]
    says = {"plain": "Every line equal", "units": "Weighted by units"}
    when = {0: "rounded last", 1: "rounded first"}
    order = [("plain", 0), ("plain", 1), ("units", 0), ("units", 1)]
    keep = ("units", 0)
    n, on = len(prods), {m: set(f["res"][m]) for m in order}
    x = lambda k: k * 10 + 5
    top, foot = lambda r: r * 100 + 14, lambda r: r * 100 + 86
    ink = blue = ""
    for k, pid in enumerate(prods):
        r = 0
        while r < len(order):
            if pid not in on[order[r]]:
                r += 1
                continue
            s = r
            while r + 1 < len(order) and pid in on[order[r + 1]]:
                r += 1
            ink += "M%d %dV%d" % (x(k), top(s), foot(r))
            r += 1
        if pid in on[keep]:
            r = order.index(keep)
            blue += "M%d %dV%d" % (x(k), r * 100 if pid in on[order[r - 1]] else top(r), (r + 1) * 100 if pid in on[order[r + 1]] else foot(r))
    warp = "".join("M%d 0V%d" % (x(k), len(order) * 100) for k in range(n))
    rows = "".join('<li%s data-n="%d"><span class="p5-m">%s, <span>%s</span></span> <span class="p5-a"><b>%s</b> <span>%d<i> products</i></span></span></li>'
                   % (' class="p5-on"' if m == keep else "", len(on[m]), says[m[0]], when[m[1]], xc.dollars(f["tot"][m]), len(on[m]))
                   for m in order)
    ends = "".join('<span style="--x:%s">%s</span>' % (_n(x(prods.index(p)) / (n * 10.0) * 100), p) for p in (prods[0], prods[9], prods[19], prods[29], prods[39]))
    art = ('<ol class="p5-rows">%s</ol><div class="p5-field">%s</div><p class="p5-x">%s</p>'
           % (rows, _svg(n * 10, len(order) * 100, '<path class="p5-warp" d="%s"/><path class="p5-ink" d="%s"/><path class="p5-ink p5-b" d="%s"/>' % (warp, ink, blue)), ends))
    label = ("The products one test lists, out of %d, under four ways of averaging the same price lines. %s."
             % (n, ". ".join("%s, %s: %d products, %s" % (says[m[0]], when[m[1]], len(on[m]), xc.dollars(f["tot"][m])) for m in order)))
    key = "Each upright is one product, inked where that method lists it and running on where the next one does too. Blue is the answer to report."
    return _figure("disappearing-exception", "p5", label, art, key)


# ---- 6. Crucible Cockpit: three dials -------------------------------------
FATE = {"HELD": "held", "NARROWED": "cut", "KILLED": "out", "CONTESTED": "doubt", "UNDETERMINED": "doubt"}
R0, R1 = 58.0, 100.0


def crucible(runs):
    """runs is build_site.claim_runs(): each run's claims in filing order, with
    what became of them, and the verdict with its probability."""
    dials, said = "", []
    words = (("held", "held"), ("cut", "narrowed"), ("out", "struck out"), ("doubt", "in doubt"))
    for r in runs:
        fates = [FATE[r["claims"][k]] for k in sorted(r["claims"])]
        n, p = len(fates), float(r["p"])
        rays = {k: "" for k, _w in words}
        for k, f in enumerate(fates):
            t = math.pi * (1 - (k + 0.5) / n)
            rays[f] += "M%s %sL%s %s" % (_n(R0 * math.cos(t)), _n(-R0 * math.sin(t)), _n(R1 * math.cos(t)), _n(-R1 * math.sin(t)))
        ticks = "".join("M%s %sL%s %s" % (_n(a * math.cos(q)), _n(-a * math.sin(q)), _n(b * math.cos(q)), _n(-b * math.sin(q)))
                        for s in range(11) for q in (math.pi * (1 - s / 10.0),) for a, b in ((R0 - (9 if s % 5 == 0 else 6), R0 - 3),))
        name = re.sub(r" (backtest|thesis)$", "", re.sub(r"^The ", "", r["name"])).replace("-", " ")
        name = name[0].upper() + name[1:]
        verdict = r["verdict"].capitalize()
        tally = {k: fates.count(k) for k, _w in words}
        dials += ('<li data-run="%s"%s><svg viewBox="-104 -104 208 110" aria-hidden="true" focusable="false">'
                  '<path class="p6-t" d="%s"/>%s<path class="p6-nd" style="--v:%s" d="M0 0V-46"/><circle class="p6-hub" r="3.4"/></svg>'
                  '<p class="p6-n">%s</p><p class="p6-v">%s, <b>%s</b></p><p class="p6-c">%d claims</p></li>'
                  % (esc(r["url"]), ' class="p6-un"' if p == 0.5 else "", ticks,
                     "".join('<path class="p6-%s" data-n="%d" d="%s"/>' % (k, tally[k], rays[k]) for k, _w in words if tally[k]),
                     r["p"], esc(name), esc(verdict), esc(r["p"]), n))
        said.append("%s, %d claims: %s; %s, probability %s"
                    % (name, n, ", ".join("%d %s" % (tally[k], w) for k, w in words if tally[k]), verdict.lower(), r["p"]))
    art = '<ol class="p6-row">%s</ol>' % dials
    label = "Three audits as three dials, one ray to a claim. %s." % ". ".join(said)
    key = ("Each ray is a claim: full if it held, half if narrowed, a stub if struck out, gold if in doubt. "
           "The needle is the probability at the end, from 0 to 1.")
    return _figure("crucible-cockpit", "p6", label, art, key)


# ---- 7. The Trillion-Dollar Vintage: two measures, nothing between --------
def vintage():
    page = _read("the-trillion-dollar-vintage.html")
    m = re.search(r"build cost, giving (\d+\.\d) per cent\..*?constructed cost, giving (\d+\.\d) per cent\. The ratio is (\d\.\d) times", page, re.S)
    _need(m, "the piece no longer says how its two anchors were built")
    a, b, ratio = float(m.group(1)), float(m.group(2)), m.group(3)
    _need("No mid-anchor cell exists" in page, "the piece no longer declines the middle")
    top = 60
    X = lambda v: _at(v, 0, top) * 10
    tick = lambda v: "M%s 100V%d" % (_n(X(v)), 0 if v % 10 == 0 else 38 if v % 5 == 0 else 56)
    # no mark from one measure to the other, at any moment: nothing was measured there
    kept = "".join(tick(v) for v in range(top + 1) if v < a or v > b)
    mid = (a + b) / 2
    art = ('<p class="p7-v p7-a" style="--x:%s"><b>%.1f%%</b> <span>from filed revenue</span></p>'
           '<p class="p7-v p7-b" style="--x:%s"><b>%.1f%%</b> <span>from market prices</span></p>'
           '<p class="p7-mid" style="--x:%s"><b>%s\u00d7</b> <span>apart, and no average</span></p>'
           '<div class="p7-field">%s<i class="p7-mast" style="--x:%s"></i><i class="p7-mast" style="--x:%s"></i></div>'
           '<p class="p7-x"><span>0%%</span><span>%d%% a year</span></p>'
           % (_n(X(a) / 10), a, _n(X(b) / 10), b, _n(X(mid) / 10), ratio,
              _svg(1000, 100, '<path class="p7-t" d="%s"/>' % kept),
              _n(X(a) / 10), _n(X(b) / 10), top))
    label = ("Yearly revenue for each dollar of AI equipment, measured two ways on one scale: %.1f per cent from filed revenue and "
             "%.1f per cent from market prices, %s times apart. The scale is left blank between them, because the piece declines to "
             "average them." % (a, b, ratio))
    key = "Yearly revenue as a share of what the equipment cost. The scale stops where nothing was measured."
    return _figure("the-trillion-dollar-vintage", "p7", label, art, key)


def plate(slug, runs=None, sealed=False):
    draw = {"flagged-in-hindsight": flagged, "canadian-dcf-cca": tax_base, "ifrs15-judgment-trainer": ifrs,
            "would-you-sign": sign, "disappearing-exception": exception, "the-trillion-dollar-vintage": vintage}
    if slug == "crucible-cockpit":
        return crucible(runs)
    if sealed:
        return sign(sealed=True)
    return draw[slug]() if slug in draw else ""
