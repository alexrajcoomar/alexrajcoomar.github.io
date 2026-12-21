# -*- coding: utf-8 -*-
"""Write chip-ledger.html from content/chip-ledger.json.

A conversation with an AI chatbot about NVIDIA's margins, checked claim by
claim against company releases, with its supplier arithmetic recomputed, two
runs of quarterly gross margins drawn on one scale, and twenty exam dies
(thirteen AFM 382, seven AFM 291) whose practice numbers are made up. Each
die carries a course rule, a worked case, self-grading questions, a trap
and a diagram. Nothing is typed: every figure is an input from the content
file or is computed here. The module refuses a quarter whose lines do not
add to its net income, a margin series that disagrees with the quarter, a
claim whose verdict its own figures no longer support, and a source cited
and not listed.

Check 64 in build/build_site.py renders the region again and refuses the build
when the page differs.

Run:  python3 build/chip_ledger.py
"""
import json, math, os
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


def cad(x, dp=0):
    return money(x, "$", "", dp)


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
    f["pc"] = {k: pc(v) for k, v in (("cost", q["cost"]), ("gross", f["gross"]), ("opex", f["opex"]),
                                     ("rd", q["rd"]), ("sga", q["sga"]), ("other", q["other"]),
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
    f["cvp_cm"] = x["sales"] - x["variable"]
    f["cvp_cmr"] = 100.0 * f["cvp_cm"] / x["sales"]
    f["cvp_be"] = x["fixed"] / (f["cvp_cm"] / float(x["sales"]))
    f["cvp_oi_target"] = x["ni_target"] / (1 - x["tax"] / 100.0)
    f["cvp_sales_target"] = (x["fixed"] + f["cvp_oi_target"]) / (f["cvp_cm"] / float(x["sales"]))
    f["cvp_trap"] = (x["fixed"] + x["ni_target"]) / (f["cvp_cm"] / float(x["sales"]))
    _hold(f["fab_px"] < f["fab_vol"], "the price fall no longer hurts more than the volume fall")
    _hold(abs(f["cvp_oi_target"] - 6) < 1e-9 and abs(f["cvp_sales_target"] - 17.5) < 1e-9,
          "the after-tax target no longer grosses up to the sales the die names")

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
    f["af"] = [(1 - (1 + r) ** -n) / r for n in g["lives"]]
    f["payback"] = g["cost"] / float(g["yearly"])
    f["pi6"] = f["npv"][1] / float(g["cost"])
    _hold(f["npv"][0] < 0 < f["npv"][1], "the useful life no longer decides whether the cluster pays back")
    h = p["life"]
    f["dep0"] = h["cost"] / float(h["was"])
    f["nbv"] = h["cost"] - f["dep0"] * h["after"]
    f["dep1"] = f["nbv"] / (h["now"] - h["after"])
    f["dep_wrong"] = h["cost"] / float(h["now"])
    f["dep_diff"] = f["dep0"] - f["dep1"]

    L = p["learn"]
    rate = L["rate"] / 100.0
    f["lc_b"] = math.log(rate) / math.log(2)
    f["lc_avg8"] = L["first"] * (L["n"] ** f["lc_b"])
    f["lc_tot8"] = f["lc_avg8"] * L["n"]
    f["lc_avg4"] = L["first"] * (rate ** 2)
    f["lc_tot4"] = f["lc_avg4"] * 4
    f["lc_next4"] = f["lc_tot8"] - f["lc_tot4"]
    f["lc_trap"] = 4 * f["lc_avg8"]
    _hold(abs(f["lc_avg8"] - L["first"] * (rate ** 3)) < 1e-9, "eight batches are no longer three doublings")

    sp = p["spoil"]
    f["sp_spoiled"] = sp["inspected"] - sp["good"]
    f["sp_normal"] = sp["normal_pc"] / 100.0 * sp["good"]
    f["sp_abn"] = f["sp_spoiled"] - f["sp_normal"]
    _hold(f["sp_normal"] == 88 and f["sp_abn"] == 32, "spoilage no longer uses good units as the base")

    j = p["job"]
    f["jc_pohr"] = j["budget_oh"] / float(j["budget_mh"])
    f["jc_job"] = j["dm"] + j["dl"] + f["jc_pohr"] * j["job_mh"]
    f["jc_applied"] = f["jc_pohr"] * j["actual_mh"]
    f["jc_diff"] = j["actual_oh"] - f["jc_applied"]
    f["jc_trap_rate"] = j["actual_oh"] / float(j["actual_mh"])
    _hold(j["wip"] + j["fg"] + j["cogs"] == f["jc_applied"], "applied overhead no longer sits in the three named balances")
    f["jc_pr_wip"] = f["jc_diff"] * j["wip"] / float(f["jc_applied"])
    f["jc_pr_fg"] = f["jc_diff"] * j["fg"] / float(f["jc_applied"])
    f["jc_pr_cogs"] = f["jc_diff"] * j["cogs"] / float(f["jc_applied"])
    _hold(f["jc_diff"] == 300000 and f["jc_pr_cogs"] == 210000, "the job-costing under-application no longer prorates as the die says")

    a = p["abc"]
    setups = a["setups_cons"] + a["setups_cust"]
    hours = a["hrs_cons"] + a["hrs_cust"]
    units = a["units_cons"] + a["units_cust"]
    f["abc_rate_setup"] = a["setup"] / float(setups)
    f["abc_rate_eng"] = a["eng"] / float(hours)
    f["abc_oh_cons"] = f["abc_rate_setup"] * a["setups_cons"] + f["abc_rate_eng"] * a["hrs_cons"]
    f["abc_oh_cust"] = f["abc_rate_setup"] * a["setups_cust"] + f["abc_rate_eng"] * a["hrs_cust"]
    f["abc_pu_cons"] = f["abc_oh_cons"] / float(a["units_cons"])
    f["abc_pu_cust"] = f["abc_oh_cust"] / float(a["units_cust"])
    f["abc_plant"] = (a["setup"] + a["eng"]) / float(units)
    f["abc_trap"] = a["setup"] / float(a["setups_cust"])
    _hold(abs(f["abc_oh_cons"] + f["abc_oh_cust"] - (a["setup"] + a["eng"])) < 1e-6, "ABC overhead no longer adds to the two pools")

    bgt = p["budget"]
    f["mb_prod"] = bgt["sales_q1"] + bgt["end_fg_pc"] / 100.0 * bgt["sales_q2"] - bgt["beg_fg"]
    end_dm = bgt["end_dm_pc"] / 100.0 * bgt["next_prod"] * bgt["stacks"]
    f["mb_purch"] = f["mb_prod"] * bgt["stacks"] + end_dm - bgt["beg_dm"]
    f["mb_purch_usd"] = f["mb_purch"] * bgt["px"]
    cash = bgt["cash_beg"] + bgt["receipts"] - bgt["payments"] - bgt["min_cash"]
    f["mb_deficit"] = -cash
    f["mb_borrow"] = math.ceil(f["mb_deficit"] / float(bgt["borrow_mult"])) * bgt["borrow_mult"]
    _hold(f["mb_prod"] == 52000 and f["mb_purch"] == 425600 and f["mb_borrow"] == 6000000,
          "the master budget no longer produces the quantities the die names")

    fx = p["flex"]
    cm = fx["price"] - fx["var"]
    f["fb_static"] = fx["qs"] * cm - fx["fixed"]
    f["fb_fb"] = fx["qa"] * cm - fx["fixed"]
    f["fb_actual"] = fx["actual_oi"]
    f["fb_fbv"] = f["fb_actual"] - f["fb_fb"]
    f["fb_svv"] = f["fb_fb"] - f["fb_static"]
    mx = p["mix"]
    used = {"H": mx["used_h"], "M": mx["used_m"]}
    spx = {"H": mx["sp_h"], "M": mx["sp_m"]}
    mix_b = {"H": mx["mix_h"] / 100.0, "M": mx["mix_m"] / 100.0}
    aqt = used["H"] + used["M"]
    f["mix_aqt"] = aqt
    mixv = {k: (used[k] / float(aqt) - mix_b[k]) * aqt * spx[k] for k in spx}
    yldv = {k: (aqt - mx["budget_qty"]) * mix_b[k] * spx[k] for k in spx}
    f["my_mix"] = mixv["H"] + mixv["M"]
    f["my_yield"] = yldv["H"] + yldv["M"]
    f["my_eff"] = f["my_mix"] + f["my_yield"]
    f["my_mix_h"], f["my_mix_m"] = mixv["H"], mixv["M"]
    _hold(abs(f["my_mix"] + f["my_yield"] - f["my_eff"]) < 1e-6, "mix plus yield no longer equals the efficiency variance")

    bn = p["bundle"]
    f["rv_hw"] = bn["price"] * bn["ssp_hw"] / float(bn["ssp_hw"] + bn["ssp_sup"])
    f["rv_sup"] = bn["price"] - f["rv_hw"]
    f["rv_sup_yr"] = f["rv_sup"] / 3.0
    f["rv_sup_mo"] = f["rv_sup"] / float(bn["months"])
    f["rv_y1"] = f["rv_hw"] + f["rv_sup_yr"]
    _hold(f["rv_hw"] == 400000, "the bundle no longer allocates on relative stand-alone prices")

    on = p["onerous"]
    f["on_fulfil"] = on["commit"] - on["value"]
    f["on_penalty"] = on["penalty"]
    f["on_prov"] = min(f["on_fulfil"], f["on_penalty"])
    _hold(f["on_prov"] == on["penalty"] - 1, "the onerous provision is no longer the cheaper exit")

    nr = p["nrv"]
    f["inv_wd"] = nr["cost"] - nr["nrv"]
    f["inv_rev"] = min(nr["nrv2"], nr["cost"]) - nr["nrv"]
    _hold(f["inv_rev"] == 8, "the IFRS reversal is no longer capped at the recovered NRV")

    eq = p["equity"]
    f["eq_gain"] = eq["shares"] * (eq["fv_px"] - eq["cost_px"])
    f["eq_fvpl"] = f["eq_gain"] - eq["comm"]
    f["eq_fvoci_cost"] = eq["shares"] * eq["cost_px"] + eq["comm"]
    f["eq_fvoci"] = eq["shares"] * eq["fv_px"] - f["eq_fvoci_cost"]
    _hold(f["eq_fvoci"] == 29980000, "the FVOCI election no longer adds the commission to cost")

    im = p["impair"]
    f["im_rec"] = max(im["fvlcd"], im["viu"])
    f["im_loss"] = im["ca"] - f["im_rec"]
    f["im_trap"] = im["ca"] - min(im["fvlcd"], im["viu"])
    _hold(f["im_loss"] == 120, "impairment no longer uses the higher recoverable amount")
    return f


def _claims(f):
    """What the chatbot said, how it holds, and why."""
    d, q, e = f["d"], f["q"], f["ends"]
    g1 = f["gains"][0]
    al = d["alphabet"]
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
         f"Alphabet moved its servers from {d['lives'][0]} to {d['lives'][1]} years. That change cut 2023 depreciation by ${fixed(al['dep_cut'], 1)}bn and raised net income by ${fixed(al['ni_up'], 1)}bn. One buyer is not all of them, and this page holds no source for the rest.", ("goog",)),
        ("no", f"High-bandwidth memory earns a margin of {num(d['micron']['claimed'][0], 1)} to {num(d['micron']['claimed'][1], 1)}% at the memory makers.",
         f"The label is wrong. Micron&#8217;s {fixed(d['micron']['company'], 1)}% is the whole company, and its {d['micron']['cloud']}% is a cloud unit that sells more than this memory. Neither is a margin on high-bandwidth memory alone.", ("mu",)),
        ("no", f"The parts in a B200 cost {usd(d['bom']['claimed'])}.",
         f"No source for that number was found. Epoch AI estimates about {usd(d['bom']['estimate'])}, of which memory is {usd(d['bom']['memory'])}. NVIDIA publishes neither.", ("epoch",)),
        ("no", f"NVIDIA&#8217;s gross margin will never fall below {d['floor']}%.",
         f"This one was Alex&#8217;s own forecast, and it had already failed. The margin was {fixed(f['broke'][1], 1)}% in {f['broke'][0]}, a quarter with about {busd(d['charge']['billion'])} of charges, mostly for inventory.", ("r23", "p23")),
    ]


