# -*- coding: utf-8 -*-
"""Three drawn figures for Flagged in Hindsight, read from inputs-as-filed.csv.

The page is written by hand, but its figures need not be. This module reads
the filed inputs, computes every number it draws, and writes three inline
SVG figures into flagged-in-hindsight.html between marker comments, each with
a title, a description and a table of its numbers:

  fh-contrib   Sino-Forest FY2010: each variable's push toward a flag or away
               from it, measured from a firm whose ratios did not move, against
               both cut-offs.
  fh-specs     Sino-Forest FY2010 under the forms of the model the published
               reproductions describe, against both cut-offs.
  fh-poseidon  Poseidon's receivables as days of quarterly revenue, Q1 to Q3
               2012. This replaces the chart the page's script used to draw
               from numbers typed into it.

It reads both published cut-offs from the flag columns in mscore-results.csv
and writes the bench control between the fh-cut markers.
It also writes every score the page prints for a computed case, in its prose
(between <!--m:case,year--> and <!--/m-->) and in the bench's case data
(between /*m:case,year*/ and /*/m*/), from mscore-results.csv, which
`python3 mscore.py --csv` writes; and the bench inputs marked
/*in:case,period,line item*/ from inputs-as-filed.csv.

The sentence in the timeline's lede that says how long each finding took
(between <!--tl:lede--> and <!--/tl-->) is written from the timeline's own
data, the page's var TL: the years from the triangle to the circle.

Nothing here is typed: the coefficients are the model's, the inputs are the
CSV's, and every sentence that carries a number is written from the numbers.
Running it twice changes nothing the second time.

Run:  python3 build/flagged_figures.py      (then build/build_site.py)
"""
import csv, html, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "flagged-in-hindsight.html")
CSV = os.path.join(ROOT, "inputs-as-filed.csv")
RESULTS = os.path.join(ROOT, "mscore-results.csv")

WEIGHT = {"DSRI": 0.920, "GMI": 0.528, "AQI": 0.404, "SGI": 0.892, "DEPI": 0.115,
          "SGAI": -0.172, "LVGI": -0.327, "TATA": 4.679}
CONST = -4.84
with open(RESULTS, newline="", encoding="utf-8") as fh:
    CUTS = tuple(sorted((float(k.removeprefix("flag_at_")) for k in next(csv.reader(fh))
                         if k.startswith("flag_at_")), reverse=True))
ORDER = ("DSRI", "GMI", "AQI", "SGI", "DEPI", "SGAI", "LVGI", "TATA")
SHORT = {"DSRI": "receivables", "GMI": "gross margin", "AQI": "asset quality",
         "SGI": "sales growth", "DEPI": "depreciation", "SGAI": "SG&A",
         "LVGI": "leverage", "TATA": "accruals"}
LONG = {"DSRI": "Days sales in receivables", "GMI": "Gross margin", "AQI": "Asset quality",
        "SGI": "Sales growth", "DEPI": "Depreciation rate", "SGAI": "SG&A intensity",
        "LVGI": "Leverage", "TATA": "Total accruals to assets"}

ITEMS = {  # line item as filed -> field
    "Revenue": "sales", "Cost of sales": "cogs", "SG&A": "sga",
    "Depreciation and amortization": "dep", "Net income": "net_income",
    "Income from continuing operations": "ico",
    "Cash from operating activities": "cfo", "Accounts receivable": "ar",
    "Short-term deposits": "sec", "Total current assets": "ca",
    "Capital assets net": "ppe", "Total assets": "ta",
    "Total current liabilities": "cl", "Long-term debt": "ltd",
    "Cash and cash equivalents": "cash", "Timber holdings": "timber",
    "Current portion of long-term debt": "cur_ltd", "Income taxes payable": "tax",
    "Depletion of timber holdings": "depletion",
}


def low(k):
    """A variable's long name inside a sentence: first letter lowered unless
    it opens an abbreviation."""
    n = LONG[k]
    return n if n[:2].isupper() else n[0].lower() + n[1:]


def esc(s):
    return html.escape(str(s), quote=True)


def num(x, d=2, sign=False):
    """A number as the page prints it: a true minus sign, fixed decimals."""
    s = "%.*f" % (d, abs(x))
    if x < 0 and float(s) != 0:
        return "\u2212" + s
    return ("+" + s) if sign else s


