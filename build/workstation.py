# -*- coding: utf-8 -*-
"""The Desk: a static reading of the Dollarama valuation.

Reads content/valuation-output.json and writes lab/workstation/model.json
and lab/workstation/index.html. The browser engine in
lab/workstation/engine.js is the same arithmetic. build/workstation_parity.py
checks the two against the recorded output.

Nothing here recomputes a cash flow. Lattice cells, anchors, the tax base,
the validation and the allocation are copied. Differences are integer cents.
"""
import json, os
from decimal import Decimal, ROUND_HALF_UP

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "content", "valuation-output.json")
OUT_DIR = os.path.join(ROOT, "lab", "workstation")
OUT_JSON = os.path.join(OUT_DIR, "model.json")
OUT_HTML = os.path.join(OUT_DIR, "index.html")

X0, X1 = 52.0, 702.0
TOP, BOT = 22.0, 260.0
YMIN, YMAX = 11000, 21000
CHART_W, CHART_H = 720, 292

FIELDS = ["high", "high_book", "low", "low_book"]
SERIES = [
    "3% terminal growth, capital cost allowance",
    "3% terminal growth, book depreciation",
    "2% terminal growth, capital cost allowance",
    "2% terminal growth, book depreciation",
]


def load():
    with open(SRC, encoding="utf-8") as f:
        return json.load(f, parse_float=Decimal)


def cents(d):
    q = Decimal(d).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return int(q * 100)


def numstr(d):
    return format(Decimal(d), "f")


def money(c):
    c = int(c)
    sign = "-" if c < 0 else ""
    n = abs(c)
    return f"{sign}${n // 100:,}.{n % 100:02d}"


def signed(c):
    c = int(c)
    if c > 0:
        return "+" + money(c)
    return money(c)


def thou(n):
    n = int(n)
    sign = "-" if n < 0 else ""
    return sign + f"{abs(n):,}"


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def idx(growth, shield):
    return (0 if growth == 3 else 2) + (1 if shield == "book" else 0)


def shield_name(shield):
    return "book depreciation" if shield == "book" else "capital cost allowance"


def cell(model, g, growth, shield):
    return model["lattice"][g][idx(growth, shield)]


def quote(model, state):
    if state["g"] == "exact":
        anchor = model["anchors"]["expansion"]
        c = anchor["book_cents"] if state["shield"] == "book" else anchor["cca_cents"]
        field = "value_per_share_on_book_depreciation" if state["shield"] == "book" else "value_per_share"
        return {"cents": c, "source": "anchor", "anchor": "expansion",
                "g": model["nearest_g"], "g_label": model["exact_g"], "growth": 3,
                "shield": state["shield"], "field": field}
    g = state["g"]
    return {"cents": cell(model, g, state["growth"], state["shield"]),
            "source": "lattice", "g": g, "g_label": str(g), "growth": state["growth"],
            "shield": state["shield"], "field": FIELDS[idx(state["growth"], state["shield"])]}


def lattice_state(model, state):
    if state["g"] == "exact":
        return {"g": model["nearest_g"], "growth": 3, "shield": state["shield"]}
    return {"g": state["g"], "growth": state["growth"], "shield": state["shield"]}


def bridge(model, a, b):
    qa, qb = quote(model, a), quote(model, b)
    la, lb = lattice_state(model, a), lattice_state(model, b)

    def q(st):
        return quote(model, st)["cents"]

    def path(order):
        steps, cur = [], {"g": lb["g"], "growth": lb["growth"], "shield": lb["shield"]}
        prev = q(cur)
        for kind in order:
            nxt = dict(cur)
            if kind == "share":
                nxt["g"] = la["g"]
            elif kind == "growth":
                nxt["growth"] = la["growth"]
            else:
                nxt["shield"] = la["shield"]
            now = q(nxt)
            steps.append({"kind": kind, "cents": now - prev, "from": dict(cur), "to": dict(nxt)})
            cur, prev = nxt, now
        return steps

    share_first = path(["share", "growth", "shield"])
    growth_first = path(["growth", "share", "shield"])
    path_sum = sum(s["cents"] for s in share_first)
    residual_a = qa["cents"] - q(la)
    residual_b = qb["cents"] - q(lb)
    diff = qa["cents"] - qb["cents"]
    return {"a": qa, "b": qb, "difference": diff, "share_first": share_first,
            "growth_first": growth_first, "residual_a": residual_a,
            "residual_b": residual_b, "ties": path_sum + residual_a - residual_b == diff}


def moves(model, spec):
    share = (cell(model, spec["shareTo"], spec["shareGrowth"], spec["shareShield"])
             - cell(model, spec["shareFrom"], spec["shareGrowth"], spec["shareShield"]))
    growth = (cell(model, spec["growthAt"], 3, spec["growthShield"])
              - cell(model, spec["growthAt"], 2, spec["growthShield"]))
    shield = (cell(model, spec["shieldAt"], spec["shieldGrowth"], "cca")
              - cell(model, spec["shieldAt"], spec["shieldGrowth"], "book"))
    return {"share": share, "growth": growth, "shield": shield}


def test_claim(model, spec):
    m = moves(model, spec)
    rank = sorted((("share", abs(m["share"])), ("growth", abs(m["growth"])),
                   ("shield", abs(m["shield"]))), key=lambda r: (-r[1], r[0]))
    top = rank[0][1]
    winners = [r[0] for r in rank if r[1] == top]
    return {"holds": len(winners) == 1 and winners[0] == spec["pick"],
            "winners": winners, "moves": m, "pick": spec["pick"]}


def theorem(model):
    lat = model["lattice"]
    min_growth = max_share = max_shield = None
    monotonic = True
    for s in range(4):
        series = [lat[g][s] for g in range(len(lat))]
        for g in range(len(series) - 1):
            if series[g + 1] < series[g]:
                monotonic = False
        lo = hi = series[0]
        lo_g = hi_g = 0
        for g, v in enumerate(series):
            if v < lo:
                lo, lo_g = v, g
            if v > hi:
                hi, hi_g = v, g
        if max_share is None or (hi - lo) > max_share["cents"]:
            max_share = {"cents": hi - lo, "series": s, "from": lo_g, "to": hi_g}
    for g in range(len(lat)):
        for s in range(2):
            gm = lat[g][s] - lat[g][s + 2]
            if min_growth is None or gm < min_growth["cents"]:
                min_growth = {"cents": gm, "g": g, "shield": "book" if s == 1 else "cca"}
        for pair, growth in (((0, 1), 3), ((2, 3), 2)):
            sh = abs(lat[g][pair[0]] - lat[g][pair[1]])
            if max_shield is None or sh > max_shield["cents"]:
                max_shield = {"cents": sh, "g": g, "growth": growth}
    return {
        "min_growth_cents": min_growth["cents"], "min_growth_g": min_growth["g"],
        "min_growth_shield": min_growth["shield"],
        "max_share_cents": max_share["cents"], "max_share_series": max_share["series"],
        "max_share_from": max_share["from"], "max_share_to": max_share["to"],
        "max_shield_cents": max_shield["cents"], "max_shield_g": max_shield["g"],
        "max_shield_growth": max_shield["growth"], "monotonic": monotonic,
        "growth_beats_share": min_growth["cents"] > max_share["cents"],
    }