def _hundred(f):
    pc = f["pc"]
    rows = [("Cost of revenue", pc["cost"], 0), ("Research and development", pc["rd"], 0),
            ("Selling, general and administration", pc["sga"], 0), ("Income tax", pc["tax"], 0),
            ("Net income", pc["net"], 1)]
    top = max(r[1] for r in rows)
    out = []
    for i, (n, v, hot) in enumerate(rows):
        y, w = i * 48, 340 * v / top
        out.append('<text class="l" x="0" y="%d">%s</text><rect class="%s" x="0" y="%d" width="%.1f" height="16"/>'
                   '<text class="t" x="%.1f" y="%d">$%s</text>' % (y + 13, esc(n), "hot" if hot else "bar", y + 20, w, w + 8, y + 33, fixed(v, 2)))
    says = ", ".join("%s $%s" % (n, fixed(v, 2)) for n, v, _h in rows)
    return ('<figure class="cp-fig"><svg viewBox="0 0 420 %d" role="img" aria-label="Where each $100 of sales went: %s">%s</svg>'
            '<figcaption>Where each $100 of NVIDIA&#8217;s sales went in %s. Research is $%s and selling, general and administration is $%s. The five bars pass $100 by the $%s of other income that came in beside sales.</figcaption></figure>'
            % (len(rows) * 48 - 8, esc(says), "".join(out), f["q"]["label"], fixed(pc["rd"], 2), fixed(pc["sga"], 2), fixed(pc["other"], 2)))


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


def _css():
    return """<style id="cl-extra">
.cl-lbl{display:inline-block;font-size:.78rem;letter-spacing:.04em;text-transform:uppercase;border:1px solid var(--rule-strong);padding:1px 7px;color:var(--ink-2);margin-left:6px}
.cl-wafer{margin:18px 0 8px;max-width:560px}
.cl-wafer svg{display:block;width:100%;height:auto}
.cl-wafer text{fill:var(--ink);font-size:11px;font-family:inherit}
.cl-diebtn{cursor:pointer}
.cl-diebtn.on rect{fill:var(--accent)}
.cl-diebtn.on text{fill:var(--paper)}
.cl-diebtn:focus-visible rect{stroke:var(--accent);stroke-width:3}
.cl-prog{font-variant-numeric:tabular-nums;color:var(--ink-2);margin:8px 0 0}
.cl-legend{display:flex;flex-wrap:wrap;gap:8px 18px;font-size:.88rem;color:var(--ink-2);margin:8px 0 0}
.cl-sw{display:inline-block;width:12px;height:12px;margin-right:6px;vertical-align:-1px;border:1px solid var(--rule-strong)}
.cl-sw.a{background:var(--accent)}
.cl-sw.b{background:var(--tool)}
.cl-dies{display:grid;grid-template-columns:minmax(0,1fr);gap:22px;margin-top:18px}
.cl-die{border:1px solid var(--rule);background:var(--panel);padding:18px 20px}
.cl-die h3{margin:0 0 10px}
.cl-kicker{font-size:.82rem;letter-spacing:.08em;text-transform:uppercase;color:var(--ink-3);margin:0 0 8px}
.cl-chat,.cl-rule,.cl-real,.cl-case,.cl-exam{margin:0 0 12px;font-size:.97rem;line-height:1.55}
.cl-chat{border-left:3px solid var(--rule-strong);padding-left:12px;color:var(--ink-2)}
.cl-case{background:var(--paper);border:1px solid var(--rule);padding:12px 14px}
.cl-q{display:grid;gap:8px;padding:10px 0;border-top:1px dashed var(--rule-strong)}
.cl-q label,.cl-q p{margin:0;font-size:.95rem}
.cl-in{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.cl-in input[type=text]{font:inherit;flex:1 1 8em;min-width:0;max-width:12em;padding:8px 10px;border:1px solid var(--edge);background:var(--paper);color:var(--ink);text-align:right}
.cl-in select,.cl-in button,.cl-pick{font:inherit;min-height:44px;padding:8px 12px;border:1px solid var(--edge);background:var(--paper);color:var(--ink);cursor:pointer;white-space:nowrap}
.cm-sec:last-of-type{padding-bottom:5.5rem}
.cl-pick[aria-pressed="true"]{background:var(--ink);color:var(--paper);border-color:var(--ink)}
.cl-res{min-height:1.2em;font-size:.9rem;margin:0}
.cl-res.ok{color:var(--tool)}
.cl-res.bad{color:var(--accent)}
.cl-trap{color:var(--accent);font-weight:640}
.cl-sheet{display:grid;gap:10px;grid-template-columns:minmax(0,1fr);margin-top:14px}
@media (min-width:800px){.cl-sheet{grid-template-columns:repeat(2,minmax(0,1fr))}}
.cl-side{border:1px solid var(--rule);background:var(--panel);padding:12px}
.cl-blk{display:grid;grid-template-columns:2.2em minmax(0,1fr) auto;gap:8px;align-items:center;padding:8px 10px;border:1px solid var(--rule);margin:0 0 6px;color:var(--ink-2);text-decoration:none}
.cl-blk.on{background:var(--ink);color:var(--paper);border-color:var(--ink)}
.cl-jobs{display:grid;gap:14px;grid-template-columns:minmax(0,1fr);margin-top:14px}
@media (min-width:800px){.cl-jobs{grid-template-columns:repeat(2,minmax(0,1fr))}}
.cl-jobs article{border-top:3px solid var(--ink);padding-top:10px}
.cl-fig{margin:12px 0;max-width:520px}
.cl-fig svg{display:block;width:100%;height:auto;overflow:visible}
.cl-fig .t{fill:var(--ink);font-size:13px;font-family:inherit}
.cl-fig .l{fill:var(--ink-2);font-size:12px;font-family:inherit}
.cl-fig .bar{fill:var(--ink-3)}
.cl-fig .hot{fill:var(--accent)}
.cl-fig .ln{fill:none;stroke:var(--accent);stroke-width:2}
.cl-fig figcaption{font-size:.86rem;color:var(--ink-2);margin-top:6px}
@media print{.cl-in button,.cl-pick{display:none}}
</style>"""


def _fig(svg, cap, label, w=420, h=160):
    if h == 160 and "<rect" in svg:
        h = 16 + svg.count("<rect") * 34
    return ('<figure class="cl-fig"><svg viewBox="0 0 %d %d" role="img" aria-label="%s">%s</svg>'
            '<figcaption>%s</figcaption></figure>' % (w, h, esc(label), svg, cap))


def _bars(rows, w=420, h=150):
    top = max(abs(v) for _n, v in rows) or 1
    out = []
    for i, (n, v) in enumerate(rows):
        y = 8 + i * 34
        bw = 240 * abs(v) / top
        out.append('<text class="l" x="0" y="%d">%s</text><rect class="%s" x="150" y="%d" width="%.1f" height="14"/>'
                   '<text class="t" x="%.1f" y="%d">%s</text>'
                   % (y + 12, esc(n), "hot" if i == len(rows) - 1 else "bar", y, bw, 156 + bw, y + 12, num(v, 2) if abs(v) < 1000 else num(v)))
    return "".join(out)


def _q_num(i, prompt, ans, unit="", tol=0.02, trap=None, trapmsg="", fu=None, scale=1):
    attrs = ' data-kind="num" data-a="%s" data-tol="%s" data-scale="%s"' % (ans, tol, scale)
    if trap is not None:
        attrs += ' data-trap="%s" data-trapmsg="%s"' % (trap, esc(trapmsg))
    if fu:
        attrs += ' data-fu="%s"' % fu
    fu_html = ('<select aria-label="Favourable or unfavourable"><option value="">F/U</option><option>F</option><option>U</option></select>'
               if fu else "")
    return ('<div class="cl-q"%s><label>%s</label><div class="cl-in">'
            '<input type="text" inputmode="decimal" autocomplete="off" aria-label="%s">'
            '<span>%s</span>%s<button type="button" data-check="1">Check</button></div>'
            '<p class="cl-res" aria-live="polite"></p></div>'
            % (attrs, prompt, esc(prompt), esc(unit), fu_html))


def _q_pick(prompt, choices, ans, why):
    btns = "".join('<button type="button" class="cl-pick" data-j="%d" aria-pressed="false">%s</button>' % (j, esc(c))
                   for j, c in enumerate(choices))
    return ('<div class="cl-q" data-kind="pick" data-a="%d" data-why="%s"><p>%s</p><div class="cl-in">%s</div>'
            '<p class="cl-res" aria-live="polite"></p></div>' % (ans, esc(why), prompt, btns))


