# -*- coding: utf-8 -*-
"""Two drawn figures for the IFRS 15 Judgment Trainer, read from the page's own item bank.

The bank is the JSON block <script id="bank"> inside ifrs15-judgment-trainer.html.
This module reads it, computes every number it draws, and writes two inline SVG
figures between marker comments (the five-step figure at the top of the Drill tab,
the worked catch-up in the Reference tab), each with a title, a
description and a table of its numbers:

  ifrs-steps   How many of the bank's items test each of the five steps, split
               into determinate and judgment items, with the items that sit
               outside the five steps shown apart.
  ifrs-mod04   The cumulative catch-up in item MOD-04 (IFRS 15 Illustrative
               Example 8): revenue to date before and after the modification,
               with progress rounded to one decimal place as Example 8 rounds it.

The MOD-04 amounts are read from the item's scenario text, and the computed
transaction price, progress, cumulative revenue and catch-up are checked against
the item's own answer before anything is drawn. Step names are read from the
page's STEPS table. Nothing is typed here. Running it twice changes nothing the
second time.

Run:  python3 build/ifrs15_figures.py      (then build/build_site.py)
"""
import html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "ifrs15-judgment-trainer.html")
FIVE = ("step_1_contract", "step_2_performance_obligations", "step_3_transaction_price",
        "step_4_allocation", "step_5_recognition")
WORDS = "zero one two three four five six seven eight nine ten eleven twelve".split()


def esc(s):
    return html.escape(str(s), quote=True)


def cu(x):
    return "CU%s" % format(int(round(x)), ",")


def amt(x):
    return format(int(round(x)), ",")


def word(n):
    return WORDS[n] if 0 <= n < len(WORDS) else str(n)


def load(page):
    m = re.search(r'<script id="bank" type="application/json">(.*?)</script>', page, re.S)
    bank = json.loads(m.group(1))
    names = dict(re.findall(r'^\s*(\w+):\s*"([^"]+)"', page[page.index("var STEPS = {"):page.index("var STEP_ORDER")], re.M))
    order = json.loads(re.search(r"var STEP_ORDER = (\[[^\]]*\]);", page).group(1))
    return bank, names, order