def presets(model):
    exp, maint = model["anchors"]["expansion"], model["anchors"]["maintenance"]
    n = model["nearest_g"]
    diagonal = exp["cca_cents"] - maint["cca_cents"]
    share2 = cell(model, n, 2, "cca") - cell(model, 0, 2, "cca")
    share3 = cell(model, n, 3, "cca") - cell(model, 0, 3, "cca")
    growth = cell(model, n, 3, "cca") - cell(model, n, 2, "cca")
    relation = price_relation(model["price_cents"], exp["cca_cents"], maint["cca_cents"])
    shield_gap = exp["gap_cents"] if exp["gap_cents"] > maint["gap_cents"] else maint["gap_cents"]
    return {
        "programme": {"holds": share2 == diagonal or share3 == diagonal,
                      "diagonal": diagonal, "share2": share2, "share3": share3},
        "price_above": {"holds": relation == "above both estimates", "relation": relation},
        "shield": {"holds": shield_gap >= abs(diagonal), "shield_gap": shield_gap,
                   "diagonal": diagonal},
        "owned_only": {"holds": model["tax"]["owned_only"] >= 0,
                       "owned_only": model["tax"]["owned_only"]},
        "terminal": {"holds": exp["tv_share_bp"] <= 500000, "tv_share_bp": exp["tv_share_bp"]},
        "allocation": {"holds": model["allocation"]["spread_cents"] >= 100,
                       "spread_cents": model["allocation"]["spread_cents"]},
        "growth_over_share": {"holds": growth > share2 and growth > share3,
                              "growth": growth, "share2": share2, "share3": share3},
    }


def price_relation(price, a, b):
    lo, hi = (a, b) if a < b else (b, a)
    if price < lo:
        return "below both estimates"
    if price > hi:
        return "above both estimates"
    if lo == hi:
        return "equal to both estimates"
    if price == lo:
        return "equal to the lower estimate"
    if price == hi:
        return "equal to the higher estimate"
    return "between the estimates"


def pack_anchor(raw, kind):
    ev = int(raw["enterprise_value"])
    nonop = int(raw["non_operating_assets"])
    debt = int(raw["borrowings"])
    equity = int(raw["equity_value"])
    pv_f = int(raw["present_value_of_forecast"])
    pv_t = int(raw["present_value_of_terminal"])
    cca = cents(raw["value_per_share"])
    book = cents(raw["value_per_share_on_book_depreciation"])
    lines = []
    for ln in raw["lines"]:
        parts = (int(ln["ebitda"]) - int(ln["lease_payments"]) - int(ln["cash_tax"])
                 - int(ln["capex"]) - int(ln["change_in_working_capital"]))
        lines.append({
            "year": int(ln["fiscal_year"]),
            "ebitda": int(ln["ebitda"]), "lease": int(ln["lease_payments"]),
            "tax": int(ln["cash_tax"]), "capex": int(ln["capex"]),
            "nwc": int(ln["change_in_working_capital"]),
            "fcff": int(ln["free_cash_flow"]), "parts": parts,
            "residual": int(ln["free_cash_flow"]) - parts,
        })
    sched = raw["schedule"][0]
    classes = [{"name": c["name"], "cca_class": c["cca_class"], "cca": int(c["cca"])}
               for c in sched["classes"]]
    csum = sum(c["cca"] for c in classes)
    total = int(sched["total_cca"])
    return {
        "name": raw["anchor"], "kind": kind,
        "cca_cents": cca, "book_cents": book, "gap_cents": cca - book,
        "recorded_gap_cents": cents(raw["cca_versus_book_per_share"]),
        "growth": int(raw["terminal"]["growth"]),
        "g_label": numstr(raw["growth_capex_share"]),
        "tv_share": numstr(raw["terminal_share_of_enterprise_value"]),
        "tv_share_bp": int((Decimal(raw["terminal_share_of_enterprise_value"]) * Decimal(10000))
                           .to_integral_value(rounding=ROUND_HALF_UP)),
        "equity": equity, "ev": ev, "non_operating": nonop, "borrowings": debt,
        "equity_sum": ev + nonop - debt,
        "pv_forecast": pv_f, "pv_terminal": pv_t, "ev_parts": pv_f + pv_t,
        "ev_residual": (pv_f + pv_t) - ev,
        "terminal_value": int(raw["terminal"]["value"]),
        "lines": lines, "classes": classes,
        "class_total": total, "class_sum": csum, "class_residual": total - csum,
        "note": raw["note"],
    }


def per_share_from_equity(equity, shares):
    raw = (Decimal(equity) * Decimal(1000)) / Decimal(shares)
    return cents(raw)