def _die(did, code, course, title, label, chat, rule, src, real, case, questions, work, exam, diagram):
    return ('<article class="cl-die" id="d-%s"><p class="cl-kicker">%s · %s <span class="cl-lbl">%s</span></p>'
            '<h3>%s</h3><p class="cl-chat"><b>In the conversation.</b> %s</p>'
            '<p class="cl-rule"><b>Course rule.</b> %s <span>%s</span></p>%s'
            '%s<p class="cl-case"><b>Practice case.</b> These numbers are made up. %s</p>'
            '<div class="cl-qs">%s</div>'
            '<details class="cp-try"><summary>Show the working and the trap</summary>%s</details>'
            '<p class="cl-exam"><b>On the exam.</b> %s</p></article>\n'
            % (did, esc(code), esc(course), esc(label), title, chat, rule, src,
               ('<p class="cl-real">%s</p>' % real) if real else "",
               diagram, case, "".join(questions), work, exam))


def _dies(f, S):
    d, q, p = f["d"], f["q"], f["p"]
    x, m, s, w, v, g, h = (p[k] for k in ("fab", "make", "slots", "wafer", "memory", "cluster", "life"))
    A, B = s["A"], s["B"]
    top, mid, low = f["wafer"]
    L, sp, j, a, bgt, fx, mx = p["learn"], p["spoil"], p["job"], p["abc"], p["budget"], p["flex"], p["mix"]
    bn, on, nr, eq, im = p["bundle"], p["onerous"], p["nrv"], p["equity"], p["impair"]
    dies = []

    dies.append(_die(
        "s2", "S2", "AFM 382", "Every cost is someone else&#8217;s revenue", "Adapted",
        "The conversation peeled NVIDIA&#8217;s cost of revenue back through the suppliers&#8217; own margins.",
        "Product cost sits in inventory until the goods are sold. Period cost is expensed when incurred.",
        "Study Sheet v4, side 1, block A.",
        f"NVIDIA spent {musd(q['rd'])} on research last quarter. None of it is in cost of revenue. {S.cite('q3')}",
        "Sort each cost. Watch whose books it is on.",
        [_q_pick("TSMC: depreciation on its lithography machines", ["Product cost", "Period cost"], 0, "Factory overhead is inventoried."),
         _q_pick("TSMC: silicon wafers fed into the line", ["Product cost", "Period cost"], 0, "Direct materials."),
         _q_pick("NVIDIA: salaries of its GPU architects", ["Product cost", "Period cost"], 1, "Research is expensed when incurred."),
         _q_pick("TSMC: wages of the crew who maintain the fab", ["Product cost", "Period cost"], 0, "Indirect labour is still a product cost."),
         _q_pick("NVIDIA: launch advertising for a new GPU", ["Product cost", "Period cost"], 1, "Selling cost."),
         _q_pick("NVIDIA: price paid to buy finished chips", ["Product cost", "Period cost"], 0, "Inventory until sold, then cost of revenue.")],
        "<p>Product costs are materials, labour and overhead for a manufacturer, or the purchase cost for a company that buys finished goods.</p>"
        "<p>Period costs are expensed in the period. Direct or indirect is about tracing, not behaviour: the maintenance crew is indirect, but still a product cost.</p>"
        "<p><span class=\"cl-trap\">Trap:</span> treating factory depreciation as a period cost because it does not vary with volume.</p>",
        "Fall 2026 midterm Q1 rolled materials, cost of goods manufactured and finished goods forward. The trap is using purchases instead of materials used.",
        _fig('<text class="l" x="8" y="24">TSMC: materials, labour, overhead</text><rect class="bar" x="8" y="32" width="180" height="28"/>'
             '<text class="t" x="16" y="51">Inventory, then cost of revenue</text>'
             '<text class="l" x="220" y="24">NVIDIA: research, selling, admin</text><rect class="hot" x="220" y="32" width="180" height="28"/>'
             '<text class="t" x="228" y="51">Expense now</text>'
             '<text class="l" x="8" y="92">NVIDIA buys the finished chip: inventory until NVIDIA sells it.</text>',
             "Product cost waits in inventory. Period cost skips inventory.", "Product cost versus period cost", 420, 110)))

    dies.append(_die(
        "s4", "S4", "AFM 382", "Chips get cheaper as the line learns", "New",
        "The conversation said volume and learning would eventually make these chips much cheaper.",
        "Cumulative average-time is the default unless the question names incremental-unit time. b = ln L / ln 2.",
        "Study Sheet v4, side 1, block C.",
        "",
        f"A new packaging line takes {L['first']} labour-hours for its first batch. The learning rate is {L['rate']}%. The question names no model.",
        [_q_num(0, "b, to 4 decimals", round(f["lc_b"], 4), "", 0.00051),
         _q_num(1, "Cumulative average hours per batch after 8 batches", round(f["lc_avg8"], 2), "hours", 0.06),
         _q_num(2, "Total hours for all 8 batches", round(f["lc_tot8"], 1), "hours", 0.6),
         _q_num(3, "Hours for batches 5 to 8 only", round(f["lc_next4"], 1), "hours", 0.6, round(f["lc_trap"], 1),
                "4 times the average after 8 batches is not the last four batches. Take T(8) minus T(4).")],
        f"<p>No model named, so cumulative average-time. b = ln {fixed(L['rate'] / 100.0, 2)} / ln 2 = {fixed(f['lc_b'], 4)}.</p>"
        f"<p>Eight batches is three doublings: average = {L['first']} times {fixed(L['rate'] / 100.0, 2)} cubed = {fixed(f['lc_avg8'], 2)} hours.</p>"
        f"<p>Total for 8 = {fixed(f['lc_tot8'], 1)}. Total for 4 = {fixed(f['lc_tot4'], 1)}. Batches 5 to 8 = {fixed(f['lc_next4'], 1)} hours.</p>"
        f"<p><span class=\"cl-trap\">Trap:</span> 4 times the 8-batch average = {fixed(f['lc_trap'], 1)}.</p>",
        "Fall 2026 midterm Q3 asked for the learning rate, b, and hours after a test unit. The test unit counts in cumulative quantity.",
        _fig('<polyline class="ln" points="40,36 120,58 200,82 280,102 360,118"/>'
             '<text class="l" x="40" y="148">1</text><text class="l" x="200" y="148">4</text><text class="l" x="400" y="148" text-anchor="end">8 batches</text>'
             f'<text class="t" x="48" y="28">{L["first"]} h</text><text class="t" x="400" y="108" text-anchor="end">{fixed(f["lc_avg8"], 1)} h</text>',
             "Each doubling multiplies the cumulative average by the learning rate.", "Learning curve", 420, 160)))

    dies.append(_die(
        "s5", "S5", "AFM 382", "Why memory margins swing so far", "New",
        "The conversation argued that memory makers cannot keep very high margins, and that they lost money in 2023.",
        "Degree of operating leverage = contribution margin / operating income. After tax: operating income = net income / (1 - tax rate).",
        "Study Sheet v4, side 1, block D.",
        f"Micron&#8217;s quarterly gross margin swung between {fixed(f['ends']['micron']['lo'][1], 1)}% and {fixed(f['ends']['micron']['hi'][1], 1)}%. {S.cite('mu', 'mu23')}",
        f"A memory maker&#8217;s quarter: sales {busd(x['sales'])}, variable costs {busd(x['variable'])}, fixed costs {busd(x['fixed'])}. Tax rate {x['tax']}%.",
        [_q_num(0, "Degree of operating leverage", f["dol"], "times", 0.01),
         _q_num(1, "Volume falls %d%%. Percent change in operating income" % x["volume_fall"], f["fab_vol_pc"], "%", 0.5, 50, "Right size, wrong sign: income falls."),
         _q_num(2, "Instead, price falls %d%% at the same volume. New operating income" % x["price_fall"], f["fab_px"], "$ billions", 0.01, 3.2, "Operating leverage times the volume change works for volume only. A price cut does not lower variable cost."),
         _q_num(3, "Breakeven sales", f["cvp_be"], "$ billions", 0.01),
         _q_num(4, "Sales needed for after-tax net income of %s" % busd(x["ni_target"]), f["cvp_sales_target"], "$ billions", 0.01, f["cvp_trap"], "Gross up first: operating income = net income / (1 - tax rate).")],
        f"<p>Contribution margin = {busd(f['cvp_cm'])}. Operating income = {busd(f['fab_oi'])}. Leverage = {num(f['dol'], 1)}.</p>"
        f"<p>Volume down {x['volume_fall']}%: income falls to {busd(f['fab_vol'])}, down {num(abs(f['fab_vol_pc']))}%.</p>"
        f"<p>Price down {x['price_fall']}%: variable cost stays, income falls to {busd(f['fab_px'])}.</p>"
        f"<p>Breakeven sales = {busd(f['cvp_be'])}. Target: operating income = {busd(x['ni_target'])} / {fixed(1 - x['tax'] / 100.0, 2)} = {busd(f['cvp_oi_target'])}; sales = {busd(f['cvp_sales_target'])}.</p>"
        f"<p><span class=\"cl-trap\">Trap:</span> skipping the gross-up gives {busd(f['cvp_trap'])}.</p>",
        "Fall 2026 midterm Q4, the largest question, put a sales mix and an after-tax target together.",
        _fig(_bars([("Start", f["fab_oi"]), ("Volume cut", f["fab_vol"]), ("Price cut", f["fab_px"])]),
             "A price cut saves no variable cost, so income falls further.", "Operating income under two shocks")))

    dies.append(_die(
        "s6", "S6", "AFM 382", "Buy the chip, or design one", "New",
        "The conversation said the biggest buyers fund custom chips to escape NVIDIA&#8217;s margin.",
        "Relevant cost is future and differs between options. Sunk costs stay out.",
        "Study Sheet v4, side 1, block E.",
        "",
        f"A data centre needs {num(m['units'])} chips. Buy at {usd(m['buy'])} each, or finish its own design for {musd(m['design'])} more and make them at {usd(m['unit'])} each. It has already spent {musd(m['spent'])} on the design.",
        [_q_num(0, "Relevant cost to buy", f["buy"], "$ millions", 0.5),
         _q_num(1, "Relevant cost to make", f["make"], "$ millions", 0.5, f["make"] + m["spent"], "The study is sunk: it is spent whichever way you choose."),
         _q_num(2, "Volume at which make and buy cost the same", f["even"], "chips", 1)],
        f"<p>Buy: {musd(f['buy'])}. Make: {musd(f['make'])}. Make saves {musd(f['buy'] - f['make'])}.</p>"
        f"<p>The two are equal at about {num(f['even'])} chips. Below that, buy.</p>"
        f"<p><span class=\"cl-trap\">Trap:</span> adding the {musd(m['spent'])} study to make.</p>",
        "The practice midterm make-or-buy question left only part of fixed overhead avoidable. Allocated overhead never goes away.",
        _fig(_bars([("Buy", f["buy"]), ("Make", f["make"]), ("Sunk study", m["spent"])]),
             "The sunk study is the same under both options.", "Relevant cost to buy or make")))

    dies.append(_die(
        "s7", "S7", "AFM 382", "Rank by the thing you are short of", "New",
        "The conversation said packaging supply is locked up years ahead.",
        "One limit: rank by contribution margin per unit of the limited resource.",
        "Study Sheet v4, side 1, block E.",
        "",
        f"Packaging slots are the limit: {num(s['total'])} a month. Chip A earns {usd(f['cmA'])} after variable cost and takes {A['slots']} slots. Chip B earns {usd(f['cmB'])} and takes {B['slots']}.",
        [_q_num(0, "Contribution margin per slot, chip A", f["slotA"], "$", 1),
         _q_num(1, "Contribution margin per slot, chip B", f["slotB"], "$", 1),
         _q_num(2, "Total contribution from the best plan", f["allB"], "$ millions", 0.5, f["allA"], "Chip A has the bigger margin per chip, but B earns more per slot.")],
        f"<p>A: {usd(f['cmA'])} / {A['slots']} = {usd(f['slotA'])} a slot. B: {usd(f['slotB'])} a slot.</p>"
        f"<p>Fill B first: {musd(f['allB'])} a month, against {musd(f['allA'])} for all A.</p>"
        "<p><span class=\"cl-trap\">Trap:</span> ranking by margin per chip.</p>",
        "The textbook scarce-resource pattern: satisfy any minimums first, then rank by contribution per constrained unit.",
        _fig(_bars([("A per chip", f["cmA"]), ("B per chip", f["cmB"]), ("A per slot", f["slotA"]), ("B per slot", f["slotB"])]),
             "The ranking flips once the scarce slots are counted.", "Margin per chip and per slot", 420, 170)))

    dies.append(_die(
        "s8", "S8", "AFM 382", "A packaging job shop, costed job by job", "New",
        "The conversation listed packaging and assembly among the costs inside a GPU.",
        "The rate uses budget numbers only. Job cost = materials + labour + rate times the job&#8217;s actual base. Actual above applied is under-applied.",
        "Study Sheet v4, side 1, block F.",
        "",
        f"A packaging plant budgets {usd(j['budget_oh'])} of overhead and {num(j['budget_mh'])} machine-hours. Job 77 uses {usd(j['dm'])} of materials, {usd(j['dl'])} of labour and {num(j['job_mh'])} machine-hours. Actual overhead is {usd(j['actual_oh'])} over {num(j['actual_mh'])} machine-hours. Applied overhead sitting in ending work in process, finished goods and cost of goods sold: {usd(j['wip'])}, {usd(j['fg'])} and {usd(j['cogs'])}.",
        [_q_num(0, "Predetermined overhead rate per machine-hour", f["jc_pohr"], "$", 0.005, round(f["jc_trap_rate"], 2), "The rate uses budget numbers only."),
         _q_num(1, "Cost of Job 77", f["jc_job"], "$", 1),
         _q_num(2, "Under- or over-applied overhead for the year", f["jc_diff"], "$", 1),
         _q_pick("Is that under-applied or over-applied?", ["Under-applied", "Over-applied"], 0, "Actual above applied is under-applied: add to the accounts."),
         _q_num(3, "Amount added to cost of goods sold, prorating on overhead applied", f["jc_pr_cogs"], "$", 1, f["jc_diff"], "That is a write-off to cost of goods sold. The question names proration.")],
        f"<p>Rate = {usd(j['budget_oh'])} / {num(j['budget_mh'])} = {usd(f['jc_pohr'])} per machine-hour.</p>"
        f"<p>Job 77 = {usd(j['dm'])} + {usd(j['dl'])} + {usd(f['jc_pohr'])} times {num(j['job_mh'])} = {usd(f['jc_job'])}.</p>"
        f"<p>Applied = {usd(f['jc_applied'])}. Actual minus applied = {usd(f['jc_diff'])} under-applied.</p>"
        f"<p>Prorate: work in process {usd(f['jc_pr_wip'])}, finished goods {usd(f['jc_pr_fg'])}, cost of goods sold {usd(f['jc_pr_cogs'])}.</p>"
        "<p><span class=\"cl-trap\">Trap:</span> using actual overhead and actual hours in the rate.</p>",
        "Study Sheet block F shows that the disposal method changes who carries the variance.",
        _fig(_bars([("Applied overhead", f["jc_applied"]), ("Actual overhead", j["actual_oh"]), ("Under-applied", f["jc_diff"])]),
             "Applied overhead uses the budget rate and actual hours. Actual above applied is under-applied.", "Applied and actual overhead")))

    dies.append(_die(
        "s9", "S9", "AFM 382", "Yield loss is spoilage", "New",
        "The conversation put yield loss inside the chip&#8217;s cost.",
        "Normal spoilage is the allowed percent of the base the question states. Abnormal spoilage is total spoiled minus normal, and is a loss of the period.",
        "Study Sheet v4, side 1, block G.",
        "",
        f"{num(sp['inspected'])} dies reach final test. {num(sp['good'])} pass and {num(f['sp_spoiled'])} fail. Normal spoilage is {sp['normal_pc']}% of good units passing inspection.",
        [_q_num(0, "Normal spoilage", f["sp_normal"], "dies", 0.01, 100, "The base is good units passing inspection, not all dies at the test."),
         _q_num(1, "Abnormal spoilage", f["sp_abn"], "dies", 0.01, 20, "That used the percent of all dies as normal."),
         _q_pick("Where does abnormal spoilage cost go?", ["Into the good dies&#8217; cost", "Loss of the period"], 1, "Debit Loss from abnormal spoilage, credit Work in process."),
         _q_pick("Partial dies at the wafer edge, cut every time", ["Normal", "Abnormal"], 0, "Inherent in an efficient process.")],
        f"<p>Normal = {sp['normal_pc']}% of {num(sp['good'])} good dies = {num(f['sp_normal'])}. Abnormal = {num(f['sp_spoiled'])} - {num(f['sp_normal'])} = {num(f['sp_abn'])}.</p>"
        "<p>Normal spoilage cost stays in the good units. Abnormal goes to a loss account.</p>"
        "<p><span class=\"cl-trap\">Trap:</span> taking the percent of all dies at inspection.</p>",
        "Fall 2026 midterm Q6 put most of its marks on equivalent units and cost per equivalent unit. Spoilage found at inspection is complete.",
        _fig(_bars([("Good dies", sp["good"]), ("Spoiled", f["sp_spoiled"]), ("Normal", f["sp_normal"]), ("Abnormal", f["sp_abn"])]),
             "Only the excess over the stated base is abnormal.", "Normal and abnormal spoilage", 420, 170)))

    dies.append(_die(
        "s14", "S14", "AFM 382", "Why a custom chip costs more to make than it looks", "New",
        "The conversation said a flagship GPU earns a wider margin than the company average.",
        "The rate is the pool divided by the total driver quantity of all products. One volume rate overcosts simple high-volume products.",
        "Study Sheet v4, side 1, block H.",
        "",
        f"A test plant has two pools: setups {usd(a['setup'])} ({num(a['setups_cons'] + a['setups_cust'])} setups: consumer {a['setups_cons']}, custom {a['setups_cust']}) and engineering {usd(a['eng'])} ({num(a['hrs_cons'] + a['hrs_cust'])} hours: consumer {num(a['hrs_cons'])}, custom {num(a['hrs_cust'])}). Output: {num(a['units_cons'])} consumer GPUs and {num(a['units_cust'])} custom accelerators.",
        [_q_num(0, "Setup rate", f["abc_rate_setup"], "$ per setup", 0.5, f["abc_trap"], "Divide by total setups, not one product&#8217;s."),
         _q_num(1, "Activity-based overhead per custom accelerator", f["abc_pu_cust"], "$", 0.01),
         _q_num(2, "Activity-based overhead per consumer GPU", f["abc_pu_cons"], "$", 0.01),
         _q_num(3, "Plant-wide rate per unit, 2 decimals", round(f["abc_plant"], 2), "$", 0.025),
         _q_pick("Which product does the plant-wide rate overcost?", ["Consumer GPU", "Custom accelerator"], 0, "Simple, high-volume products carry the complex ones.")],
        f"<p>Setup rate {usd(f['abc_rate_setup'])}. Engineering {usd(f['abc_rate_eng'])} an hour.</p>"
        f"<p>Custom: {usd(f['abc_oh_cust'])} / {num(a['units_cust'])} = {usd(f['abc_pu_cust'])} each. Consumer: {usd(f['abc_pu_cons'])} each.</p>"
        f"<p>Plant-wide: {fixed(f['abc_plant'], 2)} each, for both. Total overhead is unchanged; only the split moves.</p>"
        "<p><span class=\"cl-trap\">Trap:</span> dividing a pool by one product&#8217;s driver use.</p>",
        "The same rate-per-total-driver pattern is the one the course drills on activity-based costing.",
        _fig(_bars([("ABC consumer", f["abc_pu_cons"]), ("ABC custom", f["abc_pu_cust"]), ("Plant-wide", f["abc_plant"])]),
             "The plant-wide rate hides the custom chip&#8217;s extra setups and hours.", "Activity-based cost against one plant-wide rate")))

    dies.append(_die(
        "s17", "S17", "AFM 382", "The low grade that only looks unprofitable", "New",
        "The conversation treated binning as if a cheap die could be dropped on an allocated loss.",
        "Allocate joint cost for inventory. Ignore joint cost for sell-or-process-further.",
        "Study Sheet v4, side 2, block K.",
        "",
        f"One lot costs {usd(w['cost'])} and yields {top[1]} top-grade chips worth {usd(top[2])}, {mid[1]} middle-grade worth {usd(mid[2])} and {low[1]} low-grade worth {usd(low[2])}.",
        [_q_num(0, "Joint cost to the top grade, sales value at split-off", top[4], "$", 1),
         _q_num(1, "Joint cost to the low grade, physical units", low[3], "$", 1),
         _q_num(2, "Low grade gross margin under physical units (a loss is negative)", low[2] - low[3], "$", 1),
         _q_pick("Stop selling the low grade?", ["Yes, they lose money", "No, keep selling"], 1, "Dropping them saves no joint cost and loses the low grade&#8217;s sales.")],
        f"<p>Sales values add to {usd(f['wafer_value'])}. By sales value the low grade carries {usd(low[4])}, a profit of {usd(low[2] - low[4])}.</p>"
        f"<p>By chip count it carries {usd(low[3])}, a loss of {usd(low[3] - low[2])}.</p>"
        f"<p>The lot costs the same either way, so dropping the low grade only loses {usd(low[2])} of sales.</p>"
        "<p><span class=\"cl-trap\">Trap:</span> dropping a product on an allocated loss.</p>",
        "The textbook joint-cost case with chicken parts is this exact pattern: weight shows fake losses.",
        _fig(_bars([("Low sales", low[2]), ("Low, by units", low[3]), ("Low, by value", low[4])]),
             "Physical units charge the low grade more than it sells for. Sales value does not.", "Two ways to split one wafer lot")))

    dies.append(_die(
        "s18", "S18", "AFM 382", "How many memory stacks to buy, and how much to borrow", "New",
        "The conversation said memory supply is locked up years ahead.",
        "Production = sales + target ending finished goods - beginning finished goods. Purchases follow the same roll-forward. Borrow the deficit rounded up to the multiple.",
        "Study Sheet v4, side 2, block L.",
        "",
        f"A module maker expects to sell {num(bgt['sales_q1'])} modules in quarter 1 and {num(bgt['sales_q2'])} in quarter 2. Target ending finished goods = {bgt['end_fg_pc']}% of next quarter&#8217;s sales; {num(bgt['beg_fg'])} on hand now. Each module needs {bgt['stacks']} stacks at {usd(bgt['px'])}. Target ending stacks = {bgt['end_dm_pc']}% of next quarter&#8217;s production needs ({num(bgt['next_prod'])} modules). {num(bgt['beg_dm'])} stacks on hand now. Cash: beginning {usd(bgt['cash_beg'])}, receipts {usd(bgt['receipts'])}, payments {usd(bgt['payments'])}, minimum {usd(bgt['min_cash'])}, borrowing in multiples of {usd(bgt['borrow_mult'])}.",
        [_q_num(0, "Quarter 1 production", f["mb_prod"], "modules", 0.5),
         _q_num(1, "Stacks to buy in quarter 1", f["mb_purch"], "stacks", 0.5),
         _q_num(2, "Cost of those stacks", f["mb_purch_usd"] / 1e6, "$ millions", 0.01),
         _q_num(3, "Amount to borrow", f["mb_borrow"], "$", 1, f["mb_deficit"], "Round the deficit up to the borrowing multiple.")],
        f"<p>Production = {num(bgt['sales_q1'])} + {bgt['end_fg_pc']}% of {num(bgt['sales_q2'])} - {num(bgt['beg_fg'])} = {num(f['mb_prod'])}.</p>"
        f"<p>Stacks = {num(f['mb_purch'])}; times {usd(bgt['px'])} = {musd(f['mb_purch_usd'] / 1e6)}.</p>"
        f"<p>Cash deficit {usd(f['mb_deficit'])}. Borrow {usd(f['mb_borrow'])}.</p>"
        "<p><span class=\"cl-trap\">Trap:</span> mixing units and dollars, or forgetting that ending inventory is next period&#8217;s beginning.</p>",
        "The cash-budget drill on the study sheet covers the same roll-forward, including repayment with interest.",
        _fig(_bars([("Quarter 1 sales", bgt["sales_q1"]), ("Quarter 1 production", f["mb_prod"])]),
             "Production is sales plus the finished-goods target, less what is already on hand. Stacks and borrowing follow in the working.", "Quarter 1 modules")))

    dies.append(_die(
        "s19", "S19", "AFM 382", "Two memory suppliers, one blend: mix and yield", "New",
        "The conversation said memory prices will fall once supply catches up.",
        "Flexible-budget variance = actual - flexible budget. Sales-volume variance = flexible budget - static. Mix plus yield equals efficiency.",
        "Study Sheet v4, side 2, blocks M and N.",
        "",
        f"Budget {num(fx['qs'])} GPUs at price {usd(fx['price'])}, variable cost {usd(fx['var'])}, fixed {busd(fx['fixed'] / 1e9)}. Actual: {num(fx['qa'])} GPUs, operating income {musd(fx['actual_oi'] / 1e6)}. Standard blend: {mx['mix_h']}% supplier H at ${mx['sp_h']} a GB and {mx['mix_m']}% supplier M at ${mx['sp_m']}. Actual output allows {num(mx['budget_qty'])} GB. Used: {num(mx['used_h'])} GB from H and {num(mx['used_m'])} GB from M.",
        [_q_num(0, "Sales-volume variance, size", abs(f["fb_svv"]) / 1e6, "$ millions", 0.01, fu="U"),
         _q_num(1, "Flexible-budget variance, size", abs(f["fb_fbv"]) / 1e6, "$ millions", 0.01, fu="U"),
         _q_num(2, "Total materials mix variance, size", f["my_mix"], "$", 1, fu="U"),
         _q_num(3, "Total materials yield variance, size", f["my_yield"], "$", 1, fu="U")],
        f"<p>Static operating income {musd(f['fb_static'] / 1e6)}. Flexible budget at actual volume {musd(f['fb_fb'] / 1e6)}. Actual {musd(f['fb_actual'] / 1e6)}.</p>"
        f"<p>Sales-volume variance {musd(abs(f['fb_svv']) / 1e6)} unfavourable. Flexible-budget variance {musd(abs(f['fb_fbv']) / 1e6)} unfavourable.</p>"
        f"<p>Mix {usd(f['my_mix'])} unfavourable. Yield {usd(f['my_yield'])} unfavourable. Check: mix + yield = efficiency {usd(f['my_eff'])}.</p>"
        "<p><span class=\"cl-trap\">Trap:</span> using the actual mix in the yield variance. Yield uses the budgeted mix.</p>",
        "The flexible-budget worked example on the study sheet is the pattern: rebuild the budget for actual volume first.",
        _fig(_bars([("Static, $m", f["fb_static"] / 1e6), ("Flexible, $m", f["fb_fb"] / 1e6), ("Actual, $m", f["fb_actual"] / 1e6)]),
             "Volume explains most of the gap. The rest is the flexible-budget variance.", "Static, flexible and actual operating income")))

    dies.append(_die(
        "s20", "S20", "AFM 382", "Paid more, or used more?", "New",
        "The conversation tied a guided margin decline to memory prices. The release itself never mentions memory.",
        "Price variance uses quantity purchased. Quantity variance uses quantity used against the standard for actual output.",
        "Study Sheet v4, side 2, block N.",
        f"The quarter&#8217;s release guides gross margin to {q['guide'][0]} to {q['guide'][1]}% and does not name memory. {S.cite('q3')}",
        f"The plan was {num(v['planned'])} chips with {v['std_gb']} GB of memory each at ${v['std_price']} a GB. The plant made {num(v['made'])}, bought {num(v['bought'] / 1e6, 1)}m GB at ${v['paid']} and used {num(v['used'] / 1e6, 1)}m GB.",
        [_q_num(0, "Standard quantity allowed for actual output", f["std_qty"], "GB", 1),
         _q_num(1, "Materials price variance, size", f["price_var"], "$ millions", 0.01, 35, "Price variance uses quantity purchased.", fu="U"),
         _q_num(2, "Materials quantity variance, size", f["qty_var"], "$ millions", 0.01, abs(f["static_var"]), "That flexed nothing: it used the static budget. Standard quantity is for actual output.", fu="U")],
        f"<p>Standard quantity = {num(v['made'])} times {v['std_gb']} = {num(f['std_qty'])} GB.</p>"
        f"<p>Price: (${v['paid']} - ${v['std_price']}) times quantity bought = {musd(f['price_var'])} unfavourable.</p>"
        f"<p>Quantity: ({num(v['used'])} - {num(f['std_qty'])}) times ${v['std_price']} = {musd(f['qty_var'])} unfavourable.</p>"
        f"<p><span class=\"cl-trap\">Trap:</span> using the static plan gives a false {musd(abs(f['static_var']))} favourable.</p>",
        "The marks sit in picking the right quantity: purchased for price, used against flexed output for quantity.",
        _fig(_bars([("Price variance", f["price_var"]), ("Quantity variance", f["qty_var"]), ("Static trap", abs(f["static_var"]))]),
             "Price is taken on what was bought. Quantity is taken on what actual output should have used.", "Price and quantity variances")))

    dies.append(_die(
        "s21", "S21", "AFM 382", "How long does a chip last? Ask net present value", "New",
        "The conversation said chips last longer than the lives buyers assume.",
        "Investment at time zero. Accept if net present value is at least zero. Limited funds: rank by profitability index = net present value / investment.",
        "Study Sheet v4, side 2, block P.",
        f"Alphabet moved servers from {d['lives'][0]} to {d['lives'][1]} years. {S.cite('goog')}",
        f"A cluster costs {musd(g['cost'])} and earns {musd(g['yearly'])} a year, at {g['rate']}%. Ignore tax.",
        [_q_num(0, "Net present value if it earns for %d years" % g["lives"][0], round(f["npv"][0], 2), "$ millions", 0.02),
         _q_num(1, "Net present value if it earns for %d years" % g["lives"][1], round(f["npv"][1], 2), "$ millions", 0.02),
         _q_num(2, "Payback", round(f["payback"], 2), "years", 0.035),
         _q_num(3, "Profitability index, %d years" % g["lives"][1], round(f["pi6"], 3), "", 0.006, 1.307, "The course index is net present value divided by investment, not present value divided by investment.")],
        f"<p>Annuity factor for {g['lives'][0]} years = {fixed(f['af'][0], 5)}. For {g['lives'][1]} years = {fixed(f['af'][1], 5)}.</p>"
        f"<p>Net present value over {g['lives'][0]} years = {musd(f['npv'][0])}. Over {g['lives'][1]} years = {musd(f['npv'][1])}.</p>"
        f"<p>Payback = {fixed(f['payback'], 2)} years. Index = {fixed(f['pi6'], 3)}.</p>"
        "<p>The useful-life assumption flips the decision. Depreciation is not a cash flow here.</p>",
        "Payback and net present value can rank projects differently. Say why: payback ignores later years and the time value of money.",
        _fig(_bars([("%d-year NPV" % g["lives"][0], f["npv"][0]), ("%d-year NPV" % g["lives"][1], f["npv"][1])]),
             "The same cash flow fails at the shorter life and clears at the longer one.", "Net present value at two lives")))

    dies.append(_die(
        "w3", "W3", "AFM 291", "A system with three years of support", "New",
        "The conversation noted that software and networking are sold alongside GPUs.",
        "Split on relative stand-alone selling prices. Recognise over time if any one of the three criteria holds; otherwise when control passes.",
        "IFRS 15.76 and IFRS 15.35.",
        "NVIDIA reports under US GAAP. ASC 606 matches IFRS 15 on these steps.",
        f"A data-centre system is sold for {usd(bn['price'])}: hardware (stand-alone {usd(bn['ssp_hw'])}) and three years of support (stand-alone {usd(bn['ssp_sup'])}). The hardware is delivered that day.",
        [_q_num(0, "Revenue allocated to the hardware", f["rv_hw"], "$", 1, 380000, "Both stand-alone prices are known, so use relative stand-alone prices, not a residual."),
         _q_num(1, "Revenue allocated to the support", f["rv_sup"], "$", 1),
         _q_num(2, "Total revenue in year 1", f["rv_y1"], "$", 1)],
        f"<p>Hardware = {usd(bn['ssp_hw'])} / {usd(bn['ssp_hw'] + bn['ssp_sup'])} times {usd(bn['price'])} = {usd(f['rv_hw'])}. Support = {usd(f['rv_sup'])}.</p>"
        f"<p>Hardware is a point in time. Support is over time, {cad(f['rv_sup_mo'], 2)} a month. Year 1 = {cad(f['rv_y1'], 2)}.</p>"
        "<p>On day 1: debit Cash, credit Revenue for the hardware, credit Contract liability for the support.</p>",
        "The Fall 2026 midterm bundle case split a discount by stand-alone prices. Listing calculations as issues earns nothing.",
        _fig('<polyline class="ln" points="40,120 40,50 360,20"/>'
             f'<text class="t" x="48" y="46">{usd(f["rv_hw"])}</text><text class="l" x="300" y="18">{usd(bn["price"])}</text>'
             '<text class="l" x="40" y="150">day 1</text><text class="l" x="320" y="150">36 months</text>',
             "The jump is the hardware. The slope is the support.", "Revenue from a hardware and support bundle", 420, 160)))

    dies.append(_die(
        "w4", "W4", "AFM 291", "A supply commitment you cannot cancel", "New",
        "The conversation treated locked-in supply as the one real margin risk.",
        "A contract is onerous when unavoidable costs exceed the benefits. Provide for the cheaper of finishing or exiting.",
        "IAS 37.66 to IAS 37.68.",
        "US GAAP has no general onerous-contract provision. ASC 330 records losses on firm purchase commitments instead.",
        f"You committed to buy wafers for {musd(on['commit'])}. They are now worth {musd(on['value'])} to you. Cancelling costs a {musd(on['penalty'])} penalty.",
        [_q_num(0, "Loss if you go through with it", f["on_fulfil"], "$ millions", 0.01),
         _q_num(1, "Provision to recognize now", f["on_prov"], "$ millions", 0.01, on["penalty"], "Take the cheaper of fulfilling and exiting.")],
        f"<p>Fulfil: {musd(on['commit'])} - {musd(on['value'])} = {musd(f['on_fulfil'])} loss. Exit: {musd(f['on_penalty'])}. Unavoidable cost = the lower, {musd(f['on_prov'])}.</p>"
        "<p>Debit Loss on onerous contract, credit Provision.</p>",
        "Fall 2026 midterm multiple choice 13 tested the same rule on a lease: provide for the cheaper exit.",
        _fig(_bars([("Fulfil loss", f["on_fulfil"]), ("Exit penalty", f["on_penalty"]), ("Provision", f["on_prov"])]),
             "The provision is the lower of the two ways out.", "Onerous contract: fulfil or exit")))

    dies.append(_die(
        "w5", "W5", "AFM 291", "The useful-life switch", "New",
        "The conversation argued that chips last longer than the lives buyers assume.",
        "A change in estimate is applied now and forward only. A policy change or an error is restated.",
        "IAS 8.36.",
        f"Alphabet moved servers from {d['lives'][0]} to {d['lives'][1]} years. The change cut 2023 depreciation by ${fixed(d['alphabet']['dep_cut'], 1)}bn. {S.cite('goog')}",
        f"{musd(h['cost'])} of servers were to last {h['was']} years, straight line, no residual. After {'one year' if h['after'] == 1 else str(h['after']) + ' years'}, the total life is revised to {h['now']}.",
        [_q_num(0, "New annual depreciation", f["dep1"], "$ millions", 0.01, f["dep_wrong"], "Do not restart from cost: spread the carrying amount over the remaining life."),
         _q_num(1, "Increase in yearly pre-tax profit", f["dep_diff"], "$ millions", 0.01),
         _q_pick("Restate year 1?", ["Yes", "No"], 1, "A change in estimate is prospective."),
         _q_pick("How is a useful-life change applied?", ["Retrospectively", "Prospectively"], 1, "Under IFRS and US GAAP alike.")],
        f"<p>Old: {musd(h['cost'])} / {h['was']} = {musd(f['dep0'])} a year. Carrying amount after one year = {musd(f['nbv'])}.</p>"
        f"<p>New: {musd(f['nbv'])} / {h['now'] - h['after']} remaining years = {musd(f['dep1'])}. Profit rises {musd(f['dep_diff'])} a year with no change in cash.</p>"
        f"<p><span class=\"cl-trap\">Trap:</span> {musd(h['cost'])} / {h['now']} = {musd(f['dep_wrong'])} restarts from cost.</p>",
        "Fall 2026 midterm multiple choice 15 revised a life after several years. Divide by the remaining life, not the new total life.",
        _fig(_bars([("Old depreciation", f["dep0"]), ("New depreciation", f["dep1"]), ("Restart trap", f["dep_wrong"])]),
             "Year 1 stays as booked. The remaining carrying amount is spread forward.", "Depreciation after a life revision")))

    dies.append(_die(
        "w6", "W6", "AFM 291", "The quarter the gross margin fell through the floor", "New",
        "Alex forecast that NVIDIA&#8217;s margin would never fall below 45%.",
        "Write inventory down item by item to net realizable value. Reverse later if NRV recovers, but never above cost.",
        "IAS 2.9 and IAS 2.33.",
        f"The margin was {fixed(f['broke'][1], 1)}% in {f['broke'][0]}, a quarter with about {busd(d['charge']['billion'])} of charges, mostly for inventory. {S.cite('r23', 'p23')}",
        f"Inventory cost {musd(nr['cost'])}; net realizable value {musd(nr['nrv'])}. Next year, with the goods still held, NRV recovers to {musd(nr['nrv2'])}.",
        [_q_num(0, "Write-down this year", f["inv_wd"], "$ millions", 0.01),
         _q_num(1, "Reversal next year under IFRS", f["inv_rev"], "$ millions", 0.01, nr["cost"] - nr["nrv"], "Only up to the new NRV, never above cost."),
         _q_pick("The same reversal at NVIDIA, which reports under US GAAP", ["A %s reversal" % musd(f["inv_rev"]), "No reversal"], 1, "Under ASC 330 the written-down amount is the new cost.")],
        f"<p>Write-down = {musd(nr['cost'])} - {musd(nr['nrv'])} = {musd(f['inv_wd'])}.</p>"
        f"<p>Reversal = {musd(nr['nrv2'])} - {musd(nr['nrv'])} = {musd(f['inv_rev'])}, capped at original cost.</p>"
        "<p><span class=\"cl-trap\">Trap:</span> testing NRV on the total instead of item by item.</p>",
        "The inventory case on the midterm is marked item by item. Never net gains against losses.",
        _fig(_bars([("Cost", nr["cost"]), ("NRV now", nr["nrv"]), ("NRV later", nr["nrv2"])]),
             "IFRS writes down to NRV and reverses up to cost. US GAAP does not reverse.", "Lower of cost and net realizable value")))

    dies.append(_die(
        "w7", "W7", "AFM 291", "Why net income beat the operating story", "New",
        "The conversation said earlier quarters were lifted by gains on equity investments.",
        "Shares fail the principal-and-interest test, so fair value through profit or loss is the default. The OCI election adds costs to the asset, puts gains in OCI, and never recycles them.",
        "IFRS 9.5.7.5.",
        f"Gains were {musd(f['gains'][0][1])} in {f['gains'][0][0]}, {fixed(f['gains'][0][3], 1)}% of that quarter&#8217;s net income. {S.cite('q2', 'q3')} US GAAP has no OCI election for shares.",
        f"Buy {num(eq['shares'])} shares at ${eq['cost_px']} plus a {usd(eq['comm'])} commission. Year-end price ${eq['fv_px']}. No dividends.",
        [_q_num(0, "FVPL: effect on net income for the year", f["eq_fvpl"], "$", 1, f["eq_gain"], "Under FVPL the commission is expensed."),
         _q_num(1, "FVOCI election: effect on net income", 0, "$", 0.5),
         _q_num(2, "FVOCI election: gain in OCI", f["eq_fvoci"], "$", 1, f["eq_gain"], "Under the election the commission is added to cost."),
         _q_pick("On a later sale under FVOCI, does the gain reach net income?", ["Yes, recycled", "No, never recycled"], 1, "It may move within equity to retained earnings."),
         _q_pick("Could NVIDIA, under US GAAP, put these gains in OCI?", ["Yes, by election", "No"], 1, "ASC 321 has no OCI election for shares.")],
        f"<p>FVPL: unrealized gain {usd(f['eq_gain'])} in net income, commission {usd(eq['comm'])} expensed: net {usd(f['eq_fvpl'])}.</p>"
        f"<p>FVOCI: cost {usd(f['eq_fvoci_cost'])}; OCI gain = {usd(f['eq_fvoci'])}; net income untouched.</p>"
        "<p><span class=\"cl-trap\">Trap:</span> debt at FVOCI recycles; shares at FVOCI never do.</p>",
        "The OCI-election case and the FVPL case on past papers turn on the commission: expense it, or add it to cost.",
        _fig(_bars([("FVPL net income", f["eq_fvpl"]), ("FVOCI net income", 0), ("FVOCI in OCI", f["eq_fvoci"])]),
             "The election moves the gain out of net income and capitalizes the commission.", "FVPL against the FVOCI election")))

    dies.append(_die(
        "w11", "W11", "AFM 291", "Research on the income statement, development on the balance sheet", "Adapted",
        "The conversation said the real story is in materials science and architecture, not surface figures.",
        "Research is always expensed. Development is capitalized only from the date all six criteria are met.",
        "IAS 38.54 and IAS 38.57.",
        f"NVIDIA spent {musd(q['rd'])} on research last quarter. Almost none of it is on the balance sheet as an internally generated intangible. {S.cite('q3')} US GAAP generally expenses development as well.",
        "An IFRS chip designer. Sort each cost.",
        [_q_pick("Exploring materials for future transistors", ["Expense", "Capitalize"], 0, "Research."),
         _q_pick("Designing a specific chip after feasibility, intent, ability, market, resources and measurement are all shown", ["Expense", "Capitalize"], 1, "All six criteria met."),
         _q_pick("The same chip&#8217;s design costs from before that date", ["Expense", "Capitalize"], 0, "Never reinstated."),
         _q_pick("Training engineers on the new design tools", ["Expense", "Capitalize"], 0, "Training is never an intangible asset."),
         _q_pick("The specific chip&#8217;s design cost at NVIDIA, under US GAAP", ["Expense", "Capitalize"], 0, "US GAAP expenses development too.")],
        "<p>Six criteria: technical feasibility, intention to complete, ability to use or sell, probable future benefits, adequate resources, reliable measurement.</p>"
        "<p>Capitalize only from the first date all six hold. Finite life: amortize from available for use.</p>",
        "No past paper on file tests this topic. The likely pattern is a dated cost timeline: capitalize only once the last criterion holds.",
        _fig('<rect class="bar" x="8" y="40" width="120" height="36"/><text class="t" x="16" y="63">Research: expense</text>'
             '<rect class="bar" x="148" y="40" width="120" height="36"/><text class="t" x="156" y="63">Early design: expense</text>'
             '<rect class="hot" x="288" y="40" width="120" height="36"/><text class="t" x="296" y="63">All six met: asset</text>',
             "Past expense is never reinstated once the criteria are later met.", "Research and development timeline", 420, 100)))

    dies.append(_die(
        "w12", "W12", "AFM 291", "When the next chip makes yours worth less", "New",
        "The conversation said a chip that stops being competitive cascades down to cheaper uses.",
        "Recoverable amount is the higher of fair value less costs of disposal and value in use.",
        "IAS 36.18 and IAS 36.59.",
        "US GAAP and ASPE use an undiscounted cash-flow test first, then fair value, and do not reverse.",
        f"A GPU cluster has a carrying amount of {musd(im['ca'])}. Fair value less costs to sell {musd(im['fvlcd'])}; value in use {musd(im['viu'])}.",
        [_q_num(0, "Recoverable amount", f["im_rec"], "$ millions", 0.01, im["fvlcd"], "Recoverable amount is the higher of the two."),
         _q_num(1, "Impairment loss", f["im_loss"], "$ millions", 0.01, f["im_trap"], "That used the lower value.")],
        f"<p>Recoverable = max({musd(im['fvlcd'])}, {musd(im['viu'])}) = {musd(f['im_rec'])}. Loss = {musd(im['ca'])} - {musd(f['im_rec'])} = {musd(f['im_loss'])}.</p>"
        "<p>Reversal is allowed later, but never for goodwill and only up to the never-impaired carrying amount.</p>",
        "No past paper on file tests this topic. The instructor problems ask for the loss and the entry under IFRS, then the ASPE contrast.",
        _fig(_bars([("Carrying amount", im["ca"]), ("Fair value less costs", im["fvlcd"]), ("Value in use", im["viu"]), ("Recoverable", f["im_rec"])]),
             "The loss is carrying amount minus the higher of the two recoverable measures.", "Impairment: higher of two values")))

    _hold(len(dies) == 20, "the page no longer carries twenty exam dies")
    return "".join(dies)