# ================================================================ the steps ==
def fig_steps(bank, names, order):
    items = bank["items"]
    if len(items) != bank["meta"]["item_count"]:
        sys.exit("ifrs15_figures: the bank holds %d items, its meta says %d" % (len(items), bank["meta"]["item_count"]))
    cnt = {k: {"determinate": 0, "judgment": 0} for k in order}
    for it in items:
        cnt[it["step"]][it["type"]] += 1
    tot = {k: sum(cnt[k].values()) for k in order}
    inside = [k for k in order if k in FIVE]
    outside = [k for k in order if k not in FIVE]
    n_all, n_in = len(items), sum(tot[k] for k in inside)

    def split(k):
        a, b = names[k].split(" \u00b7 ", 1)
        return a, b

    W, L, R, T, rowH = 640, 322, 48, 18, 44
    gapH = 44
    H = T + rowH * len(inside) + gapH + rowH * len(outside) + 6
    top = max(tot.values())
    span = W - L - R
    def bw(n): return n / float(top) * span

    rows = []
    g = ['<svg viewBox="0 0 %d %d" width="%d" role="img" aria-labelledby="ifs-t ifs-d">' % (W, H, W),
         '<title id="ifs-t">Where the %d items sit in the five steps</title>' % n_all,
         '<desc id="ifs-d">%s</desc>' % esc(
             "Five steps in order, each with a bar of its items split into determinate and judgment items. "
             + "; ".join("%s, %s: %d items, %d determinate and %d judgment"
                         % (split(k)[0], split(k)[1].lower(), tot[k], cnt[k]["determinate"], cnt[k]["judgment"])
                         for k in inside)
             + ". Outside the five steps: "
             + "; ".join("%s, %d items" % (split(k)[0].lower(), tot[k]) for k in outside) + ".")]
    y0 = T + rowH / 2.0
    y_last = T + rowH * (len(inside) - 1) + rowH / 2.0
    g.append('<line x1="20" x2="20" y1="%.1f" y2="%.1f" stroke="var(--rule-strong)" stroke-width="2"/>' % (y0, y_last))
    def row(k, y, n_label, faint):
        a, b = split(k)
        if faint:
            g.append('<circle cx="20" cy="%.1f" r="5" fill="var(--paper)" stroke="var(--rule-strong)" stroke-width="1.5"/>' % y)
        else:
            g.append('<circle cx="20" cy="%.1f" r="11" fill="var(--paper)" stroke="var(--ink-2)" stroke-width="1.5"/>' % y)
            g.append('<text x="20" y="%.1f" class="ex-n" text-anchor="middle">%s</text>' % (y + 4, esc(n_label)))
        main = a if faint else b[0].upper() + b[1:]
        g.append('<text x="44" y="%.1f" class="ex-l">%s</text>' % (y + 5, esc(main)))
        x = L
        for kind, fill in (("determinate", "var(--accent)"), ("judgment", "var(--judgment)")):
            n = cnt[k][kind]
            if not n:
                continue
            w = bw(n)
            g.append('<rect x="%.1f" y="%.1f" width="%.1f" height="18" fill="%s"/>' % (x, y - 9, w - 1.5, fill))
            if w >= 14:
                g.append('<text x="%.1f" y="%.1f" class="ex-in" text-anchor="middle">%d</text>' % (x + (w - 1.5) / 2.0, y + 4, n))
            x += w
        g.append('<text x="%.1f" y="%.1f" class="ex-big">%d</text>' % (x + 8, y + 5, tot[k]))
    for i, k in enumerate(inside):
        row(k, T + rowH * i + rowH / 2.0, str(i + 1), False)
    ys = T + rowH * len(inside) + gapH / 2.0
    g.append('<line x1="0" x2="%d" y1="%.1f" y2="%.1f" stroke="var(--rule)"/>' % (W, ys + 4, ys + 4))
    g.append('<text x="44" y="%.1f" class="ex-t">outside the five steps</text>' % (ys + 22))
    for i, k in enumerate(outside):
        row(k, T + rowH * len(inside) + gapH + rowH * i + rowH / 2.0, "", True)
    g.append("</svg>")

    most = max(inside, key=lambda k: tot[k])
    jshare = max(inside, key=lambda k: (cnt[k]["judgment"] / float(tot[k]), tot[k]))
    det_all = sum(cnt[k]["determinate"] for k in order)
    jud_all = n_all - det_all
    para = ("<p class=\"ex-point\">%s of the %d items test the five steps and %s sit beside them. %s, %s, "
            "carries the most, %d. %s, %s, has the largest share of items the bank types as judgment: %d of its %d.</p>"
            % (word(n_in).capitalize() if n_in < len(WORDS) else n_in, n_all, word(n_all - n_in),
               split(most)[0], split(most)[1].lower(), tot[most],
               split(jshare)[0], split(jshare)[1].lower(), cnt[jshare]["judgment"], tot[jshare]))
    legend = ('<div class="ex-legend"><span><span class="ex-sw" style="background:var(--accent)"></span>Determinate, %d</span>'
              '<span><span class="ex-sw" style="background:var(--judgment)"></span>Judgment, %d</span></div>'
              % (det_all, jud_all))
    body = "".join('<tr><td>%s</td><td class="num">%d</td><td class="num">%d</td><td class="num">%d</td></tr>'
                   % (esc(names[k]), cnt[k]["determinate"], cnt[k]["judgment"], tot[k]) for k in order)
    table = ('<details class="ex-det"><summary>The numbers in this figure</summary><div class="tablewrap"><table>'
             '<thead><tr><th>Step</th><th class="num">Determinate</th><th class="num">Judgment</th><th class="num">Items</th></tr></thead>'
             '<tbody>%s<tr><td>All items</td><td class="num">%d</td><td class="num">%d</td><td class="num">%d</td></tr>'
             '</tbody></table></div></details>' % (body, det_all, jud_all, n_all))
    return ('<figure class="ex-fig" aria-labelledby="ifs-h"><span class="label" id="ifs-h">The bank by step</span>\n'
            + para + "\n" + "\n".join(g) + "\n" + legend + "\n" + table + "\n</figure>")