def load():
    sf_t, sf_p, pos = {}, {}, []
    with open(CSV, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["case"] == "Sino-Forest" and r["period"] == "FY2010 vs FY2009":
                f = ITEMS[r["line_item"]]
                sf_t[f] = float(r["test_year"])
                if re.match(r"^-?[\d.]+$", r["prior_year"]):
                    sf_p[f] = float(r["prior_year"])
            elif r["case"] == "Poseidon":
                pos.append((r["period"], float(r["test_year"]), float(r["prior_year"])))
    return sf_t, sf_p, pos


def indices(t, p, sec=False, timber=False, tata=None):
    # short-term deposits already sit in current assets, so by default they are
    # not added to the hard assets a second time; mscore.py does the same
    def aq(y):
        hard = y["ca"] + y["ppe"] + (y["sec"] if sec else 0.0) + (y["timber"] if timber else 0.0)
        return 1 - hard / y["ta"]
    v = {
        "DSRI": (t["ar"] / t["sales"]) / (p["ar"] / p["sales"]),
        "GMI": ((p["sales"] - p["cogs"]) / p["sales"]) / ((t["sales"] - t["cogs"]) / t["sales"]),
        "AQI": aq(t) / aq(p),
        "SGI": t["sales"] / p["sales"],
        "DEPI": (p["dep"] / (p["dep"] + p["ppe"])) / (t["dep"] / (t["dep"] + t["ppe"])),
        "SGAI": (t["sga"] / t["sales"]) / (p["sga"] / p["sales"]),
        "LVGI": ((t["cl"] + t["ltd"]) / t["ta"]) / ((p["cl"] + p["ltd"]) / p["ta"]),
        "TATA": (t["ico"] - t["cfo"]) / t["ta"] if tata is None else tata,
    }
    v["M"] = CONST + sum(WEIGHT[k] * v[k] for k in ORDER)
    return v


def wc_accruals(t, p, dep):
    """Total accruals in the working-capital form the reproductions give:
    change in current assets less change in cash, less the change in current
    liabilities net of current debt and income tax payable, less depreciation."""
    d_ca = t["ca"] - p["ca"]
    d_cash = t["cash"] - p["cash"]
    d_cl = t["cl"] - p["cl"]
    d_cur = t["cur_ltd"] - p["cur_ltd"]
    d_tax = t["tax"] - p["tax"]
    return ((d_ca - d_cash) - (d_cl - d_cur - d_tax) - dep) / t["ta"]


# ======================================================== the contributions ==
def fig_contrib(v):
    base = CONST + sum(WEIGHT[k] for k in ORDER if k != "TATA")  # every index 1, no accruals
    push = {k: (WEIGHT[k] * v[k]) if k == "TATA" else WEIGHT[k] * (v[k] - 1.0) for k in ORDER}
    rows = sorted(ORDER, key=lambda k: -push[k])
    lo = min(base, v["M"], min(CUTS)) - 0.3
    hi = max(base + sum(x for x in push.values() if x > 0), max(CUTS)) + 0.25
    lo, hi = round(lo * 5) / 5.0 - 0.0, round(hi * 5) / 5.0
    W, L, R, T, rowH = 640, 176, 40, 46, 26
    H = T + rowH * (len(rows) + 2) + 30
    def X(m): return L + (m - lo) / (hi - lo) * (W - L - R)
    g = ['<svg viewBox="0 0 %d %d" width="%d" role="img" aria-labelledby="fhc-t fhc-d">' % (W, H, W),
         '<title id="fhc-t">What pushed Sino-Forest\'s fiscal 2010 score, variable by variable</title>',
         '<desc id="fhc-d">A bridge along the M-Score axis. It starts at %s, the score of a firm whose '
         'ratios did not change at all, and adds each variable\'s push in turn: %s. It ends at %s, '
         'above the looser cut-off of %s and below the standard cut-off of %s.</desc>'
         % (num(base), esc("; ".join("%s %s" % (low(k), num(push[k], 2, True)) for k in rows)),
            num(v["M"]), num(CUTS[1]), num(CUTS[0]))]
    # flag zone and cut-offs
    g.append('<rect x="%.1f" y="%d" width="%.1f" height="%d" fill="var(--warm-soft)"/>'
             % (X(CUTS[0]), T - 6, X(hi) - X(CUTS[0]), H - T - 24))
    for c, dash in ((CUTS[0], ""), (CUTS[1], ' stroke-dasharray="4 3"')):
        g.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" stroke="var(--warm)" stroke-width="2"%s/>'
                 % (X(c), X(c), T - 10, H - 26, dash))
        g.append('<text x="%.1f" y="%d" class="tick tick-strong" text-anchor="middle">cut-off %s</text>'
                 % (X(c), T - 16, num(c)))
    # axis
    g.append('<line x1="%d" x2="%d" y1="%d" y2="%d" stroke="var(--rule-strong)" stroke-width="1.5"/>'
             % (L, W - R, H - 26, H - 26))
    t = lo
    while t <= hi + 1e-9:
        g.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" stroke="var(--rule-strong)"/>'
                 % (X(t), X(t), H - 26, H - 21))
        g.append('<text x="%.1f" y="%d" class="tick" text-anchor="middle">%s</text>' % (X(t), H - 8, num(t, 1)))
        t += 0.2
    # start row
    y = T
    g.append('<text x="%d" y="%d" class="varlab" text-anchor="end">no ratio moved</text>' % (L - 10, y + 13))
    g.append('<circle cx="%.1f" cy="%d" r="5" fill="var(--ink-3)"/>' % (X(base), y + 10))
    g.append('<text x="%.1f" y="%d" class="varnum" text-anchor="end">%s</text>' % (X(base) - 9, y + 14, num(base)))
    run = base
    for i, k in enumerate(rows):
        y = T + rowH * (i + 1)
        a, b = run, run + push[k]
        g.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" stroke="var(--rule-strong)" stroke-dasharray="2 2"/>'
                 % (X(run), X(run), y - rowH + 15, y + 3))
        g.append('<text x="%d" y="%d" class="varlab" text-anchor="end">%s  %s</text>'
                 % (L - 10, y + 13, k, esc(SHORT[k])))
        x0, x1 = sorted((X(a), X(b)))
        g.append('<rect x="%.1f" y="%d" width="%.1f" height="15" rx="3" fill="%s"/>'
                 % (x0, y + 3, max(1.5, x1 - x0), "var(--warm)" if push[k] >= 0 else "var(--cool)"))
        if push[k] >= 0:
            g.append('<text x="%.1f" y="%d" class="varnum">%s</text>' % (x1 + 6, y + 15, num(push[k], 2, True)))
        else:
            g.append('<text x="%.1f" y="%d" class="varnum" text-anchor="end">%s</text>' % (x0 - 6, y + 15, num(push[k], 2, True)))
        run = b
    y = T + rowH * (len(rows) + 1)
    g.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" stroke="var(--rule-strong)" stroke-dasharray="2 2"/>'
             % (X(run), X(run), y - rowH + 15, y + 3))
    g.append('<text x="%d" y="%d" class="varlab" text-anchor="end">Sino-Forest FY2010</text>' % (L - 10, y + 13))
    flagged = v["M"] > CUTS[0]
    g.append('<circle cx="%.1f" cy="%d" r="7" fill="%s" stroke="var(--paper)" stroke-width="2"/>'
             % (X(v["M"]), y + 10, "var(--warm)" if flagged else "var(--cool)"))
    g.append('<text x="%.1f" y="%d" class="tick tick-strong" text-anchor="end">M = %s</text>'
             % (X(v["M"]) - 12, y + 14, num(v["M"])))
    g.append("</svg>")
    body = "".join('<tr><td>%s, %s</td><td class="num">%s</td><td class="num">%s</td><td class="num">%s</td></tr>'
                   % (k, esc(LONG[k]), num(v[k], 4), num(WEIGHT[k], 3), num(push[k], 4, True)) for k in rows)
    table = ('<details><summary>The numbers in this figure</summary><div class="tbl-wrap"><table>'
             '<caption>Each variable\'s push from a firm whose ratios did not move</caption>'
             '<thead><tr><th>Variable</th><th class="num">Index</th><th class="num">Weight</th>'
             '<th class="num">Push</th></tr></thead><tbody>'
             '<tr><td>Starting point: every index 1, no accruals</td><td class="num"></td><td class="num"></td>'
             '<td class="num">%s</td></tr>%s<tr class="total"><td>Score</td><td class="num"></td>'
             '<td class="num"></td><td class="num">%s</td></tr></tbody></table></div></details>'
             % (num(base, 4), body, num(v["M"], 4)))
    up = [k for k in rows if push[k] > 0]
    down = [k for k in rows if push[k] < 0]
    top2 = sorted(up, key=lambda k: -push[k])[:2]
    big_down = min(down, key=lambda k: push[k])
    para = ('<p>The bars below start from a firm whose ratios did not move at all, every index at 1 and '
            'no accruals, which scores %s. From there each variable pushes the score toward a flag or away '
            'from one. %s and %s push it up by %s and %s; %s pulls it back by %s; the rest are small. '
            'The score stops at %s, between the two cut-offs.</p>'
            % (num(base), esc(LONG[top2[0]]), esc(low(top2[1])), num(push[top2[0]], 2), num(push[top2[1]], 2),
               low(big_down), num(-push[big_down], 2), num(v["M"])))
    legend = ('<div class="legend"><span><span class="swatch" style="background:var(--warm)"></span>'
              'Pushes toward a flag</span><span><span class="swatch" style="background:var(--cool)"></span>'
              'Pushes away</span><span><span class="swatch" style="background:var(--warm-soft)"></span>'
              'Above the standard cut-off</span></div>')
    return para + '\n<div class="fh-fig">' + "\n".join(g) + "</div>\n" + legend + "\n" + table