def _wafer(f):
    outer = [("s2", "S2"), ("s4", "S4"), ("s5", "S5"), ("s6", "S6"), ("s7", "S7"), ("s8", "S8"),
             ("s9", "S9"), ("s14", "S14"), ("s17", "S17"), ("s18", "S18"), ("s19", "S19"), ("s20", "S20"), ("s21", "S21")]
    inner = [("w3", "W3"), ("w4", "W4"), ("w5", "W5"), ("w6", "W6"), ("w7", "W7"), ("w11", "W11"), ("w12", "W12")]
    cx, cy, R = 200, 200, 188
    out = ['<circle cx="%d" cy="%d" r="%d" fill="none" stroke="currentColor" stroke-width="2"/>' % (cx, cy, R)]
    for ring, radius, stroke in ((outer, 148, "var(--accent)"), (inner, 78, "var(--tool)")):
        n = len(ring)
        for i, (did, lab) in enumerate(ring):
            ang = -math.pi / 2 + 2 * math.pi * i / n
            x, y = cx + radius * math.cos(ang), cy + radius * math.sin(ang)
            out.append('<a class="cl-diebtn" href="#d-%s" data-die="%s"><rect x="%.1f" y="%.1f" width="36" height="28" rx="3" fill="var(--panel)" stroke="%s" stroke-width="2"/>'
                       '<text x="%.1f" y="%.1f" text-anchor="middle" fill="var(--ink)">%s</text></a>'
                       % (did, did, x - 18, y - 14, stroke, x, y + 4, lab))
    return ('<figure class="cl-wafer"><svg viewBox="0 0 400 400" role="img" aria-label="Wafer map of 20 exam topics">%s</svg>'
            '<figcaption>Each die is one exam topic. Answer its questions and the die fills. Outer ring: AFM 382. Inner ring: AFM 291.</figcaption></figure>'
            '<p class="cl-legend"><span><i class="cl-sw a"></i>AFM 382</span><span><i class="cl-sw b"></i>AFM 291</span></p>'
            '<p class="cl-prog" id="cl-prog">0 of 20 dies passed. Click a die to jump to it.</p>' % "".join(out))


