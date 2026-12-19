# -*- coding: utf-8 -*-
"""Write chip-ledger.html from content/chip-ledger.json.

A conversation with an AI chatbot about NVIDIA's margins, checked claim by
claim against company releases, with its supplier arithmetic recomputed, two
runs of quarterly gross margins drawn on one scale, and six worked questions
whose numbers are made up. Nothing is typed: every figure is an input from
the content file or is computed here. The module refuses a quarter whose
lines do not add to its net income, a margin series that disagrees with the
quarter, a claim whose verdict its own figures no longer support, and a
source cited and not listed.

Check 60 in build/build_site.py renders the region again and refuses the build
when the page differs.

Run:  python3 build/chip_ledger.py
"""
import json, os
import case_page as cp
from case_page import esc, fixed, money, num

PAGE = "chip-ledger.html"
TITLE = "The Chip Ledger"
DATA = os.path.join(cp.ROOT, "content", "chip-ledger.json")
WHO = "chip_ledger"
VERDICTS = (("ok", "Confirmed"), ("part", "Partly"), ("no", "Does not hold"))


def load():
    return json.load(open(DATA, encoding="utf-8"))


def _hold(ok, why):
    if not ok:
        raise SystemExit("%s: %s" % (WHO, why))


def musd(x):
    return money(x, "$", "m", 1)


def busd(x):
    return money(x, "$", "bn", 2)


def usd(x):
    return money(x, "$", "", 0)


def facts(d=None):
    d = d or load()
    q, p = d["quarter"], d["practice"]
    f = {"d": d, "q": q, "p": p}
    f["gross"] = q["revenue"] - q["cost"]
    f["opex"] = q["rd"] + q["sga"]
    f["oper"] = f["gross"] - f["opex"]
    f["pretax"] = f["oper"] + q["other"]
    _hold(f["pretax"] - q["tax"] == q["net"], "the quarter's lines do not add to its net income")
    pc = lambda x: 100.0 * x / q["revenue"]
    f["pc"] = {k: pc(v) for k, v in (("cost", q["cost"]), ("gross", f["gross"]), ("opex", f["opex"]), ("other", q["other"]),
                                     ("tax", q["tax"]), ("net", q["net"]), ("oper", f["oper"]))}
    f["etr"] = 100.0 * q["tax"] / f["pretax"]
    nv, mu = d["margins"]["nvidia"], d["margins"]["micron"]
    _hold(nv[-1][1] == q["margin"] and round(f["pc"]["gross"], 1) == q["margin"],
          "the margin series does not end on the quarter's own gross margin")
    _hold(mu[-1][1] == d["micron"]["company"], "the Micron series does not end on the company margin the claim cites")
    f["ends"] = {}
    for k, s in (("nvidia", nv), ("micron", mu)):
        hi, lo = max(s, key=lambda x: x[1]), min(s, key=lambda x: x[1])
        f["ends"][k] = {"hi": hi, "lo": lo, "span": hi[1] - lo[1], "n": len(s)}
    f["below"] = [x for x in mu if x[1] < 0]
    f["gains"] = [(a, g, n, 100.0 * g / n, n - g) for a, g, n in d["gains"]]
    _hold(f["gains"][-1][2] == q["net"], "the gains table's last quarter is not the quarter on the page")
    broke = [x for x in nv if x[1] < d["floor"]]
    _hold(len(broke) == 1 and broke[0][0] == d["charge"]["quarter"], "the 45% forecast is no longer broken by the one quarter named")
    f["broke"] = broke[0]
    b = d["backout"]
    f["back"] = [(n, paid, m, paid * (100 - m) / 100.0) for n, paid, m in b["rows"]]
    f["paid"] = sum(x[1] for x in f["back"])
    f["under"] = sum(x[3] for x in f["back"])
    _hold(f["paid"] == d["bom"]["claimed"], "the supplier rows do not add to the bill of materials the claim names")
    f["under_pc"], f["paid_pc"] = 100.0 * f["under"] / b["price"], 100.0 * f["paid"] / b["price"]

    x = p["fab"]
    f["fab_oi"] = x["sales"] - x["variable"] - x["fixed"]
    f["fab_vol"] = (x["sales"] - x["variable"]) * (100 - x["volume_fall"]) / 100.0 - x["fixed"]
    f["fab_px"] = x["sales"] * (100 - x["price_fall"]) / 100.0 - x["variable"] - x["fixed"]
    f["fab_vol_pc"] = 100.0 * (f["fab_vol"] / f["fab_oi"] - 1)
    f["fab_px_pc"] = 100.0 * (f["fab_px"] / f["fab_oi"] - 1)
    f["dol"] = (x["sales"] - x["variable"]) / float(f["fab_oi"])
    _hold(f["fab_px"] < f["fab_vol"], "the price fall no longer hurts more than the volume fall")

    m = p["make"]
    f["buy"], f["make"] = m["units"] * m["buy"] / 1e6, m["design"] + m["units"] * m["unit"] / 1e6
    f["even"] = m["design"] * 1e6 / (m["buy"] - m["unit"])
    _hold(f["make"] < f["buy"], "making the chip no longer costs less, and the card says it does")

    s = p["slots"]
    for k in "AB":
        c = s[k]
        f["cm" + k] = c["price"] - c["variable"]
        f["slot" + k] = f["cm" + k] / float(c["slots"])
        f["all" + k] = f["slot" + k] * s["total"] / 1e6
    _hold(f["cmA"] > f["cmB"] and f["slotA"] < f["slotB"], "the two rankings of the chips no longer disagree")

    w = p["wafer"]
    units, value = sum(g[1] for g in w["grades"]), sum(g[1] * g[2] for g in w["grades"])
    f["wafer"] = [(n, u, u * v, w["cost"] * u / float(units), w["cost"] * u * v / float(value)) for n, u, v in w["grades"]]
    f["wafer_value"], f["wafer_units"] = value, units
    low = f["wafer"][-1]
    _hold(low[2] < low[3] and low[2] > low[4], "the low grade no longer shows a loss under one split only")

    v = p["memory"]
    f["std_qty"] = v["made"] * v["std_gb"]
    f["price_var"] = (v["paid"] - v["std_price"]) * v["bought"] / 1e6
    f["qty_var"] = (v["used"] - f["std_qty"]) * v["std_price"] / 1e6
    f["static_var"] = (v["used"] - v["planned"] * v["std_gb"]) * v["std_price"] / 1e6
    _hold(f["qty_var"] > 0 > f["static_var"], "the wrong budget no longer flips the sign of the quantity variance")

    g = p["cluster"]
    r = g["rate"] / 100.0
    f["npv"] = [g["yearly"] * (1 - (1 + r) ** -n) / r - g["cost"] for n in g["lives"]]
    _hold(f["npv"][0] < 0 < f["npv"][1], "the useful life no longer decides whether the cluster pays back")
    h = p["life"]
    f["dep0"] = h["cost"] / float(h["was"])
    f["nbv"] = h["cost"] - f["dep0"] * h["after"]
    f["dep1"] = f["nbv"] / (h["now"] - h["after"])
    f["dep_wrong"] = h["cost"] / float(h["now"])
    return f