# ========================================================= the specifications ==
def readings(t, p):
    """Sino-Forest FY2010 under each form of the model the reproductions
    describe: (name, note, indices). The first is the form the page uses."""
    return [
        ("Cash-flow accruals", "the form used on this page", indices(t, p)),
        ("Working-capital accruals", "timber depletion left out",
         indices(t, p, tata=wc_accruals(t, p, t["dep"]))),
        ("Working-capital accruals", "timber depletion counted with it",
         indices(t, p, tata=wc_accruals(t, p, t["dep"] + t["depletion"]))),
        ("Timber as a hard asset", "in asset quality, beside property",
         indices(t, p, sec=False, timber=True)),
    ]


def fig_specs(t, p):
    forms = readings(t, p)
    base = forms[0][2]
    words = {0: "none", 1: "one", 2: "two", 3: "three", 4: "four", 5: "five"}
    ms = [f[2]["M"] for f in forms]
    lo = round((min(ms + list(CUTS)) - 0.3) * 5) / 5.0
    hi = round((max(ms + list(CUTS)) + 0.3) * 5) / 5.0
    W, L, R, T, rowH = 640, 236, 40, 46, 40
    H = T + rowH * len(forms) + 30
    def X(m): return L + (m - lo) / (hi - lo) * (W - L - R)
    above = [f for f in forms if f[2]["M"] > CUTS[0]]
    g = ['<svg viewBox="0 0 %d %d" width="%d" role="img" aria-labelledby="fhs-t fhs-d">' % (W, H, W),
         '<title id="fhs-t">Sino-Forest\'s fiscal 2010 score under four readings of the model</title>',
         '<desc id="fhs-d">One dot per form of the M-Score, on the same axis as the cut-offs. %s. '
         '%s of the %s readings put the score above the standard cut-off of %s.</desc>'
         % ("; ".join("%s, %s: %s" % (a, b, num(f["M"])) for a, b, f in forms),
            words[len(above)].capitalize(), words[len(forms)], num(CUTS[0]))]
    g.append('<rect x="%.1f" y="%d" width="%.1f" height="%d" fill="var(--warm-soft)"/>'
             % (X(CUTS[0]), T - 6, X(hi) - X(CUTS[0]), H - T - 24))
    for c, dash in ((CUTS[0], ""), (CUTS[1], ' stroke-dasharray="4 3"')):
        g.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" stroke="var(--warm)" stroke-width="2"%s/>'
                 % (X(c), X(c), T - 10, H - 26, dash))
        g.append('<text x="%.1f" y="%d" class="tick tick-strong" text-anchor="middle">cut-off %s</text>'
                 % (X(c), T - 16, num(c)))
    g.append('<line x1="%d" x2="%d" y1="%d" y2="%d" stroke="var(--rule-strong)" stroke-width="1.5"/>'
             % (L, W - R, H - 26, H - 26))
    tk = lo
    while tk <= hi + 1e-9:
        g.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" stroke="var(--rule-strong)"/>'
                 % (X(tk), X(tk), H - 26, H - 21))
        g.append('<text x="%.1f" y="%d" class="tick" text-anchor="middle">%s</text>' % (X(tk), H - 8, num(tk, 1)))
        tk += 0.2
    for i, (a, b, f) in enumerate(forms):
        y = T + rowH * i + 14
        g.append('<line x1="%d" x2="%d" y1="%d" y2="%d" stroke="var(--grid)"/>' % (L, W - R, y, y))
        g.append('<text x="%d" y="%d" class="varlab" text-anchor="end">%s</text>' % (L - 10, y - 1, esc(a)))
        g.append('<text x="%d" y="%d" class="varnum" text-anchor="end">%s</text>' % (L - 10, y + 12, esc(b)))
        hit = f["M"] > CUTS[0]
        g.append('<circle cx="%.1f" cy="%d" r="7" fill="%s" stroke="var(--paper)" stroke-width="2"/>'
                 % (X(f["M"]), y, "var(--warm)" if hit else "var(--cool)"))
        # label on the side away from the nearest cut-off line, so the number never sits on a line
        right = f["M"] > min(CUTS, key=lambda c: abs(c - f["M"]))
        g.append('<text x="%.1f" y="%d" class="tick tick-strong" text-anchor="%s">%s</text>'
                 % (X(f["M"]) + (12 if right else -12), y + 4, "start" if right else "end", num(f["M"])))
    g.append("</svg>")
    yesno = lambda m, c: "yes" if m > c else "no"
    body = "".join('<tr><td>%s, %s</td><td class="num">%s</td><td class="num">%s</td><td class="num">%s</td>'
                   '<td class="num">%s</td><td class="num">%s</td></tr>'
                   % (esc(a), esc(b), num(f["TATA"], 4), num(f["AQI"], 4), num(f["M"], 4),
                      yesno(f["M"], CUTS[0]), yesno(f["M"], CUTS[1])) for a, b, f in forms)
    table = ('<details><summary>The numbers in this figure</summary><div class="tbl-wrap"><table>'
             '<caption>Sino-Forest fiscal 2010 under each reading, with the two variables the readings change</caption>'
             '<thead><tr><th>Reading</th><th class="num">TATA</th><th class="num">AQI</th><th class="num">M</th>'
             '<th class="num">Above %s</th><th class="num">Above %s</th></tr></thead><tbody>%s</tbody></table>'
             '</div></details>' % (num(CUTS[0]), num(CUTS[1]), body))
    para = ('<p>Sino-Forest\'s fiscal 2010 score of %s is the answer of one form of the model. The '
            'reproductions cited below describe total accruals '
            'in a second form, built from the change in working capital, and asset quality can be read with '
            'timber holdings counted as a hard asset beside property. The same filing run through each reading '
            'lands on both sides of the standard cut-off:</p>' % num(base["M"]))
    after = ('<p>%s of the %s readings put fiscal 2010 above %s. The result in the masthead, that no test year '
             'flags at the standard cut-off, holds under the cash-flow form used on this page, not under every '
             'form of the model.</p>'
             % (words[len(above)].capitalize(), words[len(forms)], num(CUTS[0])))
    src = ('<p class="src"><b>Inputs.</b> Sino-Forest results release of 15 March 2011, every line in '
           '<a href="inputs-as-filed.csv">the inputs file</a>. The working-capital form is the one the '
           'reproductions give: change in current assets less change in cash, less the change in current '
           'liabilities net of current debt and income tax payable, less depreciation, over total assets. '
           'It is read from those reproductions, not from the 1999 paper, which remains closed.</p>')
    return para + '\n<div class="fh-fig">' + "\n".join(g) + "</div>\n" + after + "\n" + table + "\n" + src