def _sheet():
    blocks = [
        (1, "A", "Where did the manufacturing cost go?", "s2"),
        (1, "B", "Which cost equation?", ""),
        (1, "C", "How many hours once workers learn?", "s4"),
        (1, "D", "How many units to break even or hit a target?", "s5"),
        (1, "E", "Which option leaves us better off?", "s6"),
        (1, "F", "Over- or under-applied overhead? Where does it go?", "s8"),
        (1, "G", "Cost per unit when units are identical?", "s9"),
        (1, "H", "Is one plant-wide rate distorting product cost?", "s14"),
        (1, "I", "What should a risk-neutral firm pay to know?", ""),
        (1, "J", "How do support-department costs reach production?", ""),
        (2, "K", "Joint products: allocate the joint cost, or decide to process further?", "s17"),
        (2, "L", "How many to make, buy, collect and borrow?", "s18"),
        (2, "M", "Actual volume differs from planned: flexible budget and sales variances", "s19"),
        (2, "N", "Paid more, used more, or blended differently?", "s20"),
        (2, "O", "Overhead variances and standard-cost entries", ""),
        (2, "P", "Worth investing now for cash later?", "s21"),
        (2, "Q", "Which measure, and what will the manager do?", ""),
        (2, "R", "ESG written answer: moral issue or investment risk?", "filing"),
    ]
    sides = []
    for side in (1, 2):
        rows = []
        for sd, letter, title, target in blocks:
            if sd != side:
                continue
            on = " on" if target else ""
            href = "#filing" if target == "filing" else ("#d-" + target if target else "")
            extra = {"E": "S6 S7", "N": "S19 S20"}.get(letter)
            tag = extra or (target.upper() if target and target != "filing" else ("filing" if target else ""))
            inner = "<b>%s</b><span>%s</span><span>%s</span>" % (letter, esc(title), tag)
            rows.append(('<a class="cl-blk%s" href="%s">%s</a>' if href else '<div class="cl-blk">%s</div>') % ((on, href, inner) if href else (inner,)))
        sides.append('<div class="cl-side"><h3>Side %d</h3>%s</div>' % (side, "".join(rows)))
    return '<div class="cl-sheet">%s</div>' % "".join(sides)