def _claims(f):
    """What the chatbot said, how it holds, and why."""
    d, q, e = f["d"], f["q"], f["ends"]
    g1 = f["gains"][0]
    return [
        ("ok", f"Revenue was {busd(q['revenue'] / 1000.0)}, gross margin {fixed(q['margin'], 1)}% and net income {busd(q['net'] / 1000.0)}.",
         f"Every line agrees with the release, and the lines add: gross profit {musd(f['gross'])}, less operating expenses {musd(f['opex'])}, plus other income {musd(q['other'])}, less tax {musd(q['tax'])}, is {musd(q['net'])}.", ("q3",)),
        ("ok", "Gains on equity investments lifted the net margin.",
         f"They were {musd(g1[1])} in {g1[0]}, {fixed(g1[3], 1)}% of that quarter&#8217;s net income, and had fallen to {fixed(f['gains'][-1][3], 1)}% by {f['gains'][-1][0]}.", ("q2", "q3")),
        ("ok", "Memory makers lost money in 2023.",
         f"Micron&#8217;s gross margin was below zero for {len(f['below'])} quarters in a row, {f['below'][0][0]} to {f['below'][-1][0]}, and reached {fixed(e['micron']['lo'][1], 1)}%.", ("mu23",)),
        ("part", f"The margin is guided down to {q['guide'][0]} to {q['guide'][1]}% because memory costs rose.",
         "The range is in the release. The reason is not: the release never mentions memory.", ("q3",)),
        ("part", f"Buyers depreciate their chips over {d['lives'][0]} to {d['lives'][1]} years.",
         f"Alphabet moved its servers from {d['lives'][0]} to {d['lives'][1]} years. One buyer is not all of them, and this page holds no source for the rest.", ("goog",)),
        ("no", f"High-bandwidth memory earns a margin of {num(d['micron']['claimed'][0], 1)} to {num(d['micron']['claimed'][1], 1)}% at the memory makers.",
         f"The label is wrong. Micron&#8217;s {fixed(d['micron']['company'], 1)}% is the whole company, and its {d['micron']['cloud']}% is a cloud unit that sells more than this memory. Neither is a margin on high-bandwidth memory alone.", ("mu",)),
        ("no", f"The parts in a B200 cost {usd(d['bom']['claimed'])}.",
         f"No source for that number was found. Epoch AI estimates about {usd(d['bom']['estimate'])}, of which memory is {usd(d['bom']['memory'])}. NVIDIA publishes neither.", ("epoch",)),
        ("no", f"NVIDIA&#8217;s gross margin will never fall below {d['floor']}%.",
         f"This one was Alex&#8217;s own forecast, and it had already failed. The margin was {fixed(f['broke'][1], 1)}% in {f['broke'][0]}, a quarter with about {busd(d['charge']['billion'])} of charges, mostly for inventory.", ("r23", "p23")),
    ]