# ================================================================== MOD-04 ==
def mod04(bank):
    it = [i for i in bank["items"] if i["id"] == "MOD-04"]
    if len(it) != 1:
        sys.exit("ifrs15_figures: MOD-04 not found once in the bank")
    it = it[0]
    s, ans = it["scenario"], it["answer"]
    def grab(pat):
        m = re.findall(pat, s)
        if len(m) != 1:
            sys.exit("ifrs15_figures: MOD-04 scenario: %r matched %d times" % (pat, len(m)))
        return float(m[0].replace(",", ""))
    v = {
        "fixed": grab(r"fixed consideration of CU([\d,]+)"),
        "bonus": grab(r"bonus of CU([\d,]+)"),
        "cost": grab(r"Expected costs are CU([\d,]+)"),
        "incurred": grab(r"incurred CU([\d,]+) of costs"),
        "pct0_stated": grab(r"is (\d+) per cent complete"),
        "rec0": grab(r"has recognised CU([\d,]+) of revenue"),
        "fixed_up": grab(r"fixed consideration rises by CU([\d,]+)"),
        "cost_up": grab(r"expected costs rise by CU([\d,]+)"),
    }
    v["tp0"] = v["fixed"]                          # bonus constrained out at inception
    v["pct0"] = v["incurred"] / v["cost"]
    v["tp1"] = v["fixed"] + v["fixed_up"] + v["bonus"]
    v["cost1"] = v["cost"] + v["cost_up"]
    v["pct1_exact"] = v["incurred"] / v["cost1"]
    v["pct1"] = round(v["pct1_exact"] * 1000) / 1000.0   # one decimal place of a percentage, as Example 8 shows it
    v["rev1"] = v["tp1"] * v["pct1"]
    v["rev1_exact"] = v["tp1"] * v["pct1_exact"]
    v["catch"] = v["rev1"] - v["rec0"]
    v["catch_exact"] = v["rev1_exact"] - v["rec0"]
    # the item's own numbers must agree before anything is drawn
    if abs(v["pct0"] * 100 - v["pct0_stated"]) > 1e-9 or abs(v["tp0"] * v["pct0"] - v["rec0"]) > 0.5:
        sys.exit("ifrs15_figures: MOD-04 year-one figures do not agree with each other")
    for want in (cu(v["tp1"]), "%.1f per cent" % (v["pct1"] * 100), cu(v["rev1"]), cu(v["catch"]), cu(v["cost1"])):
        if want not in ans:
            sys.exit("ifrs15_figures: MOD-04 answer does not state %s" % want)
    # the answer's note on the rounding: the two cost figures progress is struck
    # from, and the catch-up the unrounded progress would give
    note = "(%s over %s, rounded as Example 8 rounds it; unrounded, the catch-up is %s)" % (
        format(int(v["incurred"]), ","), format(int(v["cost1"]), ","), cu(v["catch_exact"]))
    if note not in ans:
        sys.exit("ifrs15_figures: MOD-04 answer does not state %s" % note)
    if "Example 8" not in it["authority"]:
        sys.exit("ifrs15_figures: MOD-04 no longer cites Example 8")
    return it, v


# ================================================================== TP-09 ==
def tp09(bank):
    """The answer's share of each sale is the payment over the commitment,
    both read from the item's own scenario."""
    it = [i for i in bank["items"] if i["id"] == "TP-09"]
    if len(it) != 1:
        sys.exit("ifrs15_figures: TP-09 not found once in the bank")
    it = it[0]
    s, ans = it["scenario"], it["answer"]
    def grab(pat):
        m = re.findall(pat, s)
        if len(m) != 1:
            sys.exit("ifrs15_figures: TP-09 scenario: %r matched %d times" % (pat, len(m)))
        return float(m[0].replace(",", ""))
    commit = grab(r"commits to buy at least CU([\d,]+)")
    pay = grab(r"payment of CU([\d,]+)")
    share = int(round(100.0 * pay / commit))
    want = "so the %s reduces revenue as the products are transferred, about %d per cent of each sale against the %s commitment." % (
        cu(pay), share, cu(commit))
    if want not in ans:
        sys.exit("ifrs15_figures: TP-09 answer does not state %s" % want)
    return share