def _careers():
    jobs = [
        ("CPA and audit",
         "Tests the judgment calls behind the numbers: revenue bundles, inventory reserves, useful lives, impairment. The late filing shows the other half of the job: the controls that produce those numbers.",
         "w3 w6 w5 w12"),
        ("Tax",
         "Tax Associate (Co-op) at Taxwide Inc.: worked on 200+ client files. Capital cost allowance on a client&#8217;s return is the tax cousin of the useful-life die: book life and tax life part ways, which is where deferred tax starts.",
         "s21 w5"),
        ("Forensic accounting",
         "Follows the money and the controls: reports that were not escalated, allocations that hide or invent losses, commitments that turn onerous.",
         "s14 s17 w4"),
        ("Data and analytics",
         "Builds the checks behind reported numbers. This page recomputes every figure and refuses to publish if one fails. Variance analysis is the classic analytics question.",
         "s19 s20 s5"),
        ("Semiconductor and tech finance",
         "Equity research and FP&amp;A: margin bridges, supplier cost estimates, make-or-buy on custom chips, and whether a GPU cluster pays back.",
         "s2 s6 s21"),
    ]
    out = []
    for title, body, tags in jobs:
        links = " ".join('<a href="#d-%s">%s</a>' % (t, t.upper()) for t in tags.split())
        out.append("<article><h3>%s</h3><p>%s</p><p>%s</p></article>" % (title, body, links))
    return '<div class="cl-jobs">%s</div>' % "".join(out)