def _hundred(f):
    pc = f["pc"]
    rows = [("Cost of revenue", pc["cost"], 0), ("Research, selling and administration", pc["opex"], 0), ("Income tax", pc["tax"], 0),
            ("Net income", pc["net"], 1)]
    top = max(r[1] for r in rows)
    out = []
    for i, (n, v, hot) in enumerate(rows):
        y, w = i * 48, 340 * v / top
        out.append('<text class="l" x="0" y="%d">%s</text><rect class="%s" x="0" y="%d" width="%.1f" height="16"/>'
                   '<text class="t" x="%.1f" y="%d">$%s</text>' % (y + 13, esc(n), "hot" if hot else "bar", y + 20, w, w + 8, y + 33, fixed(v, 2)))
    says = ", ".join("%s $%s" % (n, fixed(v, 2)) for n, v, _h in rows)
    return ('<figure class="cp-fig"><svg viewBox="0 0 420 %d" role="img" aria-label="Where each $100 of sales went: %s">%s</svg>'
            '<figcaption>Where each $100 of NVIDIA&#8217;s sales went in %s. The four bars pass $100 by the $%s of other income that came in beside sales.</figcaption></figure>'
            % (len(rows) * 48 - 8, esc(says), "".join(out), f["q"]["label"], fixed(pc["other"], 2)))


def _margins(f):
    """Two series on one vertical scale, each across its own quarters."""
    W, HT, LO, HI = 300, 170, -40, 100
    y = lambda v: 14 + (HI - v) * HT / float(HI - LO)
    out = []
    for n, (k, name) in enumerate((("nvidia", "NVIDIA"), ("micron", "Micron"))):
        s, e = f["d"]["margins"][k], f["ends"][k]
        X0 = 40
        oy = n * 244
        x = lambda i: X0 + i * (W - 10) / float(len(s) - 1)
        out.append('<g transform="translate(0 %d)"><text class="t" x="0" y="0">%s</text>' % (oy + 14, name))
        for g in (0, 50, 100):
            out.append('<line class="%s" x1="%d" x2="%d" y1="%.1f" y2="%.1f"/><text class="l" x="32" y="%.1f" text-anchor="end">%d%%</text>'
                       % ("zero" if g == 0 else "ax", X0, X0 + W - 10, y(g), y(g), y(g) + 4, g))
        out.append('<polyline class="ln" points="%s"/>' % " ".join("%.1f,%.1f" % (x(i), y(v)) for i, (_q, v) in enumerate(s)))
        for q, v in (e["hi"], e["lo"]):
            i = [a[0] for a in s].index(q)
            right = x(i) > X0 + W * 0.7
            # a label that would sit across the 100% line goes above it
            ly = y(v) + 14 if v == e["lo"][1] else y(v) - 7 if y(v) - 20 > y(100) else y(100) - 5
            out.append('<circle class="hot" cx="%.1f" cy="%.1f" r="3.5"/><text class="t" x="%.1f" y="%.1f" text-anchor="%s">%s%%</text>'
                       % (x(i), y(v), x(i) + (-8 if right else 8), ly, "end" if right else "start", fixed(v, 1)))
        out.append('<text class="l" x="%d" y="%.1f">%s</text><text class="l" x="%d" y="%.1f" text-anchor="end">%s</text></g>'
                   % (X0, y(LO) + 24, s[0][0], X0 + W - 10, y(LO) + 24, s[-1][0]))
    a, b = f["ends"]["nvidia"], f["ends"]["micron"]
    lab = "Quarterly gross margin. NVIDIA between %s%% and %s%%; Micron between %s%% and %s%%" % tuple(
        fixed(v, 1) for v in (a["lo"][1], a["hi"][1], b["lo"][1], b["hi"][1]))
    rows = "".join('<tr><th scope="row">%s</th><td class="num">%d</td><td>%s%% in %s</td><td>%s%% in %s</td><td class="num">%s</td></tr>'
                   % (nm, e["n"], fixed(e["hi"][1], 1), e["hi"][0], fixed(e["lo"][1], 1), e["lo"][0], fixed(e["span"], 1))
                   for nm, e in (("NVIDIA", a), ("Micron", b)))
    return ('<figure class="cp-fig"><svg viewBox="0 0 340 474" role="img" aria-label="%s">%s</svg>'
            '<figcaption>GAAP gross margin by quarter, on one vertical scale. Fiscal years differ: NVIDIA&#8217;s ends in January and Micron&#8217;s around the start of September.</figcaption></figure>'
            '\n<div class="cm-tblwrap"><table><caption>The range of each run, in percentage points</caption><thead><tr><th scope="col">Company</th><th scope="col" class="num">Quarters</th>'
            '<th scope="col">Highest</th><th scope="col">Lowest</th><th scope="col" class="num">Points</th></tr></thead><tbody>%s</tbody></table></div>' % (esc(lab), "".join(out), rows))