def fig_mod04(bank):
    it, v = mod04(bank)
    p0, p1 = "%.1f%%" % (v["pct0"] * 100), "%.1f%%" % (v["pct1"] * 100)
    W, L, R, T, rowH = 640, 176, 24, 34, 74
    H = T + rowH + 8 + 44 + 12
    hi = v["tp1"]
    def X(a): return L + a / hi * (W - L - R)
    g = ['<svg viewBox="0 0 %d %d" width="%d" role="img" aria-labelledby="ifm-t ifm-d">' % (W, H, W),
         '<title id="ifm-t">The cumulative catch-up in item MOD-04</title>',
         '<desc id="ifm-d">%s</desc>' % esc(
             "Two bars on one scale. Before the change, at the end of year one: transaction price %s, %s complete, "
             "revenue to date %s. After the change: transaction price %s with the bonus included, progress %s of "
             "%s costs, %s rounded to one decimal as in Illustrative Example 8, revenue to date %s. The difference, "
             "%s, is recognised at the modification date as a cumulative catch-up."
             % (cu(v["tp0"]), p0, cu(v["rec0"]), cu(v["tp1"]), amt(v["incurred"]), amt(v["cost1"]), p1,
                cu(v["rev1"]), cu(v["catch"])))]
    rows = (("Before the change", "end of year one", v["tp0"], v["pct0"], v["cost"], v["rec0"]),
            ("After the change", "modification date", v["tp1"], v["pct1"], v["cost1"], v["rev1"]))
    for i, (a, b, tp, pct, cost, rev) in enumerate(rows):
        y = T + rowH * i + 8
        pc = "%.1f%%" % (pct * 100)
        g.append('<text x="%d" y="%d" class="ex-l" text-anchor="end">%s</text>' % (L - 12, y + 13, esc(a)))
        g.append('<text x="%d" y="%d" class="ex-t" text-anchor="end">%s</text>' % (L - 12, y + 29, esc(b)))
        g.append('<text x="%d" y="%d" class="ex-t">costs %s / %s = %s</text>' % (L, y - 2, amt(v["incurred"]), amt(cost), pc))
        g.append('<rect x="%d" y="%d" width="%.1f" height="24" fill="var(--surface-sunk)" stroke="var(--rule-strong)"/>'
                 % (L, y + 4, X(tp) - L))
        if i == 0:   # room inside the open part of the bar
            g.append('<text x="%.1f" y="%d" class="ex-t2" text-anchor="end">price %s</text>' % (X(tp) - 6, y + 20, cu(tp)))
        else:        # the open part holds the catch-up label
            g.append('<text x="%.1f" y="%d" class="ex-t" text-anchor="end">price %s</text>' % (X(tp) - 2, y - 2, cu(tp)))
        g.append('<rect x="%d" y="%d" width="%.1f" height="24" fill="var(--accent)"/>' % (L, y + 4, X(v["rec0"]) - L))
        g.append('<text x="%d" y="%d" class="ex-in">%s</text>' % (L + 8, y + 20, cu(v["rec0"])))
        if i == 1:
            g.append('<rect x="%.1f" y="%d" width="%.1f" height="24" fill="var(--judgment)"/>'
                     % (X(v["rec0"]), y + 4, X(v["rev1"]) - X(v["rec0"])))
            g.append('<text x="%.1f" y="%d" class="ex-big">catch-up %s</text>' % (X(v["rev1"]) + 8, y + 21, cu(v["catch"])))
        g.append('<text x="%d" y="%d" class="ex-t">revenue to date: %s of %s = %s</text>'
                 % (L, y + 44, pc, cu(tp), cu(rev)))
    g.append("</svg>")
    para = ('<p class="ex-point">In item MOD-04 the change to the floor plan is not a separate contract, so revenue to date is '
            'recomputed at the new price and the new progress, and the difference is recognised at once: '
            '%s of %s is %s, less the %s already recognised, a catch-up of %s.</p>'
            % (p1, cu(v["tp1"]), cu(v["rev1"]), cu(v["rec0"]), cu(v["catch"])))
    note = ('<p class="hint ex-note">Progress is %s of %s, %.2f per cent, rounded to %.1f per cent as Illustrative '
            'Example 8 rounds it. Unrounded, revenue to date would be %s and the catch-up %s.</p>'
            % (amt(v["incurred"]), amt(v["cost1"]), v["pct1_exact"] * 100, v["pct1"] * 100,
               cu(v["rev1_exact"]), cu(v["catch_exact"])))
    t = [("Transaction price", cu(v["tp0"]), cu(v["tp1"])),
         ("Expected costs", cu(v["cost"]), cu(v["cost1"])),
         ("Costs incurred", cu(v["incurred"]), cu(v["incurred"])),
         ("Progress", "%.1f%%" % (v["pct0"] * 100), p1 + " (%.2f%% unrounded)" % (v["pct1_exact"] * 100)),
         ("Revenue to date", cu(v["rec0"]), cu(v["rev1"])),
         ("Recognised at the modification date", "", cu(v["catch"]))]
    body = "".join('<tr><td>%s</td><td class="num">%s</td><td class="num">%s</td></tr>' % (esc(a), esc(b), esc(c)) for a, b, c in t)
    table = ('<details class="ex-det"><summary>The numbers in this figure</summary><div class="tablewrap"><table>'
             '<thead><tr><th>Line</th><th class="num">Before</th><th class="num">After</th></tr></thead>'
             '<tbody>%s</tbody></table></div></details>' % body)
    return ('<figure class="ex-fig" aria-labelledby="ifm-h"><span class="label" id="ifm-h">Worked: a cumulative catch-up</span>\n'
            + para + "\n" + "\n".join(g) + "\n" + note + "\n" + table + "\n</figure>")