def _js():
    return r"""<script>
(function(){
  var KEY='chip-ledger-dies';
  var S={};
  try{S=JSON.parse(localStorage.getItem(KEY)||'{}');}catch(e){S={};}
  function save(){try{localStorage.setItem(KEY,JSON.stringify(S));}catch(e){}}
  function parse(s){
    s=String(s).replace(/[,\s$]/g,'').replace('\u2212','-');
    if(/^\(.*\)$/.test(s)) s='-'+s.slice(1,-1);
    var m=1;
    if(/[bB]$/.test(s)){m=1e9;s=s.slice(0,-1);}
    else if(/[mM]$/.test(s)){m=1e6;s=s.slice(0,-1);}
    else if(/[kK]$/.test(s)){m=1e3;s=s.slice(0,-1);}
    else if(/%$/.test(s)) s=s.slice(0,-1);
    var v=parseFloat(s);
    return isNaN(v)?null:v*m;
  }
  function mark(q, ok, msg){
    var el=q.querySelector('.cl-res');
    el.className='cl-res '+(ok?'ok':'bad');
    el.textContent=msg;
    var box=el.getBoundingClientRect();
    if(box.bottom>window.innerHeight-200) window.scrollBy(0, box.bottom-(window.innerHeight-200));
    if(ok){S[q.getAttribute('data-id')]=1; save(); paint();}
  }
  function qid(q){
    var die=q.closest('.cl-die');
    var i=[].indexOf.call(die.querySelectorAll('.cl-q'), q);
    return die.id+':'+i;
  }
  function passed(die){
    return [].every.call(die.querySelectorAll('.cl-q'), function(q){return S[qid(q)];});
  }
  function paint(){
    var dies=[].slice.call(document.querySelectorAll('.cl-die'));
    var done=dies.filter(passed).length;
    var prog=document.getElementById('cl-prog');
    if(prog) prog.textContent=done+' of '+dies.length+' dies passed. Click a die to jump to it.';
    dies.forEach(function(die){
      var a=document.querySelector('.cl-diebtn[data-die="'+die.id.slice(2)+'"]');
      if(!a) return;
      a.classList.toggle('on', passed(die));
    });
  }
  document.querySelectorAll('.cl-q').forEach(function(q){
    q.setAttribute('data-id', qid(q));
    if(S[qid(q)]){var el=q.querySelector('.cl-res'); el.className='cl-res ok'; el.textContent='Passed earlier.';}
  });
  paint();
  document.addEventListener('click', function(e){
    var pick=e.target.closest('.cl-pick');
    if(pick){
      var q=pick.closest('.cl-q');
      q.querySelectorAll('.cl-pick').forEach(function(b){b.setAttribute('aria-pressed', b===pick?'true':'false');});
      var ok=+pick.getAttribute('data-j')===+q.getAttribute('data-a');
      mark(q, ok, ok?('Right. '+(q.getAttribute('data-why')||'')):'Not this one. Try again or open the working.');
      return;
    }
    var btn=e.target.closest('[data-check]');
    if(!btn) return;
    var q=btn.closest('.cl-q');
    var raw=q.querySelector('input').value;
    var v=parse(raw);
    if(v===null){mark(q,false,'Type a number first.'); return;}
    var ans=+q.getAttribute('data-a'), tol=+q.getAttribute('data-tol'), scale=+q.getAttribute('data-scale')||1;
    var close=function(x){return Math.abs(x-ans)<=tol;};
    var ok=close(v)||(scale!==1 && close(v/scale));
    var fu=q.getAttribute('data-fu');
    if(fu && !ok && close(Math.abs(v))){mark(q,false,'Enter the size as a positive number and choose F or U.'); return;}
    if(fu){
      var f=q.querySelector('select').value;
      if(ok && f!==fu){mark(q,false,f===''?'Amount right. Now pick F or U.':'Amount right, direction wrong.'); return;}
    }
    var trap=q.getAttribute('data-trap');
    if(!ok && trap!==null){
      var t=+trap, near=function(x){return Math.abs(x-t)<=Math.max(Math.abs(t)*0.002,0.005);};
      if(near(v)||(scale!==1 && near(v/scale))){mark(q,false,'That is the trap answer. '+(q.getAttribute('data-trapmsg')||'')); return;}
    }
    mark(q, ok, ok?'Right.':'Not yet. Find the first wrong step, then check again.');
  });
})();
</script>"""