def _cards(f):
    p = f["p"]
    x, m, s, w, v, g, h = (p[k] for k in ("fab", "make", "slots", "wafer", "memory", "cluster", "life"))
    A, B = s["A"], s["B"]
    top, mid, low = f["wafer"]
    cap = lambda n: n.lower()
    return [
        ("Price falls hurt more than volume falls",
         f"A memory maker sells {busd(x['sales'])} with {busd(x['variable'])} of variable cost and {busd(x['fixed'])} of fixed cost. Which is worse, selling {x['volume_fall']}% fewer chips or cutting the price by {x['price_fall']}%?",
         f"Profit starts at {busd(f['fab_oi'])}. Fewer chips take some variable cost with them, so profit falls to {busd(f['fab_vol'])}, down {num(abs(f['fab_vol_pc']))}%. A lower price saves nothing, so profit falls to {busd(f['fab_px'])}, down {num(abs(f['fab_px_pc']))}%. Operating leverage of {num(f['dol'], 1)} explains the first result and not the second."),
        ("Buy the chip, or design one",
         f"A data centre needs {num(m['units'])} chips. It can buy them at {usd(m['buy'])} each, or finish its own design for {musd(m['design'])} more and make them at {usd(m['unit'])} each. It has already spent {musd(m['spent'])} on the design.",
         f"Buying costs {musd(f['buy'])} and making costs {musd(f['make'])}, so make them. The {musd(m['spent'])} is spent either way and stays out of the comparison. The two are equal at about {num(f['even'])} chips, so the answer rests on the volume forecast."),
        ("Rank by the thing you are short of",
         f"Packaging slots are the limit: {num(s['total'])} a month. Chip A earns {usd(f['cmA'])} after variable cost and takes {A['slots']} slots. Chip B earns {usd(f['cmB'])} and takes {B['slots']}. Which goes first?",
         f"Chip B. It earns {usd(f['slotB'])} a slot against {usd(f['slotA'])}, or {musd(f['allB'])} a month against {musd(f['allA'])}. Ranking by profit per chip picks the wrong one."),
        ("The low grade that only looks unprofitable",
         f"One lot costs {usd(w['cost'])} and yields {top[1]} {cap(top[0])}-grade chips worth {usd(top[2])}, {mid[1]} {cap(mid[0])}-grade worth {usd(mid[2])} and {low[1]} {cap(low[0])}-grade worth {usd(low[2])}. Should the low grade be dropped?",
         f"No. Split the cost by chip count and the low grade carries {usd(low[3])}, a loss of {usd(low[3] - low[2])}. Split it by sales value and it carries {usd(low[4])}, a profit of {usd(low[2] - low[4])}. The lot costs the same either way, so dropping it only loses {usd(low[2])} of sales."),
        ("Paid more, or used more?",
         f"The plan was {num(v['planned'])} chips with {v['std_gb']} GB of memory each at ${v['std_price']} a GB. The plant made {num(v['made'])}, bought {num(v['bought'] / 1e6, 1)}m GB at ${v['paid']} and used {num(v['used'] / 1e6, 1)}m GB. Explain the memory cost.",
         f"The price cost {musd(f['price_var'])} more than standard on what was bought. {num(v['made'])} chips should use {num(f['std_qty'] / 1e6, 2)}m GB, so usage ran {musd(f['qty_var'])} over. Judged against the original plan, usage would look {musd(abs(f['static_var']))} under, which is only because fewer chips were made."),
        ("How long does a chip last?",
         f"A cluster costs {musd(g['cost'])} and earns {musd(g['yearly'])} a year, at {g['rate']}%. Does it pay back over {g['lives'][0]} years, and over {g['lives'][1]}? Separately, {musd(h['cost'])} of servers were to last {h['was']} years. After {'one' if h['after'] == 1 else h['after']}, the estimate becomes {h['now']}.",
         f"Over {g['lives'][0]} years the net present value is {musd(f['npv'][0])}. Over {g['lives'][1]} it is {musd(f['npv'][1])}. The estimate makes the decision. For the servers, depreciation drops from {musd(f['dep0'])} a year to {musd(f['dep1'])}: the {musd(f['nbv'])} still on the books is spread over the {h['now'] - h['after']} years left. Starting again from cost gives {musd(f['dep_wrong'])}, which is wrong."),
    ]