def build_model(raw):
    lattice = []
    for i, row in enumerate(raw["lattice"]["rows"]):
        if int(row["g"]) != i:
            raise SystemExit(f"lattice row {i} is labelled {row['g']}")
        lattice.append([cents(row[k]) for k in FIELDS])
    anchors_raw = {a["anchor"]: a for a in raw["anchors"]}
    expansion = pack_anchor(anchors_raw["Expansion reading"], "expansion")
    maintenance = pack_anchor(anchors_raw["Maintenance reading"], "maintenance")
    if expansion["gap_cents"] != expansion["recorded_gap_cents"]:
        raise SystemExit("expansion shield gap does not match the recorded per-share gap")
    if maintenance["gap_cents"] != maintenance["recorded_gap_cents"]:
        raise SystemExit("maintenance shield gap does not match the recorded per-share gap")
    shares = int(raw["cost_of_capital"]["shares_outstanding"])
    for anchor, equity_key in ((expansion, "equity_value"), (maintenance, "equity_value")):
        anchor["per_share_from_equity"] = per_share_from_equity(anchor["equity"], shares)
        book_equity = int(anchors_raw[anchor["name"]]["equity_value_on_book_depreciation"])
        anchor["book_equity"] = book_equity
        anchor["book_from_equity"] = per_share_from_equity(book_equity, shares)
    exact = Decimal(raw["expansion_growth_capex_share"])
    nearest = int(exact.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    tb = raw["tax_base"]["current"]
    dtl = int(tb["deferred_tax_liability_property"])
    rate = Decimal(tb["statutory_rate"])
    unrounded = (Decimal(dtl) / (rate / Decimal(100))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    td = int(tb["temporary_difference"])
    nbv = int(tb["owned_net_book_value"])
    rou = int(tb["right_of_use_net_book_value"])
    owned_only = int(tb["reading_owned_only_ucc"])
    with_rou = int(tb["reading_with_right_of_use_ucc"])
    v = raw["validation"]
    diff = int(v["difference"])
    base = int(v["disclosed_current_tax_on_the_canadian_base"])
    recomputed = (Decimal(diff) / Decimal(base) * Decimal(100)).quantize(
        Decimal("0.0001"), rounding=ROUND_HALF_UP)
    alloc_raw = raw["allocation_sensitivity"]
    cases = [{"name": name, "cents": cents(item["value_per_share"])}
             for name, item in alloc_raw["cases"].items()]
    cap = raw["cost_of_capital"]
    beta = raw["assumed"]["beta"]
    model = {
        "issuer": "Dollarama Inc.",
        "fiscal": raw["base_year"]["fiscal_year"],
        "price_cents": cents(cap["share_price"]),
        "shares": shares,
        "exact_g": numstr(exact),
        "nearest_g": nearest,
        "lattice": lattice,
        "anchors": {"expansion": expansion, "maintenance": maintenance},
        "tax": {
            "dtl": dtl, "rate": numstr(rate),
            "unrounded": f"{unrounded:,.2f}",
            "td": td, "nbv": nbv, "rou": rou,
            "owned_only": owned_only, "with_rou": with_rou,
            "owned_ties": nbv - td == owned_only,
            "with_ties": nbv + rou - td == with_rou,
        },
        "validation": {
            "what": v["what"],
            "modelled": int(v["modelled_current_tax"]),
            "disclosed": int(v["disclosed_current_tax_expense"]),
            "pillar": int(v["less_pillar_two_top_up"]),
            "base": base, "difference": diff,
            "percent": numstr(v["difference_percent"]),
            "percent_from_rounded": format(recomputed, "f"),
            "base_ties": int(v["disclosed_current_tax_expense"]) - int(v["less_pillar_two_top_up"]) == base,
            "diff_ties": int(v["modelled_current_tax"]) - base == diff,
        },
        "allocation": {
            "what": alloc_raw["what"],
            "cases": cases,
            "spread_cents": cents(alloc_raw["spread_per_share"]),
        },
        "reverse": [{
            "anchor": r["anchor"],
            "implied_wacc": numstr(r["implied_wacc"]),
            "declared_wacc": numstr(r["declared_wacc"]),
            "implied_growth": numstr(r["implied_terminal_growth_at_declared_wacc"]),
            "declared_growth": numstr(r["declared_terminal_growth"]),
        } for r in raw["reverse"]],
        "inputs": {
            "risk_free": numstr(raw["assumed"]["risk_free_rate"]["value"]),
            "risk_free_source": raw["assumed"]["risk_free_rate"]["source"],
            "risk_free_caveat": raw["assumed"]["risk_free_rate"]["caveat"],
            "erp": numstr(raw["assumed"]["equity_risk_premium"]["value"]),
            "erp_source": raw["assumed"]["equity_risk_premium"]["source"],
            "erp_caveat": raw["assumed"]["equity_risk_premium"]["caveat"],
            "beta": numstr(beta["value"]),
            "beta_source": beta["source"],
            "beta_caveat": beta["caveat"],
            "beta_low": numstr(cap["beta_regression"]["low"]),
            "beta_high": numstr(cap["beta_regression"]["high"]),
            "ke": numstr(cap["cost_of_equity"]),
            "ke_low": numstr(cap["cost_of_equity_at_beta_low"]),
            "ke_high": numstr(cap["cost_of_equity_at_beta_high"]),
            "kd": numstr(cap["cost_of_debt"]),
            "wacc": numstr(cap["wacc"]),
            "tax_rate": numstr(cap["tax_rate"]),
            "weight_equity": numstr(cap["weight_equity"]),
            "weight_debt": numstr(cap["weight_debt"]),
            "class13_years": int(raw["assumed"]["class13_write_off_years"]["value"]),
            "class13_caveat": raw["assumed"]["class13_write_off_years"]["caveat"],
            "law": raw["law_source"],
        },
    }
    # The public engine reads a slimmer anchor. Keep both: full audit stays,
    # and the keys the engine uses are on the same object.
    if lattice[0][2] != maintenance["cca_cents"] or lattice[0][3] != maintenance["book_cents"]:
        raise SystemExit("maintenance anchor is not lattice row 0 at 2% terminal growth")
    if lattice[nearest][0] == expansion["cca_cents"]:
        raise SystemExit("published expansion collided with the integer lattice step")
    return model


def step_text(step):
    if step["kind"] == "share":
        return (f"Growth share {step['from']['g']}% to {step['to']['g']}%, "
                f"terminal growth held at {step['from']['growth']}%, "
                f"{shield_name(step['from']['shield'])}")
    if step["kind"] == "growth":
        return (f"Terminal growth {step['from']['growth']}% to {step['to']['growth']}%, "
                f"growth share held at {step['from']['g']}%, "
                f"{shield_name(step['from']['shield'])}")
    return (f"Tax shield, {shield_name(step['from']['shield'])} to {shield_name(step['to']['shield'])}, "
            f"growth share held at {step['from']['g']}% and terminal growth held at "
            f"{step['from']['growth']}%")


def bridge_items(model, br, include_residual):
    items = []
    if include_residual and br["residual_b"]:
        items.append((f"Published expansion case rather than the {model['nearest_g']}% step, "
                      f"{shield_name(br['b']['shield'])}", -br["residual_b"]))
    for step in br["share_first"]:
        items.append((step_text(step), step["cents"]))
    if include_residual and br["residual_a"]:
        items.append((f"Published expansion case rather than the {model['nearest_g']}% step, "
                      f"{shield_name(br['a']['shield'])}", br["residual_a"]))
    lis = []
    for text, c in items:
        lis.append(f"<li><span>{esc(text)}</span><data value=\"{c}\">{signed(c)}</data></li>")
    return "\n".join(lis)


def other_items(br):
    return "\n".join(
        f"<li><span>{esc(step_text(s))}</span><data value=\"{s['cents']}\">{signed(s['cents'])}</data></li>"
        for s in br["growth_first"])


def claim_sentence(model, spec, th):
    claim = test_claim(model, spec)
    names = {"share": "the growth share", "growth": "terminal growth", "shield": "the tax shield"}
    m = claim["moves"]
    bits = (f"Growth share from {spec['shareFrom']}% to {spec['shareTo']}%, at "
            f"{spec['shareGrowth']}% terminal growth and {shield_name(spec['shareShield'])}: "
            f"{signed(m['share'])}. Terminal growth at a {spec['growthAt']}% growth share, "
            f"{shield_name(spec['growthShield'])}: {signed(m['growth'])}. Tax shield at a "
            f"{spec['shieldAt']}% growth share and {spec['shieldGrowth']}% terminal growth: "
            f"{signed(m['shield'])}. ")
    bound = ""
    if th["growth_beats_share"] and th["min_growth_cents"] > th["max_shield_cents"]:
        bound = (" No setting of these three moves changes the ranking: the smallest "
                 f"terminal-growth switch is {money(th['min_growth_cents'])}, the largest "
                 f"growth-share move is {money(th['max_share_cents'])}, and the largest "
                 f"tax-shield switch is {money(th['max_shield_cents'])}.")
    if len(claim["winners"]) != 1:
        bits += "Two of the moves are equal in absolute value, so a claim that one is strictly the largest does not hold."
    elif claim["holds"]:
        bits += f"The largest absolute move is {names[claim['winners'][0]]}. The claim holds." + bound
    else:
        bits += (f"The largest absolute move is {names[claim['winners'][0]]}. The claim that "
                 f"{names[spec['pick']]} is the largest does not hold.") + bound
    return bits


def xy(g, c):
    x = X0 + (float(g) / 100.0) * (X1 - X0)
    y = TOP + (YMAX - c) / float(YMAX - YMIN) * (BOT - TOP)
    return f"{x:.1f},{y:.1f}"


def y_of(c):
    return TOP + (YMAX - c) / float(YMAX - YMIN) * (BOT - TOP)


def x_of(g):
    return X0 + (float(g) / 100.0) * (X1 - X0)


def chart_svg(model):
    series = [("s-3cca", 0), ("s-3book", 1), ("s-2cca", 2), ("s-2book", 3)]
    lines = []
    for cls, s in series:
        pts = " ".join(xy(g, model["lattice"][g][s]) for g in range(101))
        lines.append(f'<polyline class="{cls}" points="{pts}"/>')
    grids = []
    for dollars in (120, 150, 180, 210):
        y = y_of(dollars * 100)
        grids.append(f'<line x1="{X0:.0f}" y1="{y:.1f}" x2="{X1:.0f}" y2="{y:.1f}" stroke="var(--rule)"/>')
        grids.append(f'<text x="48" y="{y + 3:.1f}" text-anchor="end">${dollars}</text>')
    for g, label in ((0, "0%"), (model["nearest_g"], f"{model['nearest_g']}%"), (100, "100%")):
        x = x_of(g)
        grids.append(f'<text x="{x:.1f}" y="{BOT + 16:.0f}" text-anchor="middle">{label}</text>')
    py = y_of(model["price_cents"])
    price_label = f"{model['price_cents'] // 100}.{model['price_cents'] % 100:02d}"
    price = (f'<line class="s-price" x1="{X0:.0f}" y1="{py:.1f}" x2="{X1:.0f}" y2="{py:.1f}"/>'
             f'<text x="{X1 - 4:.0f}" y="{py - 4:.1f}" text-anchor="end" fill="var(--ref)">{price_label}</text>')
    ax, bx = x_of(model["exact_g"]), x_of(0)
    marks = (
        f'<line id="mark-a" class="s-mark" x1="{ax:.2f}" y1="{TOP:.0f}" x2="{ax:.2f}" y2="{BOT:.0f}"/>'
        f'<text id="mark-a-lab" x="{ax:.2f}" y="{TOP + 18:.0f}" text-anchor="middle">A</text>'
        f'<line id="mark-b" class="s-mark" x1="{bx:.2f}" y1="{TOP:.0f}" x2="{bx:.2f}" y2="{BOT:.0f}"/>'
        f'<text id="mark-b-lab" x="{bx + 8:.2f}" y="{TOP + 18:.0f}" text-anchor="start">B</text>'
    )
    exp = model["anchors"]["expansion"]["cca_cents"]
    maint = model["anchors"]["maintenance"]["cca_cents"]
    desc = (f"Four recorded series of value per share against the growth share of capital spending, "
            f"from 0% to 100%. The published expansion reading is {money(exp)} and the maintenance "
            f"reading is {money(maint)}. A horizontal line marks the {money(model['price_cents'])} close.")
    return f'''<svg id="chart" class="chart" viewBox="0 0 {CHART_W} {CHART_H}" role="img" aria-labelledby="chart-title chart-desc" data-x0="{X0:.0f}" data-x1="{X1:.0f}" data-top="{TOP:.0f}" data-bot="{BOT:.0f}">
<title id="chart-title">Value per share against the growth share</title>
<desc id="chart-desc">{esc(desc)}</desc>
{"".join(grids)}
{"".join(lines)}
{price}
{marks}
</svg>'''


def fcff_table(anchor):
    rows = []
    for ln in anchor["lines"]:
        rows.append(
            "<tr>"
            f"<td>FY{ln['year']}</td>"
            f"<td class=\"n\">{thou(ln['ebitda'])}</td>"
            f"<td class=\"n\">{thou(ln['lease'])}</td>"
            f"<td class=\"n\">{thou(ln['tax'])}</td>"
            f"<td class=\"n\">{thou(ln['capex'])}</td>"
            f"<td class=\"n\">{thou(ln['nwc'])}</td>"
            f"<td class=\"n\">{thou(ln['fcff'])}</td>"
            f"<td class=\"n\">{thou(ln['parts'])}</td>"
            f"<td class=\"n\">{thou(ln['residual'])}</td>"
            "</tr>")
    return (
        f"<div class=\"scroll\"><table><caption>{esc(anchor['name'])}, thousand Canadian dollars. "
        "Free cash flow is earnings before interest, tax, depreciation and amortisation, "
        "minus lease payments, cash tax, capital spending and the change in working capital. "
        "The last column is the recorded free cash flow minus the sum of those recorded parts.</caption>"
        "<thead><tr><th>Year</th><th class=\"n\">EBITDA</th><th class=\"n\">Lease</th>"
        "<th class=\"n\">Cash tax</th><th class=\"n\">Capex</th><th class=\"n\">Working capital</th>"
        "<th class=\"n\">Free cash flow</th><th class=\"n\">Sum of parts</th><th class=\"n\">Residual</th>"
        "</tr></thead><tbody>"
        + "\n".join(rows) + "</tbody></table></div>")


def class_table(anchor):
    rows = [f"<tr><td>{esc(c['name'])}</td><td>Class {esc(c['cca_class'])}</td><td class=\"n\">{thou(c['cca'])}</td></tr>"
            for c in anchor["classes"]]
    rows.append(f"<tr><td>Sum of the rounded class claims</td><td></td><td class=\"n\">{thou(anchor['class_sum'])}</td></tr>")
    rows.append(f"<tr><td>Recorded total allowance</td><td></td><td class=\"n\">{thou(anchor['class_total'])}</td></tr>")
    rows.append(f"<tr><td>Residual</td><td></td><td class=\"n\">{thou(anchor['class_residual'])}</td></tr>")
    return ("<table><caption>First forecast year, allowance by class, thousand Canadian dollars, "
            f"{esc(anchor['name'])}.</caption><thead><tr><th>Class</th><th>Schedule</th>"
            "<th class=\"n\">Allowance</th></tr></thead><tbody>" + "\n".join(rows) + "</tbody></table>")


def equity_table(anchor, shares):
    return f'''<table>
<caption>{esc(anchor["name"])}, thousand Canadian dollars except the per-share line</caption>
<tbody>
<tr><th scope="row">Enterprise value</th><td class="n">{thou(anchor["ev"])}</td></tr>
<tr><th scope="row">Non-operating assets</th><td class="n">{thou(anchor["non_operating"])}</td></tr>
<tr><th scope="row">Borrowings</th><td class="n">{thou(anchor["borrowings"])}</td></tr>
<tr><th scope="row">Sum</th><td class="n">{thou(anchor["equity_sum"])}</td></tr>
<tr><th scope="row">Recorded equity</th><td class="n">{thou(anchor["equity"])}</td></tr>
<tr><th scope="row">Present value of the forecast</th><td class="n">{thou(anchor["pv_forecast"])}</td></tr>
<tr><th scope="row">Present value of the terminal value</th><td class="n">{thou(anchor["pv_terminal"])}</td></tr>
<tr><th scope="row">Sum of those present values</th><td class="n">{thou(anchor["ev_parts"])}</td></tr>
<tr><th scope="row">Residual against enterprise value</th><td class="n">{thou(anchor["ev_residual"])}</td></tr>
<tr><th scope="row">Per share from the rounded equity</th><td class="n">{money(anchor["per_share_from_equity"])}</td></tr>
<tr><th scope="row">Recorded per share, capital cost allowance</th><td class="n">{money(anchor["cca_cents"])}</td></tr>
<tr><th scope="row">Per share from the rounded book-depreciation equity</th><td class="n">{money(anchor["book_from_equity"])}</td></tr>
<tr><th scope="row">Recorded per share, book depreciation</th><td class="n">{money(anchor["book_cents"])}</td></tr>
<tr><th scope="row">Shares</th><td class="n">{thou(shares)}</td></tr>
<tr><th scope="row">Terminal share of enterprise value</th><td class="n">{esc(anchor["tv_share"])}%</td></tr>
</tbody></table>'''


def because(model, pre):
    p = pre["programme"]
    g = pre["growth_over_share"]
    exp = model["anchors"]["expansion"]
    maint = model["anchors"]["maintenance"]
    n = model["nearest_g"]
    return {
        "programme": (f"The published gap is {money(p['diagonal'])}. Holding terminal growth at 2%, "
                      f"the growth share from 0% to {n}% moves the estimate by {money(p['share2'])}. "
                      f"At 3% the same move is {money(p['share3'])}. Neither equals the published gap."),
        "price_above": (f"The close of {money(model['price_cents'])} against {money(maint['cca_cents'])} "
                        f"and {money(exp['cca_cents'])} sits {pre['price_above']['relation']}."),
        "shield": (f"The larger published tax-shield gap is {money(pre['shield']['shield_gap'])} a share. "
                   f"The published gap is {money(pre['shield']['diagonal'])}."),
        "owned_only": (f"Owned net book value minus the temporary difference is {thou(model['tax']['owned_only'])} "
                       "thousand dollars. The module rejects that reading, because a negative undepreciated capital cost cannot persist under the rule it cites. This desk does not re-read the statute. "
                       f"Including right-of-use assets gives {thou(model['tax']['with_rou'])}, which is the reading the schedule uses. "
                       "The filing does not state either figure as undepreciated capital cost."),
        "terminal": (f"The recorded terminal share of the expansion enterprise value is {exp['tv_share']}%. "
                     "Half would be 50%."),
        "allocation": (f"The recorded spread across the three allocations is {money(model['allocation']['spread_cents'])} a share. "
                       + " ".join(f"{c['name']}: {money(c['cents'])}." for c in model["allocation"]["cases"])),
        "growth_over_share": (f"At a {n}% growth share, switching terminal growth from 2% to 3% moves the estimate by {money(g['growth'])}. "
                              f"The growth share from 0% to {n}% moves it by {money(g['share2'])} at 2% and by {money(g['share3'])} at 3%."),
    }


CLAIMS = [
    ("programme", "The ${gap} gap is the capital programme alone."),
    ("price_above", "The close sits above both published readings."),
    ("shield", "The tax shield is what separates the two published readings."),
    ("owned_only", "The deferred tax liability can be read as owned property alone."),
    ("terminal", "Terminal value is at most half of the expansion enterprise value."),
    ("allocation", "Reallocating the temporary difference moves the expansion reading by a dollar or more."),
    ("growth_over_share", "Switching terminal growth at the nearest lattice step moves the estimate by more than moving the growth share from 0% to that step, at either growth rate."),
]


def render(model):
    exp = model["anchors"]["expansion"]
    maint = model["anchors"]["maintenance"]
    pre = presets(model)
    th = theorem(model)
    n = model["nearest_g"]
    default_a = {"g": "exact", "growth": 3, "shield": "cca"}
    default_b = {"g": 0, "growth": 2, "shield": "cca"}
    br = bridge(model, default_a, default_b)
    if not br["ties"]:
        raise SystemExit("default bridge does not tie")
    spec = {"pick": "growth", "shareFrom": 0, "shareTo": n, "shareGrowth": 2, "shareShield": "cca",
            "growthAt": n, "growthShield": "cca", "shieldAt": n, "shieldGrowth": 3}
    below = exp["cca_cents"] - model["price_cents"]
    above = model["price_cents"] - maint["cca_cents"]
    relation = price_relation(model["price_cents"], exp["cca_cents"], maint["cca_cents"])
    gap = exp["cca_cents"] - maint["cca_cents"]
    holds_n = sum(1 for k in pre if pre[k]["holds"])
    explanations = because(model, pre)
    claim_html = []
    for key, title in CLAIMS:
        title = title.replace("${gap}", money(gap))
        ans = "yes" if pre[key]["holds"] else "no"
        word = "Holds" if pre[key]["holds"] else "Does not hold"
        claim_html.append(
            f"<li><h3>{esc(title)}</h3>"
            f"<p class=\"verdict {ans}\" data-holds=\"{key}\" data-answer=\"{ans}\">{word}</p>"
            f"<p class=\"because\">{esc(explanations[key])}</p></li>")
    lattice_rows = []
    for g, row in enumerate(model["lattice"]):
        cls = " class=\"mark\"" if g in (0, n, 100) else ""
        cells = "".join(f"<td class=\"n\">{money(c)}</td>" for c in row)
        lattice_rows.append(f"<tr{cls}><th scope=\"row\">{g}%</th>{cells}</tr>")
    share_step = br["share_first"][0]["cents"]
    share_other = br["growth_first"][1]["cents"]
    inputs = model["inputs"]
    bound = (f"On all {len(model['lattice']) * 4} recorded figures, every series rises with the growth share. "
             f"The smallest switch from 2% to 3% terminal growth is "
             f"<data id=\"bound-min-growth\" value=\"{th['min_growth_cents']}\">{money(th['min_growth_cents'])}</data>, "
             f"at a {th['min_growth_g']}% growth share on {shield_name(th['min_growth_shield'])}. "
             f"The largest growth-share move is "
             f"<data id=\"bound-max-share\" value=\"{th['max_share_cents']}\">{money(th['max_share_cents'])}</data>, "
             f"from {th['max_share_from']}% to {th['max_share_to']}%, {SERIES[th['max_share_series']]}. "
             f"The largest tax-shield switch is "
             f"<data id=\"bound-max-shield\" value=\"{th['max_shield_cents']}\">{money(th['max_shield_cents'])}</data>, "
             f"at a {th['max_shield_g']}% growth share and {th['max_shield_growth']}% terminal growth. "
             + ("Every terminal-growth switch on this lattice is larger than every growth-share move."
                if th["monotonic"] and th["growth_beats_share"] else
                "The ranking of those three bounds is printed from the lattice."))
    g0 = br["share_first"][0]["from"]["growth"]
    g1 = br["growth_first"][1]["from"]["growth"]
    note = (f"The growth-share step is {signed(share_step)} when terminal growth is held at {g0}%, "
            f"and {signed(share_other)} when it is held at {g1}%. The same move in the capital programme "
            "is a different amount once the growth rate changes.")
    payload = json.dumps(model, separators=(",", ":"), sort_keys=True).replace("<", "\\u003c")
    checks = f"{holds_n} of {len(CLAIMS)} hold"
    return f'''<!DOCTYPE html>
<html lang="en-CA">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>The Desk, Dollarama</title>
<meta name="description" content="A desk for the Dollarama valuation. Live readings over the recorded lattice, with the derivation of every figure.">
<link rel="icon" href="../../apple-touch-icon.png">
<link rel="preload" href="../../InterVariable-sub.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="desk.css">
<script>
/* Theme before first paint. Obsidian unless this browser has stored the word light. */
(function(){{var t=null;try{{t=localStorage.getItem("theme");}}catch(e){{}}
document.documentElement.setAttribute("data-theme",t==="light"?"light":"dark");}})();
</script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="top"><div class="shell top-row">
  <a class="brand" href="../../index.html">The Desk<small>Dollarama Inc. · {esc(model["fiscal"])}</small></a>
  <div class="top-links">
    <a href="../../canadian-dcf-cca.html">The paper</a>
    <a href="../../canadian-dcf-cca.html#levers">The lattice on the paper</a>
    <div class="themesel" id="themesel" role="group" aria-label="Theme">
      <button type="button" data-pick="dark" aria-pressed="false">Obsidian</button>
      <button type="button" data-pick="light" aria-pressed="false">Archival light</button>
    </div>
  </div>
</div></header>
<main id="main" class="shell">
<p id="lattice-check" class="check" hidden></p>
<h1>Is growth worth {money(gap)}?</h1>
<p class="lede">The two published readings differ by {money(gap)} a share, and they change two things at once. The expansion reading treats the fiscal 2026 capital programme as growth, at {esc(exp["g_label"])}% of spending, and fades toward 3% terminal growth. The maintenance reading treats that programme as replacement and fades toward 2%. The {money(gap)} is the diagonal. It is not the effect of either lever on its own.</p>
<div class="pair" aria-label="Published readings">
  <div class="cell"><p class="who">Published expansion</p>
    <button type="button" class="figure" data-tape="expansion" aria-pressed="true"><data value="{exp["cca_cents"]}">{money(exp["cca_cents"])}</data></button>
    <p class="sub">Capital cost allowance, {esc(exp["g_label"])}% growth share, 3% terminal growth. Book depreciation is {money(exp["book_cents"])}. The shield gap is {money(exp["gap_cents"])}.</p></div>
  <div class="cell"><p class="who">Published maintenance</p>
    <button type="button" class="figure" data-tape="maintenance"><data value="{maint["cca_cents"]}">{money(maint["cca_cents"])}</data></button>
    <p class="sub">Capital cost allowance, 0% growth share, 2% terminal growth. Book depreciation is {money(maint["book_cents"])}. The shield gap is {money(maint["gap_cents"])}.</p></div>
</div>
<p class="relation">The close of {money(model["price_cents"])} sits {esc(relation)}: {money(below)} below the expansion reading and {money(above)} above the maintenance reading. These three sentences do not move when the controls do.</p>
<ul class="finding">
  <li>Holding terminal growth at 2%, the growth share from 0% to {n}% changes the estimate by {money(pre["programme"]["share2"])}.</li>
  <li>Holding terminal growth at 3%, the same move changes the estimate by {money(pre["programme"]["share3"])}.</li>
  <li>Holding the growth share at {n}%, switching terminal growth from 2% to 3% changes the estimate by {money(pre["growth_over_share"]["growth"])}.</li>
  <li>{bound}</li>
</ul>

<div class="instrument">
  <div class="controls">
    <p class="kicker">Readings you set</p>
    <noscript><p>With scripts off, these controls do not recalculate. The published reading, the seven tests, the audit and the full lattice are on this page as ordinary text.</p></noscript>
    <fieldset>
      <legend>Reading A</legend>
      <label class="slab" for="a-g">Growth share of the capital programme</label>
      <input id="a-g" type="range" min="0" max="100" step="1" value="{n}" aria-describedby="a-gout">
      <output id="a-gout" for="a-g">{esc(exp["g_label"])}%, the published expansion case</output>
      <div class="scale"><span>0% replacement</span><span>100% growth</span></div>
      <button type="button" class="exact" id="a-exact" aria-pressed="true">Published expansion case, {esc(model["exact_g"])}%</button>
      <div class="choices" role="radiogroup" aria-label="Terminal growth, reading A">
        <label><input type="radio" name="a-growth" value="2"> 2% terminal growth</label>
        <label><input type="radio" name="a-growth" value="3" checked> 3% terminal growth</label>
      </div>
      <div class="choices" role="radiogroup" aria-label="Tax shield, reading A">
        <label><input type="radio" name="a-shield" value="cca" checked> Capital cost allowance</label>
        <label><input type="radio" name="a-shield" value="book"> Book depreciation</label>
      </div>
    </fieldset>
    <fieldset>
      <legend>Reading B</legend>
      <label class="slab" for="b-g">Growth share of the capital programme</label>
      <input id="b-g" type="range" min="0" max="100" step="1" value="0" aria-describedby="b-gout">
      <output id="b-gout" for="b-g">0%</output>
      <div class="scale"><span>0% replacement</span><span>100% growth</span></div>
      <button type="button" class="exact" id="b-exact" aria-pressed="false">Published expansion case, {esc(model["exact_g"])}%</button>
      <div class="choices" role="radiogroup" aria-label="Terminal growth, reading B">
        <label><input type="radio" name="b-growth" value="2" checked> 2% terminal growth</label>
        <label><input type="radio" name="b-growth" value="3"> 3% terminal growth</label>
      </div>
      <div class="choices" role="radiogroup" aria-label="Tax shield, reading B">
        <label><input type="radio" name="b-shield" value="cca" checked> Capital cost allowance</label>
        <label><input type="radio" name="b-shield" value="book"> Book depreciation</label>
      </div>
    </fieldset>
    <button type="button" class="reset" id="reset">Reset to the published pair</button>
    <p class="note">The published expansion case is {esc(model["exact_g"])}%, between lattice steps. The {n}% step is a different number. Choosing 2% terminal growth leaves the published case, because that case was computed only at 3%.</p>
  </div>
  <div class="reading">
    <div class="live-head"><h2>The two readings</h2></div>
    <div class="pair">
      <div class="cell"><p class="who">Reading A</p>
        <button type="button" class="figure" data-tape="a"><data id="a-value" value="{exp["cca_cents"]}">{money(exp["cca_cents"])}</data></button>
        <p class="sub" id="a-note">Published expansion case, {esc(model["exact_g"])}% growth share, 3% terminal growth, capital cost allowance.</p></div>
      <div class="cell"><p class="who">Reading B</p>
        <button type="button" class="figure" data-tape="b"><data id="b-value" value="{maint["cca_cents"]}">{money(maint["cca_cents"])}</data></button>
        <p class="sub" id="b-note">0% growth share, 2% terminal growth, capital cost allowance. Lattice field low.</p></div>
    </div>
    <p class="relation" id="relation">The close of {money(model["price_cents"])} sits {esc(relation)}.</p>
    <p class="kicker">Difference, reading A minus reading B</p>
    <button type="button" class="figure" data-tape="gap"><data id="gap-value" class="num" value="{gap}">{signed(gap)}</data></button>
    <p class="kicker">Order: growth share, then terminal growth, then tax shield</p>
    <ol class="bridge" id="bridge">
{bridge_items(model, br, True)}
    </ol>
    <p class="note" id="bridge-tie">The first order, including any published-case adjustment, sums to {signed(br["difference"])}, which is reading A minus reading B.</p>
    <p class="note" id="bridge-note">{esc(note)}</p>
    <p class="kicker">The other order: terminal growth, then growth share, then tax shield</p>
    <ol class="bridge" id="bridge-other">
{other_items(br)}
    </ol>
    <div class="chart-wrap">
      {chart_svg(model)}
      <ul class="legend">
        <li><span class="sw"></span>3%, capital cost allowance</li>
        <li><span class="sw d3"></span>3%, book depreciation</li>
        <li><span class="sw s2"></span>2%, capital cost allowance</li>
        <li><span class="sw s2d"></span>2%, book depreciation</li>
        <li><span class="sw px"></span>Close, {money(model["price_cents"])}</li>
      </ul>
    </div>
  </div>
</div>

<section class="challenge" aria-labelledby="ch-h">
  <h2 id="ch-h">Challenge the conclusion</h2>
  <p class="lede">{checks}. Each test uses the recorded cells named in it. Changing the readings above does not rewrite these seven. The form under them is where a different comparison is tried.</p>
  <ol class="claims">
{"".join(claim_html)}
  </ol>
  <div class="tester">
    <p class="lead">Set three moves. Claim which one is largest in absolute value. The desk computes all three from the lattice and says whether the claim holds.</p>
    <div class="grid3">
      <fieldset>
        <legend>Growth share</legend>
        <label><input type="radio" name="pick" value="share"> This move is the largest</label>
        <label class="slab" for="share-from">From</label>
        <input class="num-in" id="share-from" type="number" min="0" max="100" step="1" value="0" inputmode="numeric">
        <label class="slab" for="share-to">To</label>
        <input class="num-in" id="share-to" type="number" min="0" max="100" step="1" value="{n}" inputmode="numeric">
        <label class="slab" for="share-growth">Terminal growth held at</label>
        <select class="num-in" id="share-growth"><option value="2" selected>2%</option><option value="3">3%</option></select>
        <label class="slab" for="share-shield">Shield held on</label>
        <select class="num-in" id="share-shield"><option value="cca" selected>Capital cost allowance</option><option value="book">Book depreciation</option></select>
      </fieldset>
      <fieldset>
        <legend>Terminal growth</legend>
        <label><input type="radio" name="pick" value="growth" checked> This move is the largest</label>
        <label class="slab" for="growth-at">Growth share held at</label>
        <input class="num-in" id="growth-at" type="number" min="0" max="100" step="1" value="{n}" inputmode="numeric">
        <label class="slab" for="growth-shield">Shield held on</label>
        <select class="num-in" id="growth-shield"><option value="cca" selected>Capital cost allowance</option><option value="book">Book depreciation</option></select>
      </fieldset>
      <fieldset>
        <legend>Tax shield</legend>
        <label><input type="radio" name="pick" value="shield"> This move is the largest</label>
        <label class="slab" for="shield-at">Growth share held at</label>
        <input class="num-in" id="shield-at" type="number" min="0" max="100" step="1" value="{n}" inputmode="numeric">
        <label class="slab" for="shield-growth">Terminal growth held at</label>
        <select class="num-in" id="shield-growth"><option value="2">2%</option><option value="3" selected>3%</option></select>
      </fieldset>
    </div>
    <p class="result" id="tester-result" role="status">{esc(claim_sentence(model, spec, th))}</p>
  </div>
</section>

<section class="audit" aria-labelledby="au-h">
  <h2 id="au-h">Audit</h2>
  <div id="tape" tabindex="-1">
    <p>The published expansion reading is {money(exp["cca_cents"])} a share on capital cost allowance. Equity of {thou(exp["equity"])} thousand dollars equals enterprise value {thou(exp["ev"])} plus non-operating assets {thou(exp["non_operating"])} minus borrowings {thou(exp["borrowings"])}. Select any figure to replace this paragraph with its own derivation. With scripts off, the tables below are the derivation.</p>
  </div>
  <p>Figures are thousand Canadian dollars, the unit of the filing, except the per-share line, which is dollars. Per share is the rounded equity times 1,000, divided by {thou(model["shares"])} shares. Repeating that division on the rounded equity reproduces the recorded per-share figure for both readings and both shields.</p>
  <div class="two">
    {equity_table(exp, model["shares"])}
    {equity_table(maint, model["shares"])}
  </div>
  <p>For the expansion reading the two present values sum to the recorded enterprise value. For the maintenance reading they sum to {thou(maint["ev_parts"])}, which is {thou(maint["ev_residual"])} above the recorded enterprise value of {thou(maint["ev"])}. The equity bridge uses the recorded enterprise value, and that sum ties. The desk does not adjust either figure to force a match.</p>
  <details>
    <summary>Forecast years, and where rounding leaves a residual of 1</summary>
    {fcff_table(exp)}
    {fcff_table(maint)}
    {class_table(exp)}
    {class_table(maint)}
    <p class="note">A residual of 1, or of -1, is the recorded total against the sum of parts that were each rounded before they were stored. It is not a missing cash flow.</p>
  </details>
  <details>
    <summary>The tax base, which the filing does not state</summary>
    <p>Deferred tax liability on property {thou(model["tax"]["dtl"])}, divided by the statutory rate {esc(model["tax"]["rate"])}%, is {esc(model["tax"]["unrounded"])}. The module rounds that to a temporary difference of {thou(model["tax"]["td"])}. Owned net book value {thou(model["tax"]["nbv"])} minus that difference is {thou(model["tax"]["owned_only"])}. {"That subtraction ties to the recorded owned-only reading." if model["tax"]["owned_ties"] else "That subtraction does not tie to the recorded owned-only reading."} Adding right-of-use assets of {thou(model["tax"]["rou"])} gives {thou(model["tax"]["with_rou"])}. {"That sum ties to the recorded reading." if model["tax"]["with_ties"] else "That sum does not tie."} Rates and first-year rules are taken from the module's recorded source: {esc(inputs["law"])}.</p>
    <p><button type="button" data-tape="tax">Put this in the tape</button></p>
  </details>
  <details>
    <summary>The test against the tax the issuer disclosed</summary>
    <p>{esc(model["validation"]["what"])} Modelled current tax {thou(model["validation"]["modelled"])}. Disclosed current tax {thou(model["validation"]["disclosed"])} less the Pillar Two top-up {thou(model["validation"]["pillar"])} is {thou(model["validation"]["base"])}. {"Those two subtractions tie." if model["validation"]["base_ties"] and model["validation"]["diff_ties"] else "A subtraction does not tie."} The recorded difference is {thou(model["validation"]["difference"])}. The recorded percent is {esc(model["validation"]["percent"])}%. Dividing the recorded difference by the recorded Canadian base gives {esc(model["validation"]["percent_from_rounded"])}%. The percent was struck before the dollar figures were rounded, which is why the two percents are not the same figure.</p>
    <p><a href="../../canadian-dcf-cca.html#s-06-the-test">The same test on the paper</a>. <button type="button" data-tape="validation">Put this in the tape</button></p>
  </details>
  <details>
    <summary>Allocation of the temporary difference</summary>
    <p>{esc(model["allocation"]["what"])}</p>
    <table><thead><tr><th>Allocation</th><th class="n">Per share</th></tr></thead><tbody>
{"".join(f"<tr><td>{esc(c['name'])}</td><td class='n'>{money(c['cents'])}</td></tr>" for c in model["allocation"]["cases"])}
    <tr><td>Spread, highest minus lowest</td><td class="n">{money(model["allocation"]["spread_cents"])}</td></tr>
    </tbody></table>
    <p><button type="button" data-tape="allocation">Put this in the tape</button></p>
  </details>
  <details class="lattice">
    <summary>All 404 recorded per-share figures</summary>
    <div class="scroll"><table>
      <caption>Dollars a share. Rows 0%, {n}% and 100% are marked. The published expansion case is not a row.</caption>
      <thead><tr><th>Growth share</th><th class="n">3% CCA</th><th class="n">3% book</th><th class="n">2% CCA</th><th class="n">2% book</th></tr></thead>
      <tbody>
{chr(10).join(lattice_rows)}
      </tbody>
    </table></div>
  </details>
</section>

<section class="limits" aria-labelledby="lim-h">
  <h2 id="lim-h">What this desk will not invent</h2>
  <p>The lattice is one discount rate. Weighted average cost of capital {esc(inputs["wacc"])} percent, from a cost of equity of {esc(inputs["ke"])} percent and a cost of debt of {esc(inputs["kd"])} percent, weighted {esc(inputs["weight_equity"])} percent equity and {esc(inputs["weight_debt"])} percent debt, after tax at {esc(inputs["tax_rate"])} percent. The module records what would match the close, and does not record a second lattice:</p>
  <ul class="finding">
{"".join(f"<li>{esc(r['anchor'])}: an implied discount rate of {esc(r['implied_wacc'])} percent against the declared {esc(r['declared_wacc'])} percent, or terminal growth of {esc(r['implied_growth'])} percent against the declared {esc(r['declared_growth'])} percent.</li>" for r in model["reverse"])}
  </ul>
  <p>The risk-free rate is {esc(inputs["risk_free"])} percent. {esc(inputs["risk_free_source"])} {esc(inputs["risk_free_caveat"])}</p>
  <p>The equity risk premium is {esc(inputs["erp"])} percent. {esc(inputs["erp_source"])} The module's caveat: "{esc(inputs["erp_caveat"])}"</p>
  <p>Beta is {esc(inputs["beta"])}, recorded from {esc(inputs["beta_low"])} to {esc(inputs["beta_high"])} at the 95 percent interval. {esc(inputs["beta_source"])} The module's caveat: "{esc(inputs["beta_caveat"])}" At the low end of the interval the recorded cost of equity is {esc(inputs["ke_low"])} percent, and at the high end {esc(inputs["ke_high"])} percent. No per-share value at either end is in the output, so none is shown here.</p>
  <p>Class 13 is written off over {inputs["class13_years"]} years. The module's caveat says: "{esc(inputs["class13_caveat"])}" This output file does not contain a 5-year case or a 10-year case, so this desk does not show that sensitivity.</p>
  <p>A reading that ranks terminal growth above the capital programme is a reading at this one discount rate. The terminal share of the expansion enterprise value is {esc(exp["tv_share"])} percent, so a different discount rate would move the answer by more than any lever this lattice contains. The desk stops where the record stops.</p>
</section>
</main>
<footer class="colophon"><div class="shell">
  <p>Generated by <a href="../../build/workstation.py">build/workstation.py</a> from <a href="../../content/valuation-output.json">content/valuation-output.json</a>, which <a href="../../build/valuation.py">build/valuation.py</a> computes from the fiscal 2026 financial statements as transcribed in the repository and from the assumptions that module names. No figure on this page was typed in. The desk does not recompute the cash flows, and it does not describe the model as handwritten. <a href="../../canadian-dcf-cca.html">The paper</a> is the long form.</p>
  <p>Arrow keys move a focused slider by one point. Enter activates a button. The theme control is the two buttons in the header. A copied address keeps the readings, the claim and which figure is open.</p>
</div></footer>
<p id="status" class="visually-hidden" role="status"></p>
<script type="application/json" id="desk-model">{payload}</script>
<script src="engine.js"></script>
<script src="desk.js"></script>
</body>
</html>
'''


def emit():
    raw = load()
    model = build_model(raw)
    os.makedirs(OUT_DIR, exist_ok=True)
    html = render(model)
    if "\u2014" in html or "\u2013" in html:
        raise SystemExit("an em dash or an en dash reached the page")
    blob = json.dumps(model, indent=2, sort_keys=True) + "\n"
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        f.write(blob)
    with open(OUT_HTML, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"wrote {os.path.relpath(OUT_HTML, ROOT)} and {os.path.relpath(OUT_JSON, ROOT)}")
    print(f"lattice {len(model['lattice']) * 4} cells, expansion {money(model['anchors']['expansion']['cca_cents'])}, "
          f"maintenance {money(model['anchors']['maintenance']['cca_cents'])}")
    return model


if __name__ == "__main__":
    emit()
