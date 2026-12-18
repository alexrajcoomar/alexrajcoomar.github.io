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

It also writes one block that is not a figure but feeds one:

  fh-cutoff    the scores and both cut-offs the detection bench's slider
               reads, from mscore-results.csv, and the danger pair the line
               is drawn in once a reader moves it off the standard cut-off,
               from site.css, with its contrast measured on every surface it
               sits on. The page's script types no score of its own.

Nothing here is typed: the coefficients are the model's, the inputs are the
CSV's, and every sentence that carries a number is written from the numbers.
Running it twice changes nothing the second time.

Run:  python3 build/flagged_figures.py      (then build/build_site.py)
"""
import csv, html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "flagged-in-hindsight.html")
CSV = os.path.join(ROOT, "inputs-as-filed.csv")

WEIGHT = {"DSRI": 0.920, "GMI": 0.528, "AQI": 0.404, "SGI": 0.892, "DEPI": 0.115,
          "SGAI": -0.172, "LVGI": -0.327, "TATA": 4.679}
CONST = -4.84
CUTS = (-1.78, -2.22)
ORDER = ("DSRI", "GMI", "AQI", "SGI", "DEPI", "SGAI", "LVGI", "TATA")
SHORT = {"DSRI": "receivables", "GMI": "gross margin", "AQI": "asset quality",
         "SGI": "sales growth", "DEPI": "depreciation", "SGAI": "SG&A",
         "LVGI": "leverage", "TATA": "accruals"}
LONG = {"DSRI": "Days sales in receivables", "GMI": "Gross margin", "AQI": "Asset quality",
        "SGI": "Sales growth", "DEPI": "Depreciation rate", "SGAI": "SG&A intensity",
        "LVGI": "Leverage", "TATA": "Total accruals to assets"}

ITEMS = {  # line item as filed -> field
    "Revenue": "sales", "Cost of sales": "cogs", "SG&A": "sga",
    "Depreciation and amortization": "dep", "Net income": "ico",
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


def indices(t, p, sec=True, timber=False, tata=None):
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
def fig_specs(t, p):
    base = indices(t, p)
    forms = [
        ("Cash-flow accruals", "the form used on this page", base),
        ("Working-capital accruals", "timber depletion left out",
         indices(t, p, tata=wc_accruals(t, p, t["dep"]))),
        ("Working-capital accruals", "timber depletion counted with it",
         indices(t, p, tata=wc_accruals(t, p, t["dep"] + t["depletion"]))),
        ("Timber as a hard asset", "in asset quality, beside property",
         indices(t, p, sec=False, timber=True)),
    ]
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


# ================================================================ the cut-off ==
RESULTS = os.path.join(ROOT, "mscore-results.csv")
SITE_CSS = os.path.join(ROOT, "site.css")
CASE_CSS = os.path.join(ROOT, "case-method.css")
SOFT = (0.12, 0.16)  # the moved flag zone: the danger ink at this opacity, light and dark


def load_results():
    """The scored test years and the two cut-offs, from mscore-results.csv.
    The cut-offs are read from its flag columns, and every YES or no in them
    must agree with the score, or nothing is written."""
    with open(RESULTS, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    cols = [c for c in rows[0] if c.startswith("flag_at_")]
    cuts = sorted((float(c[len("flag_at_"):]) for c in cols), reverse=True)
    if tuple(cuts) != CUTS:
        sys.exit("flagged_figures: mscore-results.csv flags at %s; this module draws %s" % (cuts, CUTS))
    scores = {}
    for r in rows:
        key = "%s %s" % (r["case"], r["test_year"])
        try:
            m = float(r["M_score"])
        except ValueError:
            scores[key] = None
            continue
        for c in cols:
            want = "YES" if m > float(c[len("flag_at_"):]) else "no"
            if r[c] != want:
                sys.exit("flagged_figures: %s says %s at %s for M = %s" % (key, r[c], c, r["M_score"]))
        scores[key] = m
    return scores


def hexes(css, selector):
    """Every colour a rule whose selector begins with `selector` sets, in order."""
    out = []
    for m in re.finditer(r"([^{}]*)\{([^{}]*)\}", css):
        if m.group(1).strip().startswith(selector):
            out += re.findall(r"#[0-9a-fA-F]{6}\b", m.group(2))
    return out


def danger_pair():
    """The site's danger ink, light then dark, as site.css gives it to the
    danger callout. Nothing here picks a red of its own."""
    css = open(SITE_CSS, encoding="utf-8").read()
    light = hexes(css, ".cal-danger,.cal-bug")
    dark = hexes(css, ':root[data-theme="dark"] .cal-danger,')
    if not light or not dark:
        sys.exit("flagged_figures: site.css no longer carries the danger callout's pair")
    return light[0].lower(), dark[0].lower()


def surfaces():
    """The bench's panel and the tab strip's panel-2, light then dark, from
    case-method.css, the sheet this page draws its tokens from."""
    css = open(CASE_CSS, encoding="utf-8").read()
    def tok(block, name):
        m = re.search(r"--%s:(#[0-9a-fA-F]{6})" % name, block)
        if not m:
            sys.exit("flagged_figures: case-method.css has no --%s" % name)
        return m.group(1).lower()
    light = re.search(r":root\{(.*?)\}", css, re.S).group(1)
    dark = re.search(r':root\[data-theme="dark"\]\{(.*?)\}', css, re.S).group(1)
    return {"light": (tok(light, "panel"), tok(light, "panel-2"), tok(light, "paper")),
            "dark": (tok(dark, "panel"), tok(dark, "panel-2"), tok(dark, "paper"))}


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def over(fg, a, bg):
    return tuple(round(a * f + (1 - a) * b) for f, b in zip(rgb(fg), rgb(bg)))


def lum(c):
    c = rgb(c) if isinstance(c, str) else c
    def ch(v):
        v /= 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(v) for v in c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a, b):
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def fig_cutoff():
    """What the bench's slider needs to say what moving it means: the scores
    and cut-offs it reads, and the danger pair the moved line is drawn in,
    proved against every surface it sits on before it is written."""
    scores = load_results()
    page = open(PAGE, encoding="utf-8").read()
    tabs = [t.replace("<br>", " ") for t in re.findall(r'\btab:"([^"]+)"', page)]
    missing = [t for t in tabs if t not in scores]
    if not tabs or missing:
        sys.exit("flagged_figures: the bench's cases %s have no row in mscore-results.csv" % missing)
    static = re.search(r'<input id="thr" type="range"[^>]*\bvalue="([^"]+)"', page)
    if not static or float(static.group(1)) != CUTS[0]:
        sys.exit("flagged_figures: the slider does not start at the standard cut-off of %s" % num(CUTS[0]))
    d_light, d_dark = danger_pair()
    surf = surfaces()
    proof = []
    for face, ink, alpha in (("light", d_light, SOFT[0]), ("dark", d_dark, SOFT[1])):
        panel, panel2, paper = surf[face]
        zone = over(ink, alpha, panel)
        for what, bg, floor in (("text on the bench", panel, 4.5), ("a mark on the tab strip", panel2, 3.0),
                                ("a mark on the moved flag zone", zone, 3.0), ("a mark against its paper ring", paper, 3.0)):
            r = ratio(ink, bg)
            if r < floor:
                sys.exit("flagged_figures: the danger ink %s is %.2f:1 as %s in the %s face, under %.1f:1"
                         % (ink, r, what, face, floor))
            proof.append("%s %s %.2f:1" % (face, what, r))
    data = {"standard": CUTS[0], "loose": CUTS[1],
            "scores": {k: scores[k] for k in sorted(scores)}}
    soft = lambda h, a: "rgba(%d,%d,%d,%s)" % (rgb(h) + (("%.2f" % a).rstrip("0"),))
    dark_rule = "--danger:%s;--danger-soft:%s" % (d_dark, soft(d_dark, SOFT[1]))
    style = (
        "<style>\n"
        "/* The moved cut-off. Generated by build/flagged_figures.py from site.css's danger pair;\n"
        "   measured: %s. */\n"
        ".bench{--danger:%s;--danger-soft:%s}\n"
        '@media (prefers-color-scheme: dark){:root:not([data-theme="light"]) .bench{%s}}\n'
        ':root[data-theme="dark"] .bench{%s}\n'
        ".bench.moved input[type=range]{accent-color:var(--danger)}\n"
        ".bench .verdict.v-moved{border-color:var(--danger);color:var(--danger);border-style:dashed}\n"
        ".bench .verdict.v-moved::before{background:var(--danger)}\n"
        ".bench-tabs button.moved{text-decoration:underline dashed var(--danger);text-decoration-thickness:2px;text-underline-offset:5px}\n"
        ".bench .thr-off{fill:var(--danger)}\n"
        ".thr-back{font:inherit;letter-spacing:inherit;color:var(--ink);background:transparent;border:1px solid var(--edge);"
        "border-radius:0;padding:4px 10px;cursor:pointer}\n"
        ".thr-back:hover{color:var(--accent)}\n"
        ".thr-note{border-left:3px dashed var(--danger);padding:2px 0 2px 12px;margin:12px 0 0;font-size:.95rem;color:var(--ink)}\n"
        ".thr-note:empty{display:none}\n"
        "</style>"
        % ("; ".join(proof), d_light, soft(d_light, SOFT[0]), dark_rule, dark_rule))
    blob = '<script type="application/json" id="fh-cut">%s</script>' % json.dumps(data, sort_keys=True)
    return style + "\n" + blob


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
    page = put(page, "fh-contrib", fig_contrib(v),
               anchor_before='   <h3 id="the-specification-used-and-its-one-weakness">')
    page = put(page, "fh-specs", fig_specs(t, p),
               anchor_before='   <p class="src"><b>Reproductions cross-checked.</b>')
    svg, table = fig_poseidon(pos)
    page = put(page, "fh-poseidon", '<div class="fh-fig">' + svg + "</div>",
               anchor_after='<div id="pos-chart">')
    page = put(page, "fh-cutoff", fig_cutoff(), anchor_before='   <div class="bench">')
    page = put(page, "fh-poseidon-table", table,
               anchor_before='   <p class="src"><b>Figures</b> <span class="tag">VERIFIED</span> Re MacKenzie')
    if "\u2014" in re.sub(r"(?s)<!--fig:.*?-->", "", "".join(re.findall(r"(?s)<!--fig:.*?<!--/fig:[^>]*-->", page))):
        sys.exit("flagged_figures: an em dash in generated text")
    if page != before:
        open(PAGE, "w", encoding="utf-8").write(page)
        print("flagged_figures: wrote flagged-in-hindsight.html (M = %s)" % num(v["M"], 4))
    else:
        print("flagged_figures: nothing to change")


if __name__ == "__main__":
    main()