STYLE = """<style>
.ex-figs{display:grid;grid-template-columns:minmax(0,1fr);gap:var(--s6);max-width:760px;margin:0 0 var(--s7)}
.ex-top{margin:var(--s5) 0 var(--s6)}
.ex-fig{margin:0;padding-bottom:var(--s5);border-bottom:1px solid var(--rule)}
.ex-fig .label{display:block;margin-bottom:var(--s2)}
.ex-fig svg{display:block;max-width:100%;height:auto;margin:var(--s4) 0 var(--s3)}
.ex-point{font-family:var(--f-display);font-size:17px;line-height:1.55;color:var(--ink-2);max-width:var(--measure);margin:0}
.ex-note{max-width:var(--measure);margin:0 0 var(--s3)}
.ex-l{font-family:var(--f-ui);font-size:14px;fill:var(--ink)}
.ex-t{font-family:var(--f-mono);font-size:11px;fill:var(--ink-3)}
.ex-t2{font-family:var(--f-mono);font-size:11px;fill:var(--ink-2)}
.ex-n{font-family:var(--f-mono);font-size:12px;font-weight:500;fill:var(--ink)}
.ex-big{font-family:var(--f-mono);font-size:13px;font-weight:500;fill:var(--ink)}
.ex-in{font-family:var(--f-mono);font-size:12px;font-weight:500;fill:var(--paper)}
.ex-legend{display:flex;flex-wrap:wrap;gap:var(--s4);font-family:var(--f-mono);font-size:12px;color:var(--ink-2);margin-bottom:var(--s3)}
.ex-legend>span{display:inline-flex;align-items:center;gap:6px}
.ex-sw{width:12px;height:10px;display:inline-block}
.ex-det summary{cursor:pointer;font-size:13px;color:var(--ink-2);padding:4px 0}
.ex-det summary:focus-visible{outline:2px solid var(--focus);outline-offset:2px}
.ex-det table{font-size:13px}
.ex-det td{padding:8px var(--s3) 8px 0}
</style>"""


def put(page, key, content, anchor_before):
    a, b = "<!--fig:%s-->" % key, "<!--/fig:%s-->" % key
    block = a + "\n" + content + "\n" + b
    if a in page:
        return re.sub(re.escape(a) + r".*?" + re.escape(b), lambda _m: block, page, count=1, flags=re.S)
    if page.count(anchor_before) != 1:
        sys.exit("ifrs15_figures: anchor for %s found %d times" % (key, page.count(anchor_before)))
    return page.replace(anchor_before, block + "\n" + anchor_before)


def main():
    page = open(PAGE, encoding="utf-8").read()
    before = page
    bank, names, order = load(page)
    tp09(bank)
    # The five-step figure opens the Drill tab, so a reader sees it before the first item;
    # the worked catch-up stays with the reference material.
    steps = '<div class="ex-figs ex-top">\n' + fig_steps(bank, names, order) + "\n</div>"
    worked = '<div class="ex-figs">\n' + fig_mod04(bank) + "\n</div>"
    page = put(page, "ifrs-style", STYLE, anchor_before="</head>")
    page = put(page, "ifrs-steps", steps, anchor_before='    <div class="layout">')
    page = put(page, "ifrs-figures", worked, anchor_before='      <div class="filters">')
    gen = "".join(re.findall(r"(?s)<!--fig:.*?<!--/fig:[^>]*-->", page))
    if "\u2014" in gen:
        sys.exit("ifrs15_figures: an em dash in generated text")
    if page != before:
        open(PAGE, "w", encoding="utf-8").write(page)
        print("ifrs15_figures: wrote ifrs15-judgment-trainer.html")
    else:
        print("ifrs15_figures: nothing to change")


if __name__ == "__main__":
    main()