# ================================================================ Poseidon ==
def fig_poseidon(pos):
    d = [(q, rev, ar, ar / rev * 91.25) for q, rev, ar in pos]
    W0, H, L, R, T, B = 620, 250, 64, 120, 22, 44
    top = 100 * (int(max(r[3] for r in d) // 100) + 1)
    def sy(v): return H - B - (v / float(top)) * (H - T - B)
    rise = d[-1][3] / d[0][3] - 1
    g = ['<svg viewBox="0 0 %d %d" width="%d" role="img" aria-labelledby="fhp-t fhp-d">' % (W0, H, W0),
         '<title id="fhp-t">Poseidon receivables as days of quarterly revenue, 2012</title>',
         '<desc id="fhp-d">Three bars: %s. Receivables rose from %s to %s days of revenue while '
         'quarterly revenue fell from %s million to %s million dollars.</desc>'
         % ("; ".join("%s, %d days" % (q, round(x)) for q, _, _, x in d), round(d[0][3]), round(d[-1][3]),
            num(d[0][1], 1), num(d[-1][1], 1))]
    for gl in range(0, top + 1, 100):
        g.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="var(--grid)" stroke-width="1"/>'
                 % (L, W0 - R, sy(gl), sy(gl)))
        g.append('<text x="%d" y="%.1f" class="tick" text-anchor="end">%d</text>' % (L - 10, sy(gl) + 4, gl))
    bw = 64
    gap = (W0 - R - L - len(d) * bw) / float(len(d) + 1)
    for i, (q, rev, ar, x) in enumerate(d):
        bx = L + gap + i * (bw + gap)
        g.append('<rect x="%.1f" y="%.1f" width="%d" height="%.1f" rx="4" fill="var(--warm)"/>'
                 % (bx, sy(x), bw, H - B - sy(x)))
        g.append('<text x="%.1f" y="%.1f" class="tick tick-strong" text-anchor="middle">%d d</text>'
                 % (bx + bw / 2.0, sy(x) - 8, round(x)))
        g.append('<text x="%.1f" y="%d" class="tick" text-anchor="middle">%s</text>' % (bx + bw / 2.0, H - B + 18, esc(q)))
    g.append('<text x="%d" y="%.1f" class="varnum">+%d%% vs %s</text>'
             % (W0 - R + 12, sy(d[-1][3]) + 4, round(rise * 100), esc(d[0][0].split()[0])))
    g.append('<text x="%d" y="%d" class="tick">days</text>' % (L, T - 9))
    g.append("</svg>")
    body = "".join('<tr><td>%s</td><td class="num">%s</td><td class="num">%s</td><td class="num">%s</td></tr>'
                   % (esc(q), num(rev, 3), num(ar, 3), num(x, 1)) for q, rev, ar, x in d)
    table = ('<details><summary>The numbers in this figure</summary><div class="tbl-wrap"><table>'
             '<caption>Poseidon Concepts 2012, Canadian dollars in millions; days are receivables over '
             'quarterly revenue times 91.25</caption><thead><tr><th>Quarter</th><th class="num">Revenue</th>'
             '<th class="num">Receivables</th><th class="num">Days</th></tr></thead><tbody>%s</tbody></table>'
             '</div></details>' % body)
    return "\n".join(g), table


# ================================================== the scores and the bench ==
def results():
    """(case, test year) -> the indices and score in mscore-results.csv, for
    every case that has a score."""
    out = {}
    with open(RESULTS, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            try:
                m = float(r["M_score"])
            except ValueError:
                continue
            v = {k: float(r[k]) for k in ORDER}
            v["M"] = m
            out[(r["case"], r["test_year"])] = v
    return out


def cut_control():
    standard, loose = CUTS
    return f'''           <div class="slider-row">
             <label for="thr">Cut-off</label>
             <input id="thr" type="range" min="-4" max="-1" step="0.01" value="{standard:.2f}" data-loose="{loose:.2f}">
             <span class="mono" id="thrVal">{num(standard)}</span>
           </div>'''


def check_cutoff():
    """Check 66. Compare the bench's own decision at every step with the filed scores."""
    with open(PAGE, encoding="utf-8") as fh:
        page = fh.read()
    errors = []
    control = cut_control()
    if page.count(control) != 1:
        errors.append("published cut-offs differ from the results header")
    scores = results()
    shown = re.findall(r"/\*m:([^,]+),([^*]+)\*/m:([^,]+),", page)
    if sorted(shown) != sorted((c, y, "%.6f" % v["M"]) for (c, y), v in scores.items()):
        errors.append("bench scores differ from the results")
    line_rule = re.search(r"\.is-moved\s+#b-line\s+\.cut\s*\{([^}]*)}", page)
    if (not line_rule or not re.search(r"stroke\s*:\s*var\(\s*--danger\s*\)", line_rule[1])
            or not re.search(r"stroke-dasharray\s*:\s*[1-9]\d*\s+[1-9]\d*", line_rule[1])):
        errors.append("the chosen cut-off lost its dashed danger line")
    # Exercise the pure function, including unscored cases. Compare unrounded
    # scores: a displayed tie can still be a flag at the slider's precision.
    fn = re.search(r"function cutState\(.*?\n}", page, re.S)
    if not fn:
        return errors + ["missing cut-off decision"]
    start, stop, step = (round(float(x) * 100) for x in
                         re.search(r'min="([^"]+)" max="([^"]+)" step="([^"]+)"', control).groups())
    cuts = [i / 100 for i in range(start, stop + 1, step)]
    standard, loose = CUTS
    values = [r["M"] for r in scores.values()] + [None]
    js = (f"const [standard,loose]={json.dumps(CUTS)}, cuts={json.dumps(cuts)};\n"
          + fn.group() + "\nconsole.log(JSON.stringify("
          + json.dumps(values) + ".map(m=>cuts.map(c=>cutState(m,c)))));")
    run = subprocess.run(["node", "-"], input=js, text=True, capture_output=True, timeout=60)
    if run.returncode:
        return errors + ["cut-off decision failed to run"]
    for m, states in zip(values, json.loads(run.stdout)):
        hit = m is not None and loose < m <= standard
        expected = [dict(moved=c != standard, flagged=m is not None and m > c,
                         hindsight=hit and m > c) for c in cuts]
        if states != expected:
            errors.append("cut-off decision disagrees with the results")
            break

    # Run the actual rendering functions against small stand-ins for their DOM
    # nodes. This checks that the decisions reach the marks and the explanation,
    # without depending on the spelling or layout of the JavaScript statements.
    render = re.search(r"function renderCut\(\).*?\n}", page, re.S)
    draw = re.search(r"function drawLine\(.*?\n}", page, re.S)
    if not render or not draw:
        return errors + ["missing cut-off rendering"]
    harness = r'''
class Node {
  constructor(tag) { this.tag=tag; this.children=[]; this.attrs={}; this.textContent=""; this.classes=new Set();
    this.classList={toggle:(name,on)=>on?this.classes.add(name):this.classes.delete(name)}; }
  setAttribute(k,v) { this.attrs[k]=String(v); }
  appendChild(n) { this.children.push(n); return n; }
  removeChild(n) { this.children.splice(this.children.indexOf(n),1); }
  get firstChild() { return this.children[0]; }
  set innerHTML(v) { this.children=[]; }
}
const nodes={}; for (const id of ["thrVal","b-verdict","b-line",".cut-choice",".cut-limit"]) nodes[id]=new Node(id);
const bench=new Node("bench"), tabsHost=new Node("tabs"), thrEl=new Node("input");
const document={querySelector:s=>s===".bench"?bench:nodes[s], getElementById:id=>nodes[id], createElementNS:(ns,tag)=>new Node(tag)};
function el(tag,cls,text) { const n=new Node(tag); n.setAttribute("class",cls); n.textContent=text; return n; }
function svg(tag,attrs) { const n=new Node(tag); for(const [k,v] of Object.entries(attrs)) n.setAttribute(k,v); return n; }
function fmt(n,d=2) { return n.toFixed(d); }
const CASES=values.map((m,i)=>({m,tab:"case "+i,vlabel:"standing"}));
CASES.forEach(()=>tabsHost.appendChild(new Node("button")));
let current;
'''
    exercise = r'''
function has(n,c) { return (n.attrs.class || "").split(/\s+/).includes(c); }
for (const cut of cuts) for (current of CASES) {
  thrEl.valueAsNumber=cut; renderCut();
  const moved=cut!==standard, flagged=current.m!==null && current.m>cut;
  if (bench.classes.has("is-moved")!==moved) throw Error("moved state");
  for (let i=0;i<CASES.length;i++) {
    const c=CASES[i], tab=tabsHost.children[i];
    if (tab.classes.has("is-flagged")!==(moved && c.m!==null && c.m>cut)) throw Error("tab flag");
    if (tab.attrs["aria-selected"]!==String(c===current)) throw Error("selected tab");
  }
  const verdict=nodes["b-verdict"].children[0];
  if (has(verdict,"is-flagged")!==(moved && flagged)) throw Error("verdict flag");
  const marks=nodes["b-line"].firstChild.children.filter(n=>n.tag==="circle" || has(n,"tick-strong"));
  if (marks.length!==(current.m===null?0:2) || marks.some(n=>has(n,"is-flagged")!==(moved && flagged))) throw Error("score marks");
  const crossing=CASES.some(c=>c.m!==null && c.m>loose && c.m<=standard && c.m>cut);
  const message=nodes[".cut-choice"].textContent.toLowerCase();
  if (crossing!==message.includes("after you knew about the fraud")) throw Error("hindsight explanation");
}
'''
    js = (f"const [standard,loose]={json.dumps(CUTS)}, cuts={json.dumps(cuts)}, values={json.dumps(values)};\n"
          + harness + fn.group() + "\n" + draw.group() + "\n" + render.group() + "\n" + exercise)
    run = subprocess.run(["node", "-"], input=js, text=True, capture_output=True, timeout=60)
    if run.returncode:
        errors.append("cut-off rendering disagrees with the decisions")
    return errors


def filed():
    """(case, period, line item) -> (test year, prior year) as filed."""
    with open(CSV, newline="", encoding="utf-8") as fh:
        return {(r["case"], r["period"], r["line_item"]): (r["test_year"], r["prior_year"])
                for r in csv.DictReader(fh)}


def as_filed(x):
    """An input as the bench prints it: thousands separators, a loss in
    brackets, anything that is not a number as written."""
    if not re.match(r"^-?\d+(\.\d+)?$", x):
        return x
    v = float(x)
    s = "{:,}".format(int(v)) if v == int(v) else "{:,}".format(abs(v))
    s = s.lstrip("-")
    return "(%s)" % s if v < 0 else s


def put_scores(page):
    res, inp = results(), filed()
    def key(k, table, what):
        k = tuple(k.split(","))
        if k not in table:
            sys.exit("flagged_figures: no %s for %s" % (what, ",".join(k)))
        return table[k]
    page = re.sub(r"<!--m:([^>]*?)-->.*?<!--/m-->",
                  lambda mo: "<!--m:%s-->%s<!--/m-->" % (mo.group(1), num(key(mo.group(1), res, "score")["M"])),
                  page, flags=re.S)
    page = re.sub(r"/\*m:([^*]*?)\*/.*?/\*/m\*/",
                  lambda mo: "/*m:%s*/m:%.6f,\n  v:{%s},/*/m*/" % (
                      mo.group(1), key(mo.group(1), res, "score")["M"],
                      ",".join("%s:%.6f" % (k, key(mo.group(1), res, "score")[k]) for k in ORDER)),
                  page, flags=re.S)
    def inrow(mo):
        t, p = key(mo.group(1), inp, "input")
        return '/*in:%s*/["%s","%s","%s"],/*/in*/' % (mo.group(1), mo.group(2), as_filed(t), as_filed(p))
    page = re.sub(r'/\*in:([^*]*?)\*/\["([^"]*)",.*?/\*/in\*/', inrow, page, flags=re.S)
    return page


# ============================================================ the timeline ==
WORDS = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
         "eleven", "twelve")


def tl_lede(page):
    """How long the regulator or court took, from the moment the market
    learned to the finding, read from the page's timeline data."""
    m = re.search(r"var TL = \[(.*?)\];", page, re.S)
    if not m:
        sys.exit("flagged_figures: no timeline data")
    gaps = [(name, float(f) - float(b)) for name, b, f in re.findall(
        r'name:"([^"]+)".*?bust:\[([\d.]+),.*?find:\[([\d.]+),', m.group(1))]
    far = [name for name, g in gaps if g > 10]
    rest = [g for name, g in gaps if g <= 10]
    if not far or not rest:
        sys.exit("flagged_figures: the timeline lede assumes some findings over a decade and some under")
    return ("in %s case%s (%s) more than a decade later, and in the others %s to %s years later."
            % (WORDS[len(far)], "" if len(far) == 1 else "s", " and ".join(far),
               WORDS[int(round(min(rest)))], WORDS[int(round(max(rest)))]))


# ============================================================== the writing ==
def put(page, key, content, anchor_before=None, anchor_after=None):
    """Write content between <!--fig:key--> and <!--/fig:key-->. On the first
    run the markers are placed before or after an anchor string that must
    occur exactly once."""
    a, b = "<!--fig:%s-->" % key, "<!--/fig:%s-->" % key
    block = a + "\n" + content + "\n" + b
    if a in page:
        return re.sub(re.escape(a) + r".*?" + re.escape(b), lambda _m: block, page, count=1, flags=re.S)
    anchor = anchor_before or anchor_after
    if page.count(anchor) != 1:
        sys.exit("flagged_figures: anchor for %s found %d times" % (key, page.count(anchor)))
    if anchor_before:
        return page.replace(anchor, block + "\n" + anchor)
    return page.replace(anchor, anchor + "\n" + block)


def main():
    t, p, pos = load()
    v = indices(t, p)
    page = open(PAGE, encoding="utf-8").read()
    before = page
    page = put(page, "fh-cut", cut_control())
    page = put(page, "fh-contrib", fig_contrib(v),
               anchor_before='   <h3 id="the-specification-used-and-its-one-weakness">')
    page = put(page, "fh-specs", fig_specs(t, p),
               anchor_before='   <p class="src"><b>Reproductions cross-checked.</b>')
    svg, table = fig_poseidon(pos)
    page = put(page, "fh-poseidon", '<div class="fh-fig">' + svg + "</div>",
               anchor_after='<div id="pos-chart">')
    page = put(page, "fh-poseidon-table", table,
               anchor_before='   <p class="src"><b>Figures</b> <span class="tag">VERIFIED</span> Re MacKenzie')
    page = put_scores(page)
    page = re.sub(r"<!--tl:lede-->.*?<!--/tl-->", lambda _m: "<!--tl:lede-->%s<!--/tl-->" % tl_lede(page),
                  page, flags=re.S)
    if "\u2014" in re.sub(r"(?s)<!--fig:.*?-->", "", "".join(re.findall(r"(?s)<!--fig:.*?<!--/fig:[^>]*-->", page))):
        sys.exit("flagged_figures: an em dash in generated text")
    if page != before:
        open(PAGE, "w", encoding="utf-8").write(page)
        print("flagged_figures: wrote flagged-in-hindsight.html (M = %s)" % num(v["M"], 4))
    else:
        print("flagged_figures: nothing to change")


if __name__ == "__main__":
    main()