def region(d=None):
    """The generated region of the page, exactly as check 60 expects it."""
    f = facts(d)
    d, q = f["d"], f["q"]
    S = cp.Sources(d["sources"], WHO)
    claims = _claims(f)
    tally = {k: sum(1 for c in claims if c[0] == k) for k, _n in VERDICTS}
    names = dict(VERDICTS)

    s1 = (f'<p class="cm-lede">Gross margin was {fixed(q["margin"], 1)}%. Net income was {fixed(f["pc"]["net"], 1)}% of sales. The distance between them is everything that never touches a chip&#8217;s cost: research, selling, administration and tax. {S.cite("q3")}</p>\n'
          + _hundred(f))
    body = ""
    for k, said, why, src in claims:
        body += ('<article class="cp-card"><p class="cp-v %s">%s</p><h3>%s</h3><p class="why">%s %s</p></article>\n' % (k, names[k], said, why, S.cite(*src)))
    s2 = (f'<p class="cm-lede">{len(claims)} statements from the conversation. {tally["ok"]} are confirmed, {tally["part"]} hold in part and {tally["no"]} do not hold.</p>\n<div class="cp-cards">\n{body}</div>')
    gains = "".join('<tr><th scope="row">%s</th><td class="num">%s</td><td class="num">%s</td><td class="num">%s%%</td></tr>'
                    % (a, num(g), num(n), fixed(pc, 1)) for a, g, n, pc, _x in f["gains"])
    s2 += (f'\n<div class="cm-tblwrap"><table><caption>Gains on equity investments, $ millions {S.cite("q2", "q3")}</caption><thead><tr><th scope="col">Quarter</th><th scope="col" class="num">Gains</th>'
           f'<th scope="col" class="num">Net income</th><th scope="col" class="num">Share</th></tr></thead><tbody>{gains}</tbody></table></div>')
    b = d["backout"]
    rows = "".join('<tr><th scope="row">%s</th><td class="num">%s</td><td class="num">%s%%</td><td class="num">%s</td></tr>'
                   % (esc(n), usd(paid), num(m, 1), "$" + fixed(u, 2)) for n, paid, m, u in f["back"])
    s3 = (f'<p class="cm-lede">The chatbot took what NVIDIA is said to pay for parts, removed each supplier&#8217;s gross margin, and concluded that only about {num(f["under_pc"], 0)}% of a {usd(b["price"])} chip is physical cost. NVIDIA publishes none of these inputs.</p>'
          f'\n<div class="cm-tblwrap"><table><caption>The chatbot&#8217;s inputs, recomputed</caption><thead><tr><th scope="col">Part</th><th scope="col" class="num">Paid</th><th scope="col" class="num">Margin</th><th scope="col" class="num">Left</th></tr></thead>'
          f'<tbody>{rows}</tbody><tfoot><tr><th scope="row">Total</th><td class="num">{usd(f["paid"])}</td><td></td><td class="num">${fixed(f["under"], 2)}</td></tr></tfoot></table></div>'
          f'\n<p>The arithmetic is right: {usd(f["under"])} is {fixed(f["under_pc"], 2)}% of {usd(b["price"])}. The conclusion is not. A supplier&#8217;s gross profit still has to pay for its own research, selling costs and tax. And its cost of revenue is not all physical either. A chip foundry&#8217;s is largely depreciation on machines, and those machines were another company&#8217;s sales.</p>'
          '\n<p>Follow any cost back far enough and it becomes somebody else&#8217;s revenue. The chain ends in wages, energy, raw materials and the return on capital, not in a small number of dollars of sand.</p>')
    s4 = ('<p class="cm-lede">A high margin today says little about how far it can fall. Micron carries heavy fixed costs and sells at market prices, and its margin has swung much further than NVIDIA&#8217;s.</p>\n'
          + _margins(f))
    s5 = ('<p class="cm-lede">These numbers are made up. The questions are the ones the conversation kept running into.</p>\n<div class="cp-cards">\n'
          + "".join('<article class="cp-card"><h3>%s</h3>\n<p>%s</p>\n<div class="cp-try"><details><summary>Show the answer</summary><p>%s</p></details></div></article>\n' % c for c in _cards(f)) + "</div>")
    s6 = (f'<p>On 4 December 2026 NVIDIA told the SEC its quarterly report would be late. The notice disclosed material weaknesses in internal control over financial reporting, and said the company&#8217;s earlier conclusion that those controls worked should no longer be relied on. It also said the weaknesses had not caused a misstatement in statements already issued. {S.cite("nt")}</p>'
          f'\n<p>The report was filed on 9 December, with the same revenue and net income. It says disclosure controls were not effective at the end of the quarter. {S.cite("tenq")}</p>'
          '\n<p>For a reader of this page the two facts sit together. Every line of the quarter above agrees with the release, and agreeing with a release is a test of copying. Whether the process behind the release can be trusted is a different test, and here the company&#8217;s own filing says the controls fell short.</p>')
    s7 = ('<ul><li>NVIDIA&#8217;s quarter, its gains and all of its quarterly margins were read again in its own releases on 19 December 2026.</li>'
          '<li>Micron&#8217;s quarterly margins were collected from its releases on 4 December 2026. Only the latest was checked a second time.</li>'
          '<li>The SEC filings were read on 4 December 2026, except Alphabet&#8217;s annual report and NVIDIA&#8217;s late report, which were found through a search and read only in summary.</li>'
          '<li>The bill of materials and the supplier margins are a chatbot&#8217;s numbers. They are shown to test its reasoning, not as facts.</li>'
          '<li>This is a study of accounting, not investment advice.</li></ul>\n<h3>Sources</h3>\n' + S.listing())
    secs = [cp.section(i, rail, hid, t, b_) for i, (rail, hid, t, b_) in enumerate((
        ("The quarter", "quarter", "Where $100 of sales went", s1),
        ("The claims", "claims", "What the AI said, tested", s2),
        ("The chain", "chain", "The physical cost that was not", s3),
        ("Over time", "margins", "How far a margin can fall", s4),
        ("Worked", "worked", "Six questions behind the argument", s5),
        ("Controls", "controls", "The numbers agree. The controls did not pass", s6),
        ("Limits", "limits", "What was checked, and when", s7)), 1)]
    return cp.region(
        ["Cost analysis", "%d claims checked" % len(claims)], TITLE,
        "Alex asked an AI chatbot why NVIDIA&#8217;s margins are so high, then checked what it said against the companies&#8217; own releases. "
        f"{tally['no']} of {len(claims)} statements did not hold, and one of those was his own.",
        "<b>Who did what.</b> The conversation, the questions and the forecast are Alex&#8217;s. An AI agent looked up the filings, wrote the code that "
        "computes every figure, and helped write the worked questions and this page. Company figures carry a source. The numbers in the worked "
        "questions are invented and describe no company.",
        "", secs)


def stale():
    return cp.stale(PAGE, region(), "build/chip_ledger.py")


if __name__ == "__main__":
    print("%s: %s" % (PAGE, "written" if cp.write(PAGE, TITLE, region()) else "already current"))