def region(d=None):
    """The generated region of the page, exactly as check 64 expects it."""
    f = facts(d)
    d, q = f["d"], f["q"]
    S = cp.Sources(d["sources"], WHO)
    claims = _claims(f)
    tally = {k: sum(1 for c in claims if c[0] == k) for k, _n in VERDICTS}
    names = dict(VERDICTS)

    s1 = (f'<p class="cm-lede">Gross margin was {fixed(q["margin"], 1)}%. Net income was {fixed(f["pc"]["net"], 1)}% of sales. The distance between them is everything that never touches a chip&#8217;s cost: research {musd(q["rd"])}, selling and administration {musd(q["sga"])}, and tax. {S.cite("q3")}</p>\n'
          + _hundred(f) + "\n" + _wafer(f))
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
    s5 = ('<p class="cm-lede">Twenty exam topics sit under the conversation: thirteen from AFM 382 and seven from AFM 291. The numbers in each practice case are made up. Attempt the questions before opening the working. Labels: Official from a filing, Adapted from a real case reshaped for the course, New for invented numbers with the course method, Uncertain where a figure could not be confirmed.</p>\n'
          '<div class="cl-dies">\n' + _dies(f, S) + "</div>")
    s6 = (f'<p>On 4 December 2026 NVIDIA told the SEC its quarterly report would be late. The notice disclosed material weaknesses in internal control over financial reporting, and said the company&#8217;s earlier conclusion that those controls worked should no longer be relied on. It also said the weaknesses had not caused a misstatement in statements already issued. {S.cite("nt")}</p>'
          f'\n<p>The notice names two failures: senior management did not set an appropriate tone at the top, and controls over the Speak Up Hotline did not escalate reports, including matters involving executive officers. The Board had opened an independent investigation on 8 November 2026, which also covers export controls. {S.cite("nt")}</p>'
          f'\n<p>The report was filed on 9 December, with the same revenue and net income. It says disclosure controls were not effective at the end of the quarter. {S.cite("tenq")}</p>'
          '\n<p>For a reader of this page the two facts sit together. Every line of the quarter above agrees with the release, and agreeing with a release is a test of copying. Whether the process behind the release can be trusted is a different test, and here the company&#8217;s own filing says the controls fell short.</p>'
          '\n<div class="cl-case" id="filing"><p><b>Written drill, Study Sheet block R.</b> Using the block R pattern (observation, measure, what it can and cannot show, so what), write four lines: is NVIDIA&#8217;s control weakness a moral issue or an investment risk?</p>'
          '<details class="cp-try"><summary>Show a model answer</summary>'
          '<p>Observation: management&#8217;s own filing says the control environment and escalation of hotline reports failed.</p>'
          '<p>Measure: a material weakness disclosure, and the statement that the fiscal 2026 internal-control conclusions should no longer be relied upon.</p>'
          '<p>What it can and cannot show: it shows the process was not reliable; it does not show the past numbers were wrong. The filing says they were not misstated.</p>'
          '<p>So what: both. Moral, because governance failed at the top. Investment risk, because weak controls raise the chance of a future misstatement, and the quarterly report was already late.</p>'
          '</details></div>')
    s_sheet = ('<p class="cm-lede">Alex&#8217;s two-sided AFM 382 sheet, blocks A to R. Dark blocks are drilled on this page. Pale blocks are not covered here.</p>\n'
               + _sheet())
    s_jobs = ('<p class="cm-lede">None of these jobs asks what a joint cost is. They ask you to find the margin hiding in a supplier&#8217;s numbers, or to tell an auditor why a useful life changed.</p>\n'
              + _careers()
              + '<p>Roles are described in general terms. No salaries or hiring figures are given because none were checked. <span class="cl-lbl">Uncertain</span></p>')
    s7 = (f'<ul><li>NVIDIA&#8217;s quarter, its gains and all of its quarterly margins were read again in its own releases on 19 December 2026. Research and development of {musd(q["rd"])} and selling, general and administration of {musd(q["sga"])} were read again in the same release on 21 December 2026.</li>'
          f'<li>Alphabet&#8217;s 2023 Form 10-K was read again on 21 December 2026: servers moved from {d["lives"][0]} years to {d["lives"][1]}, depreciation fell by ${fixed(d["alphabet"]["dep_cut"], 1)} billion, and net income rose by ${fixed(d["alphabet"]["ni_up"], 1)} billion.</li>'
          '<li>Micron&#8217;s quarterly margins were collected from its releases on 4 December 2026. Only the latest was checked a second time.</li>'
          '<li>NVIDIA&#8217;s late-filing notice was read again on 21 December 2026. The 9 December quarterly report was read on 4 December 2026, except that the current page already records the filing date and the unchanged revenue and net income.</li>'
          '<li>The bill of materials and the supplier margins are a chatbot&#8217;s numbers. They are shown to test its reasoning, not as facts.</li>'
          '<li>Practice numbers on the twenty dies are invented and describe no company. Course rules are taken from Study Sheet v4 and the named IFRS paragraphs.</li>'
          '<li>This is a study of accounting, not investment advice.</li></ul>\n'
          '<h3>Sources</h3>\n' + S.listing()
          + _js())
    secs = [cp.section(i, rail, hid, t, b_) for i, (rail, hid, t, b_) in enumerate((
        ("The quarter", "quarter", "Where $100 of sales went", s1),
        ("The claims", "claims", "What the AI said, tested", s2),
        ("The chain", "chain", "The physical cost that was not", s3),
        ("Over time", "margins", "How far a margin can fall", s4),
        ("Worked", "worked", "Twenty exam topics behind the argument", s5),
        ("Controls", "controls", "The numbers agree. The controls did not pass", s6),
        ("The sheet", "sheet", "Study Sheet v4, block by block", s_sheet),
        ("Careers", "careers", "Where this exact work gets done", s_jobs),
        ("Limits", "limits", "What was checked, and when", s7)), 1)]
    nq = 0
    # counted after the dies exist: each question is one self-grading item
    nq = s5.count('class="cl-q"')
    return cp.region(
        ["Cost analysis", "%d claims checked" % len(claims), "20 exam dies"], TITLE,
        "Alex asked an AI chatbot why NVIDIA&#8217;s margins are so high, then checked what it said against the companies&#8217; own releases. "
        f"{tally['no']} of {len(claims)} statements did not hold, and one of those was his own. Twenty exam dies sit underneath, with self-grading drills.",
        "<b>Who did what.</b> The conversation, the questions and the forecast are Alex&#8217;s. An AI agent looked up the filings, wrote the code that "
        "computes every figure, and helped write the worked questions and this page. Company figures carry a source. The numbers in the worked "
        "questions are invented and describe no company.",
        _css(), secs)


def stale():
    return cp.stale(PAGE, region(), "build/chip_ledger.py")


if __name__ == "__main__":
    print("%s: %s" % (PAGE, "written" if cp.write(PAGE, TITLE, region()) else "already current"))
