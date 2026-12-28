# -*- coding: utf-8 -*-
"""The Dollarama desk: which assumption moves the valuation, read off its own record.

Writes dollarama-desk.html from content/valuation-output.json and the
audited filing figures in content/valuation-inputs.json. The recorded
surfaces (the lattice of four series over every whole growth share of
capital spending, the grid of terminal growth against growth share, the
allocation bounds, the two readings and the close) are copied as integer
cents, and every figure the page prints is a difference, a bound or a cell
of those cents, a percentage the record states, or a figure this module
computes from the filing or from a modelled re-run of build/valuation.py.

The FP&A layer is computed here: year-on-year actuals from the two filed
years, store economics from store counts recorded in the filing harvest,
the valuation's own forecast years laid out as a modelled plan (never as a
company budget), and values at the beta interval's discount rates by
re-running the valuation engine. Modelled figures are labelled as modelled.

The page carries a small engine (ENGINE below) that the browser runs for
the scenario control. Check 46 in build/build_site.py reads the engine and
the model back out of the finished page, runs the engine under node, and
requires every figure it returns to equal parity() here; requires the
bridge this module derives from the lattice to equal the bridge that
build/valuation.py recorded on its own; requires every dollar figure the
desk shares with canadian-dcf-cca.html to be printed there too; and
requires the numerals on the page to be exactly a fresh render's.

First drafted on claude/fpa-door-on-main (PR 37), itself rebuilt from Grok's
study on grok/explore-workstation (PR 29). Rebuilt here on the corrected
record: the answer comes first, as a tornado of the recorded drivers, then
the bridge, then what the record cannot show.

Run:  python3 build/desk.py        (after build/valuation.py, if it moved)
"""
import html as H
import json, os, re, sys
import opened
from decimal import Decimal, ROUND_HALF_UP

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "content", "valuation-output.json")
INP = os.path.join(ROOT, "content", "valuation-inputs.json")
OUT = os.path.join(ROOT, "dollarama-desk.html")
WORKBOOK = "dollarama-model.xlsx"
SIBLING = "canadian-dcf-cca.html"
FIELDS = ("high", "high_book", "low", "low_book")      # 3% CCA, 3% book, 2% CCA, 2% book
# the cells of the workbook the page tells a reader to change; check 46
# holds that the workbook still labels them so
WORKBOOK_LABELS = ("Terminal growth, expansion reading", "Terminal growth, maintenance reading",
                   "Growth share of capital spending, maintenance reading")


def load():
    with open(SRC, encoding="utf-8") as fh:
        return json.load(fh, parse_float=Decimal)


def cents(d):
    return int(Decimal(d).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) * 100)


def hundredths(d):
    return None if d is None else cents(d)


def two(d):
    """A rate the record states to four places, printed to two."""
    return format(Decimal(d).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), "f")


def model(raw=None):
    """The record the page and its engine read. Integer cents throughout."""
    raw = raw or load()
    rows = raw["lattice"]["rows"]
    lattice = []
    for i, row in enumerate(rows):
        if int(row["g"]) != i:
            raise SystemExit("desk: lattice row %d is labelled %s" % (i, row["g"]))
        lattice.append([cents(row[k]) for k in FIELDS])
    by = {a["anchor"]: a for a in raw["anchors"]}
    exp, mnt = by["Expansion reading"], by["Maintenance reading"]
    exact = Decimal(raw["expansion_growth_capex_share"])
    br = raw["bridge"]
    step = int(br["corner_growth_share_percent"])
    if step != int(exact.quantize(Decimal("1"), rounding=ROUND_HALF_UP)):
        raise SystemExit("desk: the recorded bridge turns at %d%%, not at the published share's nearest step" % step)
    gr = raw["grid"]
    cases = raw["allocation_sensitivity"]["cases"]
    rev = {r["anchor"]: r for r in raw["reverse"]}
    coc = raw["cost_of_capital"]
    m = {
        "lattice": lattice,
        "step": step,
        "exact": two(exact),
        "price": cents(coc["share_price"]),
        "wacc": two(coc["wacc"]),
        "expansion": {"cca": cents(exp["value_per_share"]),
                      "book": cents(exp["value_per_share_on_book_depreciation"]),
                      "share": int(Decimal(exp["growth_capex_share"]).quantize(Decimal("1"), rounding=ROUND_HALF_UP)),
                      "growth": int(exp["terminal"]["growth"]),
                      "implied_wacc": two(rev["Expansion reading"]["implied_wacc"])},
        "maintenance": {"cca": cents(mnt["value_per_share"]),
                        "book": cents(mnt["value_per_share_on_book_depreciation"]),
                        "share": int(Decimal(mnt["growth_capex_share"])),
                        "growth": int(mnt["terminal"]["growth"]),
                        "implied_wacc": two(rev["Maintenance reading"]["implied_wacc"])},
        "grid": {"tg": [int(x) for x in gr["terminal_growth_tenths_of_a_percent"]],
                 "share": [int(x) for x in gr["growth_capex_share_percent"]],
                 "rows": [[cents(v) for v in r] for r in gr["rows"]],
                 "cross": [hundredths(x) for x in gr["price_crossing_growth_share_percent"]]},
        "path": {"share": int(raw["path"]["growth_capex_share_percent"]),
                 "values": [cents(v) for v in raw["path"]["value_per_share"]]},
        "alloc": sorted(cents(c["value_per_share"]) for c in cases.values()),
        "beta": {"low": two(coc["beta_regression"]["low"]), "high": two(coc["beta_regression"]["high"]),
                 "coe_low": two(coc["cost_of_equity_at_beta_low"]),
                 "coe_high": two(coc["cost_of_equity_at_beta_high"])},
    }
    m["alloc"] = [m["alloc"][0], m["alloc"][-1]]
    fy = re.search(r"\(fiscal (\d{4})\)", raw["base_year"]["fiscal_year"])
    if not fy:
        raise SystemExit("desk: the record does not name its fiscal year")
    m["fiscal"] = int(fy.group(1))
    # the readings, the grid and the lattice are one surface seen three ways:
    # refuse a record in which they no longer meet
    g = m["grid"]
    if (m["maintenance"]["share"], m["maintenance"]["growth"]) != (0, 2) or lattice[0][2] != m["maintenance"]["cca"]:
        raise SystemExit("desk: the maintenance reading is not lattice row 0 at 2% terminal growth")
    if m["expansion"]["growth"] != 3 or m["expansion"]["share"] != step:
        raise SystemExit("desk: the expansion reading is not at 3% terminal growth on its nearest step")
    if g["tg"][0] != 10 * m["maintenance"]["growth"] or g["tg"][-1] != 10 * m["expansion"]["growth"]:
        raise SystemExit("desk: the grid does not run from one reading's terminal growth to the other's")
    if g["rows"][0][0] != m["maintenance"]["cca"]:
        raise SystemExit("desk: the grid's first cell is not the maintenance reading")
    for j, s in enumerate(g["share"]):
        if s <= len(lattice) - 1 and (g["rows"][0][j], g["rows"][-1][j]) != (lattice[s][2], lattice[s][0]):
            raise SystemExit("desk: the grid and the lattice disagree at a %d%% growth share" % s)
    if m["path"]["share"] != step or len(m["path"]["values"]) != len(g["tg"]) \
            or (m["path"]["values"][0], m["path"]["values"][-1]) != (lattice[step][2], lattice[step][0]):
        raise SystemExit("desk: the recorded path does not run along the published share's nearest step")
    if any(b - a != 1 for a, b in zip(g["tg"], g["tg"][1:])):
        raise SystemExit("desk: the grid's terminal growth does not step by a tenth of a point")
    if len({b - a for a, b in zip(g["share"], g["share"][1:])}) != 1:
        raise SystemExit("desk: the grid's growth share does not step evenly")
    seen = False
    for c in g["cross"]:
        if c is None and seen:
            raise SystemExit("desk: the close is crossed at a lower terminal growth and not at a higher one")
        seen = seen or c is not None
    if not seen or g["cross"][0] is not None:
        raise SystemExit("desk: the page is written for a close that some, not all, terminal growth rates reach")
    if not (m["alloc"][0] <= m["expansion"]["cca"] <= m["alloc"][1]):
        raise SystemExit("desk: the published reading lies outside the allocation bounds")
    return m


def load_inputs():
    with open(INP, encoding="utf-8") as fh:
        return json.load(fh)


def recorded_bridge(raw=None):
    """The bridge as build/valuation.py recorded it, in cents: the desk
    derives its own from the lattice, and check 46 holds the two equal."""
    b = (raw or load())["bridge"]
    return {"from": cents(b["from_value"]), "to": cents(b["to_value"]), "gap": cents(b["gap"]),
            "share2": cents(b["growth_share_first"]["growth_share"]),
            "growthN": cents(b["growth_share_first"]["terminal_growth"]),
            "growth0": cents(b["terminal_growth_first"]["terminal_growth"]),
            "share3": cents(b["terminal_growth_first"]["growth_share"]),
            "share_avg": cents(b["growth_share_average"]),
            "growth_avg": cents(b["terminal_growth_average"]),
            "adj": cents(b["adjustment"])}


# ----------------------------------------------------------- FP&A layer --
# Actuals come from the harvested filing. The plan is the valuation's own
# forecast, labelled modelled. Discount-rate values are a re-run of that
# engine, not a typed sensitivity.

def _k(n):
    n = int(n)
    return ("\u2212" if n < 0 else "") + format(abs(n), ",")


def _pct_pts(num, den, places=1):
    if not den:
        raise SystemExit("desk: a margin has a zero denominator")
    q = Decimal(num) / Decimal(den) * Decimal(100)
    fmt = Decimal("0.1") if places == 1 else Decimal("0.01")
    return format(q.quantize(fmt, rounding=ROUND_HALF_UP), "f")


def _chg(cur, prior):
    return int(cur) - int(prior)


def _chg_pct(cur, prior, places=1):
    if not prior:
        raise SystemExit("desk: a year-on-year rate has a zero base")
    return _pct_pts(_chg(cur, prior), prior, places)


def _stores(inp):
    comment = inp["leases_note"]["right_of_use_assets_net_book_value"]["comment"]
    m = re.search(
        r"owned four stores.*?leased ([\d,]+) stores.*?Canada plus ([\d,]+) stores",
        comment)
    if not m:
        raise SystemExit("desk: the filing harvest no longer records the store counts")
    leased_ca = int(m.group(1).replace(",", ""))
    au = int(m.group(2).replace(",", ""))
    owned = 4
    if "owned four stores" not in comment:
        raise SystemExit("desk: the owned-store count is no longer the recorded four")
    return {"owned": owned, "leased_ca": leased_ca, "canada": owned + leased_ca, "australia": au}


def _pair(leaf):
    return int(leaf["current"]), int(leaf["prior"])


def fpa_actuals(inp=None, raw=None):
    inp = inp or load_inputs()
    raw = raw or load()
    IS, CF, BS = inp["income_statement"], inp["cash_flow"], inp["balance_sheet"]
    nop = inp["non_operating_and_working_capital"]
    weeks, prior_weeks = int(raw["base_year"]["weeks"]), int(raw["base_year"]["prior_weeks"])
    sales_c, sales_p = _pair(IS["revenue"])
    gp_c, gp_p = _pair(IS["gross_profit"])
    cogs_c, cogs_p = _pair(IS["cost_of_sales"])
    sga_c, sga_p = _pair(IS["sg_and_a"])
    ebit_c, ebit_p = _pair(IS["operating_income_ebit"])
    ni_c, ni_p = _pair(IS["net_earnings"])
    cfo_c, cfo_p = _pair(CF["cash_from_operating_activities"])
    capex_c, capex_p = _pair(CF["additions_to_property_plant_and_equipment"])
    inv_c, inv_p = _pair(nop["inventories"])
    # capex is stored negative, as the cash flow statement prints it
    fcf_c, fcf_p = cfo_c + capex_c, cfo_p + capex_p
    rows = []
    for name, cur, prior, kind in (
        ("Sales", sales_c, sales_p, "flow"),
        ("Cost of sales", cogs_c, cogs_p, "flow"),
        ("Gross profit", gp_c, gp_p, "flow"),
        ("SG&A and store operating expenses", sga_c, sga_p, "flow"),
        ("Operating income", ebit_c, ebit_p, "flow"),
        ("Net earnings", ni_c, ni_p, "flow"),
        ("Cash from operating activities", cfo_c, cfo_p, "flow"),
        ("Additions to property, plant and equipment", capex_c, capex_p, "flow"),
        ("Cash from operations after those additions", fcf_c, fcf_p, "flow"),
        ("Inventories", inv_c, inv_p, "stock"),
    ):
        rec = {"name": name, "cur": cur, "prior": prior, "chg": _chg(cur, prior),
               "chg_pct": _chg_pct(cur, prior), "kind": kind}
        if kind == "flow":
            rec["wk_cur"] = int(Decimal(cur) / Decimal(weeks))
            rec["wk_prior"] = int(Decimal(prior) / Decimal(prior_weeks))
            rec["wk_pct"] = _chg_pct(rec["wk_cur"], rec["wk_prior"])
        rows.append(rec)
    gm_c, gm_p = _pct_pts(gp_c, sales_c), _pct_pts(gp_p, sales_p)
    sga_m_c, sga_m_p = _pct_pts(sga_c, sales_c), _pct_pts(sga_p, sales_p)
    ebit_m_c, ebit_m_p = _pct_pts(ebit_c, sales_c), _pct_pts(ebit_p, sales_p)
    nwc_c = int(raw["base_year"]["net_working_capital"])
    nwc_p = int(raw["base_year"]["net_working_capital_prior"])
    return {
        "weeks": weeks, "prior_weeks": prior_weeks,
        "rows": rows,
        "gm_cur": gm_c, "gm_prior": gm_p,
        "sga_cur": sga_m_c, "sga_prior": sga_m_p,
        "ebit_cur": ebit_m_c, "ebit_prior": ebit_m_p,
        "face_growth": format(Decimal(str(raw["base_year"]["face_sales_growth"])).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP), "f"),
        "organic": format(Decimal(str(raw["base_year"]["organic_sales_growth_per_week"])).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), "f"),
        "nwc_cur": nwc_c, "nwc_prior": nwc_p, "nwc_chg": nwc_c - nwc_p,
        "inv_days_cur": int((Decimal(inv_c) / Decimal(cogs_c) * Decimal(weeks) * Decimal(7)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)),
        "inv_days_prior": int((Decimal(inv_p) / Decimal(cogs_p) * Decimal(prior_weeks) * Decimal(7)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)),
        "cfo_cover_cur": _pct_pts(cfo_c, ni_c),
        "cfo_cover_prior": _pct_pts(cfo_p, ni_p),
        "canada_sales": int(raw["base_year"]["canada_sales"]),
        "australia_sales": int(inp["segments"]["sales"]["australia"]),
        "canada_gp": int(inp["segments"]["gross_profit"]["canada"]),
        "australia_gp": int(inp["segments"]["gross_profit"]["australia"]),
        "canada_sga": int(inp["segments"]["sg_and_a"]["canada"]),
        "australia_sga": int(inp["segments"]["sg_and_a"]["australia"]),
        "canada_ebit": int(inp["segments"]["operating_income"]["canada"]),
        "australia_ebit": int(inp["segments"]["operating_income"]["australia"]),
        "canada_ni": int(inp["segments"]["net_earnings"]["canada"]),
        "australia_ni": int(inp["segments"]["net_earnings"]["australia"]),
        "sales_tie": sales_c == int(inp["segments"]["sales"]["canada"]) + int(inp["segments"]["sales"]["australia"]),
    }


def fpa_stores(inp=None, raw=None, act=None):
    inp = inp or load_inputs()
    raw = raw or load()
    act = act or fpa_actuals(inp, raw)
    st = _stores(inp)
    ca, au = st["canada"], st["australia"]
    lease_ca = int(raw["base_year"]["canada_lease_payment"])
    return {
        "owned": st["owned"], "leased_ca": st["leased_ca"], "canada": ca, "australia": au,
        "ca_sales_per": int(Decimal(act["canada_sales"]) / Decimal(ca)),
        "au_sales_per": int(Decimal(act["australia_sales"]) / Decimal(au)),
        "ca_sga_per": int(Decimal(act["canada_sga"]) / Decimal(ca)),
        "au_sga_per": int(Decimal(act["australia_sga"]) / Decimal(au)),
        "ca_lease_per": int(Decimal(lease_ca) / Decimal(ca)),
        "ca_gp_margin": _pct_pts(act["canada_gp"], act["canada_sales"]),
        "au_gp_margin": _pct_pts(act["australia_gp"], act["australia_sales"]),
        "ca_sales_share": _pct_pts(act["canada_sales"], act["canada_sales"] + act["australia_sales"]),
        "au_sales_share": _pct_pts(act["australia_sales"], act["canada_sales"] + act["australia_sales"]),
    }


def fpa_plan(raw=None):
    raw = raw or load()
    by = {a["anchor"]: a for a in raw["anchors"]}
    out = {}
    for name, key in (("Expansion reading", "expansion"), ("Maintenance reading", "maintenance")):
        a = by[name]
        years = []
        for line in a["lines"]:
            years.append({
                "fy": int(line["fiscal_year"]),
                "sales": int(line["sales"]),
                "ebitda": int(line["ebitda"]),
                "lease": int(line["lease_payments"]),
                "capex": int(line["capex"]),
                "nwc": int(line["change_in_working_capital"]),
                "tax": int(line["cash_tax"]),
                "fcf": int(line["free_cash_flow"]),
            })
        out[key] = {
            "years": years,
            "terminal_sales": int(a["terminal"]["sales"]),
            "terminal_fcf": int(a["terminal"]["free_cash_flow"]),
            "terminal_growth": a["terminal"]["growth"],
            "tv_share": format(Decimal(str(a["terminal_share_of_enterprise_value"])).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP), "f"),
        }
    base = int(raw["base_year"]["canada_sales"])
    y1 = out["expansion"]["years"][0]
    out["y1_vs_base"] = y1["sales"] - base
    out["y1_vs_base_pct"] = _chg_pct(y1["sales"], base)
    out["base_canada_sales"] = base
    return out


def _valuation_engine():
    """Rebuild the valuation's forecast inputs without writing its output."""
    sys_path = os.path.join(ROOT, "build")
    if sys_path not in sys.path:
        sys.path.insert(0, sys_path)
    import valuation as V
    d = V.load()
    tax = d["tax_note"]["statutory_rate_combined"]["current"] / 100.0
    seg = d["segments"]
    S = d["share_capital"]
    ca_sales = seg["sales"]["canada"]
    ca_da = (seg["depreciation_and_amortisation_face"]["canada"]
             + seg["depreciation_and_amortisation_in_cost_of_sales"]["canada"])
    equity_earnings = -d["income_statement"][
        "share_of_net_earnings_of_equity_accounted_investments"]["current"]
    ca_ebit = seg["operating_income"]["canada"] - equity_earnings
    ca_ebitda = ca_ebit + ca_da
    lease_paid = -d["cash_flow"]["payments_of_lease_liabilities_principal"]["current"]
    au_lease_share = (d["leases_note"]["lease_liability_additions_from_business_combination"]
                      ["current"] / float(d["leases_note"]["total_lease_liability"]["current"]))
    ca_lease_paid = lease_paid * (1.0 - au_lease_share * (28.0 / 52.0))
    nop = d["non_operating_and_working_capital"]
    nwc = ((nop["accounts_receivable"]["current"] + nop["prepaid_expenses"]["current"]
            + nop["inventories"]["current"])
           - (nop["accounts_payable_and_accrued_liabilities"]["current"]
              + nop["income_taxes_payable"]["current"]))
    rows = V.canadian_base(d)
    ucc = V.implied_ucc(d)
    V.opening_ucc(rows, ucc["current"]["owned_property_temporary_difference"])
    capex = -d["cash_flow"]["additions_to_property_plant_and_equipment"]["current"]
    note_adds = {c["name"]: c["additions"] for c in d["ppe_note"]["categories"]}
    dep_rows = [r for r in rows if r["method"] != "none"]
    dep_add = sum(note_adds[r["name"]] for r in dep_rows)
    for r in rows:
        r["addition_share"] = (note_adds[r["name"]] / float(dep_add)
                               if r["method"] != "none" else 0.0)
    ca_book_dep = sum(r["book_depreciation"] for r in rows)
    base = {
        "sales": ca_sales,
        "ebitda_margin": ca_ebitda / float(ca_sales),
        "lease_intensity": ca_lease_paid / float(ca_sales),
        "nwc_intensity": nwc / float(ca_sales),
        "book_depreciation": ca_book_dep,
        "depreciable_net_book_value": sum(r["canadian_net_book_value"]
                                          for r in rows if r["method"] != "none"),
        "book_depreciation_rate": ca_book_dep / float(sum(
            r["canadian_net_book_value"] for r in rows if r["method"] != "none")),
        "depreciable_addition_share": dep_add / float(
            sum(note_adds[r["name"]] for r in rows)),
    }
    organic = (ca_sales / float(d["issuer"]["weeks_in_fiscal_year"])) / (
        d["income_statement"]["revenue"]["prior"] / 53.0) - 1.0
    _tranches, kd = V.cost_of_debt(d)
    mb = V.market_beta()
    beta = round(mb["beta"], 4)
    rf = V.ASSUMED["risk_free_rate"]["value"]
    erp = V.ASSUMED["equity_risk_premium"]["value"]
    shares = S["shares_outstanding_period_end"]["current"]
    price = S["share_price_at_fiscal_year_end"]["current"]
    mcap = shares * price / 1000.0
    borrowings = d["debt_note"]["total_carrying_amount"]
    we = mcap / (mcap + borrowings)
    wd = borrowings / (mcap + borrowings)
    n = V.ASSUMED["forecast_years"]["value"]
    c13 = V.ASSUMED["class13_write_off_years"]["value"]
    years = [(2027 + i, 2026 + i) for i in range(n)]
    capex_intensity = capex / float(ca_sales)
    maintenance_intensity = ca_book_dep / float(ca_sales)
    capital_intensity = (sum(r["canadian_net_book_value"] for r in rows) / float(ca_sales))

    def fade(start, end):
        return [start + (end - start) * (i + 1) / float(n) for i in range(n)]

    non_op = (d["balance_sheet"]["cash_and_cash_equivalents"]["current"]
              + nop["equity_accounted_investments"]["current"]
              + nop["derivative_on_equity_accounted_investments"]["current"]
              + (seg["total_assets"]["australia"] - seg["total_liabilities"]["australia"]))
    g_exp = 1.0 - maintenance_intensity / capex_intensity

    def terminal_capex(g, tg):
        return (1.0 - g) * capex_intensity + tg * capital_intensity

    def wacc_at(b):
        ke = (rf + b * erp) / 100.0
        return we * ke + wd * kd * (1.0 - tax), ke

    def vps(g, tg, wacc, book=False):
        f = V.forecast("desk", base, years, fade(organic, tg), capex_intensity, tg,
                       terminal_capex(g, tg), [dict(r) for r in rows], c13, tax, wacc,
                       use_book_depreciation=book)
        eq = f["enterprise_value"] + non_op - borrowings
        return round(eq * 1000.0 / shares, 2)

    return {"V": V, "beta": beta, "low": mb["low"], "high": mb["high"],
            "wacc_at": wacc_at, "vps": vps, "g_exp": g_exp, "price": price,
            "rf": rf, "erp": erp}


def fpa_discount(raw=None):
    raw = raw or load()
    E = _valuation_engine()
    rec_wacc = float(raw["cost_of_capital"]["wacc"])
    mid_w, mid_ke = E["wacc_at"](E["beta"])
    if E["V"].pct(mid_w * 100) != rec_wacc:
        raise SystemExit("desk: the rebuilt discount rate is %s, the record holds %s"
                         % (E["V"].pct(mid_w * 100), rec_wacc))
    # the published readings must come back at the recorded rate
    if E["vps"](E["g_exp"], 0.030, mid_w) != float(raw["anchors"][0]["value_per_share"]):
        raise SystemExit("desk: the rebuilt expansion reading does not match the record")
    if E["vps"](0.0, 0.020, mid_w) != float(raw["anchors"][1]["value_per_share"]):
        raise SystemExit("desk: the rebuilt maintenance reading does not match the record")
    coc = raw["cost_of_capital"]
    bounds = (("low", float(coc["beta_regression"]["low"])),
              ("mid", float(coc["beta_regression"]["beta"])),
              ("high", float(coc["beta_regression"]["high"])))
    out = {"price": cents(coc["share_price"]), "rows": []}
    g_exp = E["g_exp"]
    step = int(raw["bridge"]["corner_growth_share_percent"])
    for key, beta in bounds:
        wacc, ke = E["wacc_at"](beta)
        # rank the two levers on the same lattice the desk already reads
        min_growth, max_share = None, None
        last_hi = last_lo = first_hi = first_lo = None
        for i in range(0, 101):
            g = i / 100.0
            hi = E["vps"](g, 0.030, wacc, False)
            lo = E["vps"](g, 0.020, wacc, False)
            hi_b = E["vps"](g, 0.030, wacc, True)
            lo_b = E["vps"](g, 0.020, wacc, True)
            for dlt in (hi - lo, hi_b - lo_b):
                if min_growth is None or dlt < min_growth:
                    min_growth = dlt
            if i == 0:
                first_hi, first_lo = hi, lo
                first_hi_b, first_lo_b = hi_b, lo_b
            last_hi, last_lo, last_hi_b, last_lo_b = hi, lo, hi_b, lo_b
        max_share = max(last_hi - first_hi, last_lo - first_lo,
                        last_hi_b - first_hi_b, last_lo_b - first_lo_b)
        exp = E["vps"](g_exp, 0.030, wacc, False)
        mnt = E["vps"](0.0, 0.020, wacc, False)
        out["rows"].append({
            "id": key, "beta": two(beta),
            "ke": two(ke * 100), "wacc": two(wacc * 100),
            "expansion": cents(exp), "maintenance": cents(mnt),
            "min_growth": cents(min_growth), "max_share": cents(max_share),
            "winner": "growth" if min_growth > max_share else (
                "share" if max_share > min_growth else "neither"),
            "exp_vs_close": cents(exp) - out["price"],
            "mnt_vs_close": cents(mnt) - out["price"],
        })
        if key == "mid":
            # the mid lattice at the published share must still put growth first
            if out["rows"][-1]["winner"] != "growth":
                raise SystemExit("desk: at the recorded discount rate terminal growth no longer outranks the capital split")
            if cents(E["vps"](step / 100.0, 0.030, wacc)) != cents(raw["lattice"]["rows"][step]["high"]):
                raise SystemExit("desk: the rebuilt lattice cell at the published share does not match the record")
    return out


def fpa(raw=None):
    raw = raw or load()
    inp = load_inputs()
    act = fpa_actuals(inp, raw)
    if not act["sales_tie"]:
        raise SystemExit("desk: segment sales do not add to consolidated sales")
    return {"actuals": act, "stores": fpa_stores(inp, raw, act),
            "plan": fpa_plan(raw), "discount": fpa_discount(raw)}


# ------------------------------------------------------------ arithmetic --
# The same functions, line for line, are ENGINE below. The order-independent
# split is kept in half-cents (twice the cents) so that nothing is rounded.

def cell(m, g, growth, shield):
    return m["lattice"][g][(0 if growth == 3 else 2) + (1 if shield == "book" else 0)]


def split(m):
    n = m["step"]
    share2 = cell(m, n, 2, "cca") - cell(m, 0, 2, "cca")
    share3 = cell(m, n, 3, "cca") - cell(m, 0, 3, "cca")
    growth0 = cell(m, 0, 3, "cca") - cell(m, 0, 2, "cca")
    growthN = cell(m, n, 3, "cca") - cell(m, n, 2, "cca")
    adj = m["expansion"]["cca"] - cell(m, n, 3, "cca")
    total = m["expansion"]["cca"] - m["maintenance"]["cca"]
    return {"share2": share2, "share3": share3, "growth0": growth0, "growthN": growthN,
            "adj": adj, "total": total, "interaction": share3 - share2,
            "share_x2": share2 + share3, "growth_x2": growth0 + growthN,
            "ties": (share2 + growthN + adj == total) and (growth0 + share3 + adj == total)
                    and (share3 - share2 == growthN - growth0)}


def bounds(m):
    L = m["lattice"]
    last = len(L) - 1
    min_growth, max_share = None, None
    for g in range(len(L)):
        for s in (0, 1):
            d = L[g][s] - L[g][s + 2]
            if min_growth is None or d < min_growth[0]:
                min_growth = (d, g, s)
    for s in range(4):
        d = L[last][s] - L[0][s]
        if max_share is None or d > max_share[0]:
            max_share = (d, s)
    falls = 0
    for s in range(4):
        for g in range(last):
            if L[g + 1][s] < L[g][s]:
                falls += 1
    return {"min_growth": min_growth[0], "min_growth_g": min_growth[1], "min_growth_book": min_growth[2],
            "max_share": max_share[0], "max_share_series": max_share[1], "last": last, "falls": falls}


def answer(m):
    b = bounds(m)
    return "growth" if b["min_growth"] > b["max_share"] else ("share" if b["max_share"] > b["min_growth"] else "neither")


def tornado(m):
    """Each recorded driver over the range the record holds for it, every
    other input as the expansion reading publishes it; widest first."""
    n, last = m["step"], len(m["lattice"]) - 1
    rows = [{"id": "growth", "lo": cell(m, n, 2, "cca"), "hi": cell(m, n, 3, "cca")},
            {"id": "share", "lo": cell(m, 0, 3, "cca"), "hi": cell(m, last, 3, "cca")},
            {"id": "shield", "lo": min(m["expansion"]["book"], m["expansion"]["cca"]),
             "hi": max(m["expansion"]["book"], m["expansion"]["cca"])},
            {"id": "alloc", "lo": m["alloc"][0], "hi": m["alloc"][1]}]
    for r in rows:
        r["swing"] = r["hi"] - r["lo"]
    order = ["growth", "share", "shield", "alloc"]
    rows.sort(key=lambda r: (-r["swing"], order.index(r["id"])))
    return rows


def steps(m):
    """The grid's own sensitivities: what one step of each driver is worth,
    least and most, anywhere on the grid."""
    R = m["grid"]["rows"]
    tg = [R[i + 1][j] - R[i][j] for i in range(len(R) - 1) for j in range(len(R[0]))]
    sh = [R[i][j + 1] - R[i][j] for i in range(len(R)) for j in range(len(R[0]) - 1)]
    return {"tg_lo": min(tg), "tg_hi": max(tg), "share_lo": min(sh), "share_hi": max(sh)}


def threshold(m):
    """The lowest terminal growth on the grid at which some growth share
    reaches the close, the one below it, and the shares that reach it."""
    c = m["grid"]["cross"]
    k = next(i for i, x in enumerate(c) if x is not None)
    return {"first": k, "tg_first": m["grid"]["tg"][k], "tg_below": m["grid"]["tg"][k - 1],
            "share_first": c[k], "share_top": c[-1]}


def at(m, i, j):
    """One grid cell and its distance from the close: the scenario control."""
    v = m["grid"]["rows"][i][j]
    return {"v": v, "vs": v - m["price"]}


def scenario_stops(m):
    """The growth shares a scenario can stand at: the grid's own, and the one
    the published reading rounds to, which the record holds as a path."""
    return sorted(set(m["grid"]["share"]) | {m["path"]["share"]})


def parity(m):
    """Everything the engine is asked for, as this module computes it."""
    G = m["grid"]
    return {"split": split(m), "bounds": bounds(m), "answer": answer(m),
            "tornado": tornado(m), "steps": steps(m), "threshold": threshold(m),
            "scenarios": [[at(m, i, j) for j in range(len(G["share"]))] for i in range(len(G["tg"]))],
            "above_maintenance": m["price"] - m["maintenance"]["cca"],
            "below_expansion": m["expansion"]["cca"] - m["price"]}


def leaves(x):
    if isinstance(x, dict):
        return sum(leaves(v) for v in x.values())
    if isinstance(x, list):
        return sum(leaves(v) for v in x)
    return 1


ENGINE = r"""(function(root){
  "use strict";
  function cell(m,g,growth,shield){ return m.lattice[g][(growth===3?0:2)+(shield==="book"?1:0)]; }
  function split(m){
    var n=m.step;
    var share2=cell(m,n,2,"cca")-cell(m,0,2,"cca"), share3=cell(m,n,3,"cca")-cell(m,0,3,"cca");
    var growth0=cell(m,0,3,"cca")-cell(m,0,2,"cca"), growthN=cell(m,n,3,"cca")-cell(m,n,2,"cca");
    var adj=m.expansion.cca-cell(m,n,3,"cca"), total=m.expansion.cca-m.maintenance.cca;
    return {share2:share2,share3:share3,growth0:growth0,growthN:growthN,adj:adj,total:total,
      interaction:share3-share2,share_x2:share2+share3,growth_x2:growth0+growthN,
      ties:(share2+growthN+adj===total)&&(growth0+share3+adj===total)&&(share3-share2===growthN-growth0)};
  }
  function bounds(m){
    var L=m.lattice, last=L.length-1, mg=null, ms=null, falls=0, g, s, d;
    for(g=0;g<L.length;g++) for(s=0;s<2;s++){ d=L[g][s]-L[g][s+2]; if(mg===null||d<mg[0]) mg=[d,g,s]; }
    for(s=0;s<4;s++){ d=L[last][s]-L[0][s]; if(ms===null||d>ms[0]) ms=[d,s]; }
    for(s=0;s<4;s++) for(g=0;g<last;g++) if(L[g+1][s]<L[g][s]) falls++;
    return {min_growth:mg[0],min_growth_g:mg[1],min_growth_book:mg[2],max_share:ms[0],max_share_series:ms[1],last:last,falls:falls};
  }
  function answer(m){ var b=bounds(m);
    return b.min_growth>b.max_share?"growth":(b.max_share>b.min_growth?"share":"neither"); }
  function tornado(m){
    var n=m.step, last=m.lattice.length-1, E=m.expansion, order=["growth","share","shield","alloc"];
    var rows=[{id:"growth",lo:cell(m,n,2,"cca"),hi:cell(m,n,3,"cca")},
      {id:"share",lo:cell(m,0,3,"cca"),hi:cell(m,last,3,"cca")},
      {id:"shield",lo:Math.min(E.book,E.cca),hi:Math.max(E.book,E.cca)},
      {id:"alloc",lo:m.alloc[0],hi:m.alloc[1]}];
    rows.forEach(function(r){ r.swing=r.hi-r.lo; });
    rows.sort(function(a,b){ return (b.swing-a.swing)||(order.indexOf(a.id)-order.indexOf(b.id)); });
    return rows;
  }
  function steps(m){
    var R=m.grid.rows, tg=[], sh=[], i, j;
    for(i=0;i<R.length-1;i++) for(j=0;j<R[0].length;j++) tg.push(R[i+1][j]-R[i][j]);
    for(i=0;i<R.length;i++) for(j=0;j<R[0].length-1;j++) sh.push(R[i][j+1]-R[i][j]);
    return {tg_lo:Math.min.apply(null,tg),tg_hi:Math.max.apply(null,tg),
      share_lo:Math.min.apply(null,sh),share_hi:Math.max.apply(null,sh)};
  }
  function threshold(m){
    var c=m.grid.cross, k=0; while(c[k]===null) k++;
    return {first:k,tg_first:m.grid.tg[k],tg_below:m.grid.tg[k-1],share_first:c[k],share_top:c[c.length-1]};
  }
  function at(m,i,j){ var v=m.grid.rows[i][j]; return {v:v,vs:v-m.price}; }
  function parity(m){
    var G=m.grid, sc=[], i, j, row;
    for(i=0;i<G.tg.length;i++){ row=[]; for(j=0;j<G.share.length;j++) row.push(at(m,i,j)); sc.push(row); }
    return {split:split(m),bounds:bounds(m),answer:answer(m),tornado:tornado(m),steps:steps(m),
      threshold:threshold(m),scenarios:sc,
      above_maintenance:m.price-m.maintenance.cca,below_expansion:m.expansion.cca-m.price};
  }
  function money(c){ var n=Math.abs(c), d=Math.floor(n/100), r=n%100;
    return "$"+String(d).replace(/\B(?=(\d{3})+(?!\d))/g,",")+"."+(r<10?"0":"")+r; }
  var api={cell:cell,split:split,bounds:bounds,answer:answer,tornado:tornado,steps:steps,
    threshold:threshold,at:at,parity:parity,money:money};
  if(typeof module==="object"&&module.exports) module.exports=api;
  root.DeskEngine=api;
})(typeof globalThis!=="undefined"?globalThis:this);"""


UI = r"""(function(){
  var E=window.DeskEngine, el=document.getElementById('desk-model'); if(!E||!el) return;
  var m=JSON.parse(el.textContent);
  var tg=document.getElementById('desk-tg'), sh=document.getElementById('desk-sh');
  var tgo=document.getElementById('desk-tg-at'), sho=document.getElementById('desk-sh-at');
  var v=document.getElementById('desk-v'), vs=document.getElementById('desk-vs');
  if(!tg||!sh) return;
  // the grid's own shares, and the one the published reading rounds to
  var stops=m.grid.share.concat(m.path.share).sort(function(a,b){return a-b;});
  function show(){
    var i=+tg.value, s=stops[+sh.value], j=m.grid.share.indexOf(s), t=m.grid.tg[i], r;
    if(j<0){ r={v:m.path.values[i]}; r.vs=r.v-m.price; } else r=E.at(m,i,j);
    tgo.textContent=Math.floor(t/10)+'.'+(t%10)+'%';
    sho.textContent=s+'%';
    v.textContent=E.money(r.v);
    vs.textContent=r.vs===0?'at the close':E.money(r.vs)+(r.vs>0?' above the close':' below the close');
    // the relief beside it, where it stands (build/opened.py)
    el.dispatchEvent(new CustomEvent('scenario',{detail:{at:i,share:s,values:m.grid.tg.map(function(_,k){return j<0?m.path.values[k]:m.grid.rows[k][j];})}}));
  }
  // the rule beside the figure holds the accent while a scenario is being run
  var out=v.closest('.recalc'), ran;
  function run(){
    var was=v.textContent; show();
    if(!out||v.textContent===was) return;
    out.classList.add('now'); clearTimeout(ran);
    ran=setTimeout(function(){ out.classList.remove('now'); },350);
  }
  tg.addEventListener('input',run); sh.addEventListener('input',run);
  show();
})();"""


CSS = r"""
/* The desk. No new hue: ink for the record, ink-3 for the lesser lever,
   the accent for the close and for the published reading. */
/* its edges are the header's own, in every width */
.desk{padding-inline:max(0px,var(--gap) - 1.5rem)}
.desk-head{padding:clamp(1.9rem,4.4vw,3.4rem) 0 0}
.desk-kick{margin:0;font-size:var(--meta-size);letter-spacing:var(--meta-track);text-transform:none;
  font-weight:var(--meta-weight);color:var(--ink-3)}
.desk-kick a{color:var(--ink);border-bottom:1px solid var(--rule-strong)}
.desk h1{margin:.7rem 0 0;font-family:var(--serif);font-size:clamp(1.75rem,3.2vw,2.6rem);line-height:1.12;letter-spacing:-.022em;font-weight:400;max-width:26ch}
.desk-ans{margin:.7rem 0 0;font-size:clamp(2.75rem,5.4vw,4.9rem);line-height:1.02;font-family:var(--serif);letter-spacing:-.032em;font-weight:400;color:var(--ink)}
.desk-from{margin:.45rem 0 0;max-width:40rem;line-height:1.45;color:var(--ink-2);font-size:.95rem}
.desk-why{margin:.7rem 0 0;max-width:40rem;line-height:1.5;color:var(--ink);font-size:1.05rem}
.desk-why b{font-weight:600}
.desk-first{display:grid;gap:1.4rem 2.75rem;margin-top:1.4rem;min-width:0}
.desk-first > *{min-width:0}
.desk-fig{margin:0;min-width:0}
.desk-fig figcaption{margin-top:.55rem;font-size:.84rem;color:var(--ink-3);line-height:1.45}
.tor{list-style:none;margin:0;padding:0;position:relative}
.tor li{padding:.55rem 0 .6rem;border-top:1px solid var(--rule)}
.tor li:first-child{border-top:1px solid var(--ink)}
.tor-lab{display:flex;flex-wrap:wrap;justify-content:space-between;gap:.1rem .8rem;font-size:.92rem;line-height:1.35}
.tor-lab b{font-weight:620;color:var(--ink)}
.tor-lab span{color:var(--ink-3);font-size:.84rem}
.tor-sw{font-variant-numeric:tabular-nums;font-weight:600;color:var(--ink);white-space:nowrap}
.trk{position:relative;height:1.35rem;margin-top:.35rem}
.trk i{position:absolute;top:0;bottom:0;display:block;min-width:2px}
.trk .b1{background:var(--ink)}
.trk .b2{background:var(--ink-3)}
.trk .px{left:var(--px);top:-.2rem;bottom:-.2rem;width:0;min-width:0;border-left:2px solid var(--accent)}
.trk .pub{left:var(--pub);top:-.2rem;bottom:-.2rem;width:0;min-width:0;border-left:2px dotted var(--ink)}
.tor-lab .tor-rng{color:var(--ink-2);font-variant-numeric:tabular-nums;white-space:nowrap}
.desk-axis{position:relative;height:1.7rem;margin-top:.3rem;border-top:1px solid var(--ink-3);
  font-size:.76rem;color:var(--ink-3);font-variant-numeric:tabular-nums}
.desk-axis span{position:absolute;top:.45rem;transform:translateX(-50%);white-space:nowrap}
.desk-axis span::before{content:"";position:absolute;left:50%;top:-.45rem;height:.35rem;border-left:1px solid var(--ink-3)}
.desk-axis span:first-child{transform:none}.desk-axis span:first-child::before{left:0}
.desk-axis span:last-child{transform:translateX(-100%)}.desk-axis span:last-child::before{left:auto;right:0}
.desk-legend{display:flex;flex-wrap:wrap;gap:.3rem 1.1rem;margin:.5rem 0 0;padding:0;list-style:none;font-size:.82rem;color:var(--ink-2)}
.desk-legend i{display:inline-block;width:0;height:.85rem;margin-right:.4rem;vertical-align:-.1rem}
.desk-legend .lpx{border-left:2px solid var(--accent)}
.desk-legend .lpub{border-left:2px dotted var(--ink)}
.desk-dec{margin:0;padding-top:.9rem;border-top:1px solid var(--ink)}
.desk-dec h2{margin:0;font-size:var(--meta-size);letter-spacing:var(--meta-track);text-transform:none;
  font-weight:var(--meta-weight);color:var(--ink-3)}
.desk-dec p{margin:.5rem 0 0;line-height:1.55;color:var(--ink)}
.desk-dec .wb{color:var(--ink-2);font-size:.95rem}
.desk-sec{margin-top:3.4rem;max-width:46rem}
.desk-sec h2{margin:0;font-family:var(--serif);font-size:clamp(1.7rem,2.8vw,2.2rem);line-height:1.12;font-weight:400;letter-spacing:-.022em;text-wrap:balance}
.desk-sec p{margin:.6rem 0 0;line-height:1.55;color:var(--ink-2)}
.desk-sec p b{color:var(--ink);font-weight:620}
.wf{list-style:none;margin:1rem 0 0;padding:0}
.wf li{padding:.5rem 0 .55rem;border-top:1px solid var(--rule)}
.wf li.end{border-top:1px solid var(--ink)}
.wf .tor-lab b{font-weight:600}
.wf .b0{background:var(--ink)}
.wf .bs{background:var(--ink-3)}
.wf .bg{background:var(--ink)}
.wf .ba{background:var(--accent)}
.wf .mk{width:0;min-width:0;border-left:3px solid var(--ink);top:-.15rem;bottom:-.15rem}
.desk-orders{width:100%;margin-top:1.2rem;border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:.9rem}
.desk-orders caption{text-align:left;font-size:.82rem;color:var(--ink-3);padding-bottom:.25rem}
.desk-orders th,.desk-orders td{padding:.42rem .45rem;border-top:1px solid var(--rule);text-align:right;vertical-align:top}
.desk-orders th[scope=row]{text-align:left;font-weight:600}
.desk-orders thead th:first-child,.desk-grid thead th:first-child{text-align:left}
.desk-orders thead th{font-weight:560;color:var(--ink-3);font-size:.78rem;border-top:0}
.desk-orders tr.avg th,.desk-orders tr.avg td{border-top:1px solid var(--ink);font-weight:600;color:var(--ink)}
.desk-orders small{display:block;font-size:.76rem;color:var(--ink-3);font-weight:400}
.desk-limits{margin:.8rem 0 0;padding:0;list-style:none}
.desk-limits li{padding:.6rem 0;border-top:1px solid var(--rule);line-height:1.55;color:var(--ink-2)}
.desk-limits li b{color:var(--ink);font-weight:620}
.desk-ctl,.desk-run{display:none}
.js .desk-run{display:block}
.js .desk-ctl{display:grid;gap:.9rem;margin-top:1rem;padding:1rem 0 .2rem;border-top:1px solid var(--ink)}
.desk-ctl label{display:grid;gap:.15rem;font-size:var(--meta-size);letter-spacing:var(--meta-track);
  text-transform:none;font-weight:var(--meta-weight);color:var(--ink-3)}
.desk-ctl label output{color:var(--ink);font-variant-numeric:tabular-nums;letter-spacing:0}
.desk-ctl input{width:100%;min-height:44px;margin:0;accent-color:var(--accent)}
.desk-out{margin:0;font-size:1.05rem;color:var(--ink);font-variant-numeric:tabular-nums}
.desk-out b{font-family:var(--serif);font-size:clamp(2.2rem,4vw,3.2rem);line-height:1.05;font-weight:400;letter-spacing:-.028em;margin-right:.6rem}
.desk-out span{color:var(--ink-2)}
.desk-grid{width:100%;margin-top:1.2rem;border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:.9rem}
.desk-grid caption{text-align:left;font-size:.82rem;color:var(--ink-3);padding-bottom:.25rem;line-height:1.4}
.desk-grid th,.desk-grid td{padding:.34rem .45rem;border-top:1px solid var(--rule);text-align:right}
.desk-grid th[scope=row]{text-align:left;font-weight:600}
.desk-grid thead th{font-weight:560;color:var(--ink-3);font-size:.78rem;border-top:0;vertical-align:bottom}
.desk-grid td.up{color:var(--ink);font-weight:620}
.desk-grid td.no{color:var(--ink-3)}
.desk-src{margin-top:2.6rem;font-size:.88rem;color:var(--ink-3);max-width:46rem;line-height:1.5}
.desk-note{margin:1rem 0 0;padding:.8rem 0 0;border-top:1px solid var(--rule-strong);max-width:44rem;color:var(--ink-2);font-size:.92rem;line-height:1.5}
.desk-note b{color:var(--ink)}
.desk-kpis{display:grid;gap:.8rem;grid-template-columns:repeat(2,minmax(0,1fr));margin:1rem 0 0}
.desk-kpis div{border-top:1px solid var(--ink);padding-top:.6rem}
.desk-kpis b{display:block;font-family:var(--serif);font-size:clamp(1.7rem,2.6vw,2.2rem);line-height:1.1;font-weight:400;letter-spacing:-.022em}
.desk-kpis span{display:block;margin-top:.15rem;font-size:.8rem;color:var(--ink-3);line-height:1.35}
.desk-wide{max-width:none}
.desk,.desk-sec,.desk-wide{min-width:0;max-width:100%}
.desk-scroll{overflow-x:auto;max-width:100%;margin-top:1.2rem;-webkit-overflow-scrolling:touch}
.desk-scroll .desk-orders,.desk-scroll .desk-grid{margin-top:0}
@media (min-width:48rem){.desk-kpis{grid-template-columns:repeat(4,minmax(0,1fr))}}
@media (min-width:64rem){
  .desk-first{grid-template-columns:minmax(0,1.25fr) minmax(0,.75fr);align-items:start}
}
@media (max-width:30rem){
  .desk-axis span:nth-child(even){visibility:hidden}
  .desk-orders,.desk-grid{font-size:.8rem}
  .desk-orders th,.desk-orders td,.desk-grid th,.desk-grid td{padding:.36rem .2rem}
}
@media (max-width:22rem){
  .desk-orders,.desk-grid{font-size:.72rem}
  .desk-orders th,.desk-orders td,.desk-grid th,.desk-grid td{padding:.32rem .1rem}
  .desk-orders thead th,.desk-grid thead th{font-size:.66rem}
}
/* on paper a slider is a line that says nothing: its label and value stay, and
   the bars print with their ink */
@media print{.desk-sec h2,.desk-sec h2+p{break-after:avoid}.desk-ctl{break-inside:avoid}.desk-ctl input{display:none}.trk i{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
"""


# ---------------------------------------------------------------- render --

def esc(s):
    return H.escape(str(s))


def money(c):
    n = abs(int(c))
    return "$%s.%02d" % (format(n // 100, ","), n % 100)


def money2(x2):
    """A figure held in half-cents: the half is kept, not rounded."""
    if x2 % 2:
        n = abs(x2)
        return "$%s.%02d5" % (format(n // 200, ","), (n % 200) // 2)
    return money(x2 // 2)


def plus(c):
    return ("+" if c > 0 else ("\u2212" if c < 0 else "")) + money(c)


def pct(x):
    return "%s%%" % x


def tenths(t):
    return "%d.%d%%" % (t // 10, t % 10)


def share_pct(h):
    """A share the record states in hundredths of a per cent."""
    return "%d.%02d%%" % (h // 100, h % 100)


class Scale:
    """Positions on one dollar axis, as percentages of a track's width."""
    def __init__(self, lo, hi, tick):
        self.lo, self.hi, self.tick = (lo // tick) * tick, -(-hi // tick) * tick, tick

    def x(self, c):
        return 100.0 * (c - self.lo) / (self.hi - self.lo)

    def bar(self, a, b, cls):
        a, b = min(a, b), max(a, b)
        return '<i class="%s" style="left:%.3f%%;width:%.3f%%"></i>' % (cls, self.x(a), self.x(b) - self.x(a))

    def axis(self):
        v, out = self.lo, []
        while v <= self.hi:
            # each stands at its value; the first and the last keep inside the drawing, and the tick over them does not
            out.append('<span style="left:%.3f%%">$%d</span>' % (self.x(v), v // 100))
            v += self.tick
        return '<div class="desk-axis" aria-hidden="true">%s</div>' % "".join(out)


TORNADO = {
    "growth": ("Terminal growth", "{g0}% or {g1}%, at the {n}% growth share"),
    "share": ("Growth share of capital spending", "{s0}% to {last}%, at {g1}% terminal growth"),
    "shield": ("Tax shield method", "book depreciation or capital cost allowance"),
    "alloc": ("Tax base across the allowance classes", "fastest classes first, or slowest first"),
}


def render(m=None):
    m = m or model()
    raw = load()
    F = fpa(raw)
    sp, bd, win, tr = split(m), bounds(m), answer(m), tornado(m)
    st, th = steps(m), threshold(m)
    if not sp["ties"]:
        raise SystemExit("desk: the two orders of the bridge do not tie to the published difference")
    if bd["falls"]:
        raise SystemExit("desk: a series falls as the growth share rises, and the bounds assume it does not")
    if win != "growth" or tr[0]["id"] != "growth":
        raise SystemExit("desk: the page's answer is written for terminal growth, and the record now says %s" % win)
    E, M, P, n, G = m["expansion"], m["maintenance"], m["price"], m["step"], m["grid"]
    last = bd["last"]
    total = sp["total"]
    tw = {r["id"]: r["swing"] for r in tr}
    sstep = G["share"][1] - G["share"][0]

    # the tornado, on one axis that holds every bar and the close
    lo = min([r["lo"] for r in tr] + [P])
    hi = max([r["hi"] for r in tr] + [P])
    S = Scale(lo, hi, 1000)
    tor = []
    for k, r in enumerate(tr):
        name, rng = TORNADO[r["id"]]
        tor.append(
            '<li><div class="tor-lab"><b>%s</b><span class="tor-sw">%s</span></div>'
            '<div class="tor-lab"><span>%s</span><span class="tor-rng">%s to %s</span></div>'
            '<div class="trk" style="--px:%.3f%%;--pub:%.3f%%">%s<i class="px"></i><i class="pub"></i></div></li>'
            % (esc(name), money(r["swing"]), esc(rng.format(n=n, last=last, g0=M["growth"], g1=E["growth"], s0=M["share"])),
               money(r["lo"]), money(r["hi"]), S.x(P), S.x(E["cca"]),
               S.bar(r["lo"], r["hi"], "b1" if k == 0 else "b2")))
    mg_where = "%s, at a %d%% growth share" % ("book depreciation" if bd["min_growth_book"] else "capital cost allowance",
                                               bd["min_growth_g"])
    ms_series = "%s terminal growth, %s" % ("3%" if bd["max_share_series"] < 2 else "2%",
                                            "book depreciation" if bd["max_share_series"] % 2 else "capital cost allowance")

    # the bridge, as a waterfall on its own axis
    W = Scale(min(M["cca"], P), max(E["cca"], P), 1000)
    s_avg2, g_avg2 = sp["share_x2"], sp["growth_x2"]
    p1 = 2 * M["cca"] + s_avg2                         # in half-cents
    p2 = p1 + g_avg2

    def wbar(a2, b2, cls):
        a, b = min(a2, b2) / 2.0, max(a2, b2) / 2.0
        return '<i class="%s" style="left:%.3f%%;width:%.3f%%"></i>' % (cls, W.x(a), W.x(b) - W.x(a))

    def mark(c):
        return '<i class="mk" style="left:%.3f%%"></i>' % W.x(c)

    wf = [
        ('<li><div class="tor-lab"><b>Maintenance reading</b><span class="tor-sw">%s</span></div>'
         '<div class="tor-lab"><span>%s growth share, %s terminal growth</span></div>'
         '<div class="trk" style="--px:%.3f%%">%s<i class="px"></i></div></li>'
         % (money(M["cca"]), pct(M["share"]), pct(M["growth"]), W.x(P), mark(M["cca"]))),
        ('<li><div class="tor-lab"><b>Growth share, %s to %s</b><span class="tor-sw">%s</span></div>'
         '<div class="trk" style="--px:%.3f%%">%s<i class="px"></i></div></li>'
         % (pct(M["share"]), pct(n), "+" + money2(s_avg2), W.x(P), wbar(2 * M["cca"], p1, "bs"))),
        ('<li><div class="tor-lab"><b>Terminal growth, %s to %s</b><span class="tor-sw">%s</span></div>'
         '<div class="trk" style="--px:%.3f%%">%s<i class="px"></i></div></li>'
         % (pct(M["growth"]), pct(E["growth"]), "+" + money2(g_avg2), W.x(P), wbar(p1, p2, "bg"))),
        ('<li><div class="tor-lab"><b>Published share, %s rather than %s</b><span class="tor-sw">%s</span></div>'
         '<div class="trk" style="--px:%.3f%%">%s<i class="px"></i></div></li>'
         % (pct(m["exact"]), pct(n), plus(sp["adj"]), W.x(P), wbar(p2, 2 * E["cca"], "ba"))),
        ('<li class="end"><div class="tor-lab"><b>Expansion reading</b><span class="tor-sw">%s</span></div>'
         '<div class="tor-lab"><span>%s growth share, %s terminal growth</span></div>'
         '<div class="trk" style="--px:%.3f%%">%s<i class="px"></i></div></li>'
         % (money(E["cca"]), pct(m["exact"]), pct(E["growth"]), W.x(P), mark(E["cca"]))),
    ]

    # the two-way table: three growth shares and where the close is crossed
    cols = [j for j, s in enumerate(G["share"]) if s in (0, 50, 100)]
    grid_rows = []
    for i, t in enumerate(G["tg"]):
        tds = "".join('<td class="%s">%s</td>' % ("up" if G["rows"][i][j] >= P else "", money(G["rows"][i][j]))
                      for j in cols)
        cr = G["cross"][i]
        tds += ('<td>%s</td>' % share_pct(cr)) if cr is not None else '<td class="no">never</td>'
        grid_rows.append('<tr><th scope="row">%s</th>%s</tr>' % (tenths(t), tds))
    heads = "".join('<th scope="col">%s share</th>' % pct(G["share"][j]) for j in cols)

    A, ST, PL, DC = F["actuals"], F["stores"], F["plan"], F["discount"]
    act_rows = []
    for r in A["rows"]:
        wk = ("%s" % r["wk_pct"]) if r["kind"] == "flow" else "n/a"
        act_rows.append(
            '<tr><th scope="row">%s</th><td>%s</td><td>%s</td><td>%s</td><td>%s%%</td><td>%s</td></tr>'
            % (esc(r["name"]), _k(r["prior"]), _k(r["cur"]), _k(r["chg"]), r["chg_pct"],
               (wk + "%") if r["kind"] == "flow" else "stock"))
    plan_rows = []
    for y in PL["expansion"]["years"]:
        plan_rows.append(
            '<tr><th scope="row">Fiscal %d</th><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>'
            % (y["fy"], _k(y["sales"]), _k(y["ebitda"]), _k(y["capex"]), _k(y["tax"]), _k(y["fcf"])))
    mnt_rows = []
    for y in PL["maintenance"]["years"]:
        mnt_rows.append(
            '<tr><th scope="row">Fiscal %d</th><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>'
            % (y["fy"], _k(y["sales"]), _k(y["ebitda"]), _k(y["capex"]), _k(y["fcf"])))
    disc_rows = []
    for r in DC["rows"]:
        disc_rows.append(
            '<tr><th scope="row">%s</th><td>%s</td><td>%s%%</td><td>%s%%</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>'
            % (esc({"low": "Beta low", "mid": "Recorded beta", "high": "Beta high"}[r["id"]]),
               r["beta"], r["ke"], r["wacc"], money(r["maintenance"]), money(r["expansion"]),
               money(r["min_growth"]), money(r["max_share"]),
               "terminal growth" if r["winner"] == "growth" else r["winner"]))
    fpa_html = f"""
<section class="desk-sec desk-wide" aria-labelledby="filed-actuals">
<h2 id="filed-actuals">Filed actuals, fiscal 2025 against fiscal 2026</h2>
<p class="desk-note"><b>These are filed actuals, not a budget variance.</b> Dollarama does not publish a plan in the audited statements. The comparative year ended 2 February 2025 ran {A["prior_weeks"]} weeks; fiscal 2026 ran {A["weeks"]} weeks. Face sales grew {A["face_growth"]}%. After taking the extra week out, and after taking out the Australian sales that the prior year did not have, Canada sales per week grew {A["organic"]}%.</p>
<div class="desk-kpis">
<div><b>{A["gm_cur"]}%</b><span>gross margin, fiscal 2026, from {A["gm_prior"]}%</span></div>
<div><b>{A["sga_cur"]}%</b><span>SG&amp;A and store costs as a share of sales, from {A["sga_prior"]}%</span></div>
<div><b>{A["inv_days_cur"]}</b><span>inventory days on cost of sales, from {A["inv_days_prior"]}</span></div>
<div><b>{A["cfo_cover_cur"]}%</b><span>operating cash flow over net earnings, from {A["cfo_cover_prior"]}%</span></div>
</div>
<div class="desk-scroll"><table class="desk-orders">
<caption>Consolidated filed figures, CAD thousands. Flow lines also show the change in the weekly run-rate. Stock lines are year-end balances.</caption>
<thead><tr><th scope="col">Line</th><th scope="col">Fiscal 2025</th><th scope="col">Fiscal 2026</th><th scope="col">Change</th><th scope="col">Change %</th><th scope="col">Weekly change</th></tr></thead>
<tbody>
{chr(10).join(act_rows)}
</tbody>
</table></div>
<p>Gross margin moved from {A["gm_prior"]}% to {A["gm_cur"]}%. Operating margin moved from {A["ebit_prior"]}% to {A["ebit_cur"]}%. Net working capital, as the valuation defines it, moved from {_k(A["nwc_prior"])} to {_k(A["nwc_cur"])}, a change of {_k(A["nwc_chg"])} thousand. Operating income is struck after equity-accounted earnings, so it is not a pure retail operating figure.</p>
<div class="desk-scroll"><table class="desk-orders">
<caption>Fiscal 2026 segments, CAD thousands. Australia covers 22 July 2025 to 1 February 2026 only. Segment sales add to consolidated sales.</caption>
<thead><tr><th scope="col">Segment</th><th scope="col">Sales</th><th scope="col">Gross profit</th><th scope="col">SG&amp;A</th><th scope="col">Operating income</th><th scope="col">Net earnings</th></tr></thead>
<tbody>
<tr><th scope="row">Canada</th><td>{_k(A["canada_sales"])}</td><td>{_k(A["canada_gp"])}</td><td>{_k(A["canada_sga"])}</td><td>{_k(A["canada_ebit"])}</td><td>{_k(A["canada_ni"])}</td></tr>
<tr><th scope="row">Australia</th><td>{_k(A["australia_sales"])}</td><td>{_k(A["australia_gp"])}</td><td>{_k(A["australia_sga"])}</td><td>{_k(A["australia_ebit"])}</td><td>{_k(A["australia_ni"])}</td></tr>
</tbody>
</table></div>
</section>

<section class="desk-sec desk-wide" aria-labelledby="store-economics">
<h2 id="store-economics">Store economics from the filed footprint</h2>
<p class="desk-note"><b>Store counts are the ones the filing harvest recorded from note 8.</b> At 1 February 2026 the corporation owned {ST["owned"]} stores and leased {format(ST["leased_ca"], ",")} stores in Canada, and leased {ST["australia"]} stores in Australia. Canada therefore has {format(ST["canada"], ",")} stores. Australia&#8217;s sales are a partial year, so its sales per store are not a run-rate.</p>
<div class="desk-kpis">
<div><b>{_k(ST["ca_sales_per"])}</b><span>Canada sales per store, CAD thousands</span></div>
<div><b>{_k(ST["ca_sga_per"])}</b><span>Canada SG&amp;A per store, CAD thousands</span></div>
<div><b>{_k(ST["ca_lease_per"])}</b><span>Canada lease payment per store, CAD thousands</span></div>
<div><b>{ST["ca_gp_margin"]}%</b><span>Canada gross margin; Australia {ST["au_gp_margin"]}%</span></div>
</div>
<div class="desk-scroll"><table class="desk-orders">
<caption>Fiscal 2026 store economics. Canada is a 52-week year. Australia is the stub period after the 21 July 2025 acquisition. Figures in CAD thousands, except store counts and margins.</caption>
<thead><tr><th scope="col">Reading</th><th scope="col">Canada</th><th scope="col">Australia</th></tr></thead>
<tbody>
<tr><th scope="row">Stores</th><td>{format(ST["canada"], ",")}</td><td>{ST["australia"]}</td></tr>
<tr><th scope="row">Sales</th><td>{_k(A["canada_sales"])}</td><td>{_k(A["australia_sales"])}</td></tr>
<tr><th scope="row">Sales per store</th><td>{_k(ST["ca_sales_per"])}</td><td>{_k(ST["au_sales_per"])}</td></tr>
<tr><th scope="row">SG&amp;A per store</th><td>{_k(ST["ca_sga_per"])}</td><td>{_k(ST["au_sga_per"])}</td></tr>
<tr><th scope="row">Share of consolidated sales</th><td>{ST["ca_sales_share"]}%</td><td>{ST["au_sales_share"]}%</td></tr>
<tr><th scope="row">Gross margin</th><td>{ST["ca_gp_margin"]}%</td><td>{ST["au_gp_margin"]}%</td></tr>
</tbody>
</table></div>
<p>Canada lease payments of {_k(int(raw["base_year"]["canada_lease_payment"]))} thousand, after the valuation&#8217;s Australian carve-out, are {_k(ST["ca_lease_per"])} thousand a store. That is a cash occupancy cost, not a four-wall profit: the filing does not split store labour or occupancy inside SG&amp;A.</p>
</section>

<section class="desk-sec desk-wide" aria-labelledby="modeled-plan">
<h2 id="modeled-plan">The modelled plan, not a company budget</h2>
<p class="desk-note"><b>MODELLED.</b> These years are the valuation&#8217;s forecast, computed by <a href="build/valuation.py">build/valuation.py</a> from the filed Canada base. They are not Dollarama guidance and not a management budget. The expansion reading treats the fiscal 2026 capital program as buying growth; the maintenance reading treats it as the cost of keeping the existing stores trading. Both hold the filed EBITDA margin, lease intensity and working-capital intensity.</p>
<p>Canada sales in the base year were {_k(PL["base_canada_sales"])} thousand. The expansion reading&#8217;s first forecast year, fiscal {PL["expansion"]["years"][0]["fy"]}, models sales of {_k(PL["expansion"]["years"][0]["sales"])} thousand, {_k(PL["y1_vs_base"])} thousand or {PL["y1_vs_base_pct"]}% above that base. Terminal value is {PL["expansion"]["tv_share"]}% of enterprise value on the expansion reading and {PL["maintenance"]["tv_share"]}% on the maintenance reading, which is why terminal growth dominates the tornado above.</p>
<div class="desk-scroll"><table class="desk-orders">
<caption>Expansion reading, modelled Canada forecast, CAD thousands. Free cash flow is after lease payments, cash tax, capital spending and the change in working capital.</caption>
<thead><tr><th scope="col">Year</th><th scope="col">Sales</th><th scope="col">EBITDA</th><th scope="col">Capex</th><th scope="col">Cash tax</th><th scope="col">Free cash flow</th></tr></thead>
<tbody>
{chr(10).join(plan_rows)}
<tr class="avg"><th scope="row">Terminal, fiscal {PL["expansion"]["years"][-1]["fy"] + 1}</th><td>{_k(PL["expansion"]["terminal_sales"])}</td><td></td><td></td><td></td><td>{_k(PL["expansion"]["terminal_fcf"])}</td></tr>
</tbody>
</table></div>
<div class="desk-scroll"><table class="desk-orders">
<caption>Maintenance reading, modelled Canada forecast, CAD thousands. Sales follow the same fade; capital spending does not fall, because none of it is treated as growth.</caption>
<thead><tr><th scope="col">Year</th><th scope="col">Sales</th><th scope="col">EBITDA</th><th scope="col">Capex</th><th scope="col">Free cash flow</th></tr></thead>
<tbody>
{chr(10).join(mnt_rows)}
<tr class="avg"><th scope="row">Terminal, fiscal {PL["maintenance"]["years"][-1]["fy"] + 1}</th><td>{_k(PL["maintenance"]["terminal_sales"])}</td><td></td><td></td><td>{_k(PL["maintenance"]["terminal_fcf"])}</td></tr>
</tbody>
</table></div>
</section>

<section class="desk-sec desk-wide" aria-labelledby="discount-rate-bounds">
<h2 id="discount-rate-bounds">Values at the beta interval&#8217;s discount rates</h2>
<p class="desk-note"><b>Recomputed, not stored.</b> The lattice on this page is stored at one weighted average cost of capital. This table re-runs <a href="build/valuation.py">build/valuation.py</a> at the recorded beta and at the two ends of its 95% interval. The mid row must reproduce the published readings, or the desk refuses to write the page.</p>
<div class="desk-scroll"><table class="desk-orders">
<caption>Value per share at three discount rates, and the ranking of the two levers. Minimum growth swing is the smallest gain from raising terminal growth from 2% to 3% anywhere on the 0% to 100% growth-share lattice, tax shield both ways. Maximum share swing is the largest gain from taking the growth share from 0% to 100%.</caption>
<thead><tr><th scope="col">Case</th><th scope="col">Beta</th><th scope="col">Cost of equity</th><th scope="col">WACC</th><th scope="col">Maintenance</th><th scope="col">Expansion</th><th scope="col">Min growth swing</th><th scope="col">Max share swing</th><th scope="col">Larger lever</th></tr></thead>
<tbody>
{chr(10).join(disc_rows)}
</tbody>
</table></div>
<p>At every bound the record holds, the smallest terminal-growth swing is still larger than the largest growth-share swing. At the recorded rate the expansion reading is {money(DC["rows"][1]["expansion"])} and the close is {money(P)}. At the high-beta discount rate the expansion reading is {money(DC["rows"][2]["expansion"])}.</p>
</section>
"""

    data = json.dumps(m, separators=(",", ":")).replace("<", "\\u003c")
    n_par = leaves(parity(m))
    # where a scenario starts: half way up the published reading's own path
    stops = scenario_stops(m)
    i0, j0 = len(G["tg"]) // 2, next(k for k, s in enumerate(stops) if s == m["path"]["share"])
    v0 = m["path"]["values"][i0]

    body = f"""<main id="main">
<div class="doc">
<article class="desk" id="desk">
<div class="desk-open">
<div class="desk-say">
<header class="desk-head">
<p class="desk-kick">The Dollarama desk · FP&amp;A · fiscal {m["fiscal"]} · from <a href="{SIBLING}">The tax base nobody discloses</a></p>
<h1 id="which-assumption-moves-the-value">Which assumption moves Dollarama&#8217;s value more?</h1>
</header>
<p class="desk-ans">Terminal growth.</p>
<p class="desk-from">Read from Dollarama&#8217;s audited fiscal {m["fiscal"]} statements. The growth share of capital spending is not disclosed there.</p>
<p class="desk-why">Raising it from {pct(M["growth"])} to {pct(E["growth"])} adds at least <b>{money(bd["min_growth"])}</b> a share, wherever the model is read. Taking the growth share of capital spending across its whole range, {pct(M["share"])} to {last}%, adds at most <b>{money(bd["max_share"])}</b>.</p>
<section class="desk-run" aria-labelledby="run-a-scenario">
<h2 id="run-a-scenario">Run a scenario</h2>
<div class="desk-ctl">
<label for="desk-tg">Terminal growth <output id="desk-tg-at" for="desk-tg">{tenths(G["tg"][i0])}</output>
<input id="desk-tg" type="range" min="0" max="{len(G["tg"]) - 1}" step="1" value="{i0}"></label>
<label for="desk-sh">Growth share of capital spending <output id="desk-sh-at" for="desk-sh">{pct(stops[j0])}</output>
<input id="desk-sh" type="range" min="0" max="{len(stops) - 1}" step="1" value="{j0}"></label>
<p class="desk-out recalc" aria-live="polite"><b id="desk-v">{money(v0)}</b><span id="desk-vs">{money(abs(v0 - P))} {"above" if v0 > P else "below"} the close</span></p>
</div>
</section>
</div>
</div>
<div class="desk-first">
<figure class="desk-fig">
<ol class="tor" aria-label="Value per share across each driver's recorded range, widest first">
{chr(10).join(tor)}
</ol>
{S.axis()}
<ul class="desk-legend" aria-hidden="true"><li><i class="lpx"></i>close {money(P)}</li><li><i class="lpub"></i>expansion reading {money(E["cca"])}</li></ul>
<figcaption>A tornado of the four drivers the record varies. Each bar is the value per share, in Canadian dollars, across that driver&#8217;s recorded range with every other input as the expansion reading publishes it, at one discount rate. For terminal growth the growth share is {pct(n)}, the nearest on the record to the published {pct(m["exact"])}. The smallest swing for terminal growth anywhere on the record is {money(bd["min_growth"])} ({mg_where}); the largest for the growth share is {money(bd["max_share"])} ({ms_series}).</figcaption>
</figure>
<section class="desk-dec" aria-labelledby="for-a-decision">
<h2 id="for-a-decision">What it means for a decision</h2>
<p>Test terminal growth before the capital split. It carries more value at every point the record holds. The tax work barely registers: {money(tw["shield"])} for the shield method, {money(tw["alloc"])} for the allocation.</p>
<p>The close of {money(P)} is a bet on terminal growth. At {tenths(th["tg_below"])} or below, no growth share from {pct(G["share"][0])} to {pct(G["share"][-1])} reaches it. At {tenths(th["tg_first"])} it takes a growth share of at least {share_pct(th["share_first"])}, and at {tenths(G["tg"][-1])} at least {share_pct(th["share_top"])}.</p>
<p class="wb">Change a driver yourself: <a href="{WORKBOOK}" download>{WORKBOOK}</a> is the same valuation with live formulas. The yellow cells on its Inputs sheet include terminal growth for each reading and the maintenance growth share, and both readings follow.</p>
</section>
</div>

<section class="desk-sec" aria-labelledby="where-the-gap-goes">
<h2 id="where-the-gap-goes">Where the {money(total)} goes</h2>
<p>A bridge from one reading to the other. The two readings change two drivers at once, so each step below is the average of moving it first and moving it second.</p>
<ol class="wf" aria-label="Bridge from the maintenance reading to the expansion reading, per share">
{chr(10).join(wf)}
</ol>
{W.axis()}
<ul class="desk-legend" aria-hidden="true"><li><i class="lpx"></i>close {money(P)}</li></ul>
<p>The order matters because the drivers compound. The growth share is worth {money(sp["share2"])} at {pct(M["growth"])} terminal growth and {money(sp["share3"])} at {pct(E["growth"])}; terminal growth is worth {money(sp["growth0"])} at a {pct(M["share"])} growth share and {money(sp["growthN"])} at {pct(n)}. The {money(sp["interaction"])} between the two orders is that interaction, and averaging the orders splits it evenly.</p>
<div class="desk-scroll"><table class="desk-orders">
<caption>The bridge in both orders, per share</caption>
<thead><tr><th scope="col">Order</th><th scope="col">Growth share</th><th scope="col">Terminal growth</th><th scope="col">Published share</th><th scope="col">Total</th></tr></thead>
<tbody>
<tr><th scope="row">Share first</th><td>{plus(sp["share2"])}<small>at {pct(M["growth"])}</small></td><td>{plus(sp["growthN"])}<small>at {pct(n)}</small></td><td>{plus(sp["adj"])}</td><td>{money(total)}</td></tr>
<tr><th scope="row">Growth first</th><td>{plus(sp["share3"])}<small>at {pct(E["growth"])}</small></td><td>{plus(sp["growth0"])}<small>at {pct(M["share"])}</small></td><td>{plus(sp["adj"])}</td><td>{money(total)}</td></tr>
<tr class="avg"><th scope="row">Average</th><td>{money2(s_avg2)}</td><td>{money2(g_avg2)}</td><td>{money(sp["adj"])}</td><td>{money(total)}</td></tr>
</tbody>
</table></div>
</section>

<section class="desk-sec" aria-labelledby="what-the-desk-cannot-show">
<h2 id="what-the-desk-cannot-show">What the desk cannot show</h2>
<ul class="desk-limits">
<li><b>The stored lattice is still one discount rate.</b> The tornado, the bridge and the scenario grid are stored at {pct(m["wacc"])}. The regression behind its beta gives an interval of {m["beta"]["low"]} to {m["beta"]["high"]}, which puts the cost of equity anywhere from {pct(m["beta"]["coe_low"])} to {pct(m["beta"]["coe_high"])}. The discount-rate section below recomputes the two published readings, and the ranking of the two levers, at those bounds. Run backwards, the close needs a discount rate of {pct(E["implied_wacc"])} under the expansion reading and {pct(M["implied_wacc"])} under the maintenance reading.</li>
<li><b>The forecast drivers.</b> Sales growth, margin, lease cost and working capital are held as published in both readings. The record does not vary them, so the desk does not rank them.</li>
<li><b>Grid points only.</b> A scenario reads stored cells, in steps of a tenth of a point of terminal growth and {sstep} points of growth share, and at the {pct(m["path"]["share"])} the published reading rounds to; no value between them is printed.</li>
<li><b>No company budget.</b> Dollarama does not publish a store-level plan or a management budget in the audited statements this desk reads. The plan below is the valuation model&#8217;s own forecast, labelled as modelled. The actuals are the two filed years, with the 52-week and 53-week mismatch left visible.</li>
</ul>
</section>

<section class="desk-sec" aria-labelledby="the-recorded-grid">
<h2 id="the-recorded-grid">The recorded grid</h2>
<p>On the stored grid, a tenth of a point of terminal growth is worth {money(st["tg_lo"])} to {money(st["tg_hi"])} a share, and {sstep} points of growth share {money(st["share_lo"])} to {money(st["share_hi"])}.</p>
<div class="desk-scroll"><table class="desk-grid">
<caption>Value per share by terminal growth and growth share, and the growth share at which the close of {money(P)} is reached. Values at or above the close are set in heavier type.</caption>
<thead><tr><th scope="col">Terminal growth</th>{heads}<th scope="col">Reaches the close at</th></tr></thead>
<tbody>
{chr(10).join(grid_rows)}
</tbody>
</table></div>
</section>

{fpa_html}
<p class="desk-src">Read from <a href="content/valuation-output.json">content/valuation-output.json</a>, which <a href="build/valuation.py">build/valuation.py</a> writes from the audited filing in <a href="content/valuation-inputs.json">content/valuation-inputs.json</a>, and laid out by <a href="build/desk.py">build/desk.py</a>. Filed actuals and store counts come from that harvest. The modelled plan and the discount-rate bounds are recomputed by the same valuation engine. The script on this page reads the stored lattice; on every build it is run outside the browser and {n_par} figures must agree with the build to the cent, the bridge must equal the one the valuation recorded, and every reading must match <a href="{SIBLING}">the valuation page</a>.</p>
</article>
<script type="application/json" id="desk-model">{data}</script>
<script id="desk-engine">
{ENGINE}
</script>
<script>
{UI}
</script>
</div>
</main>"""
    return body


# figures this page prints that the valuation page prints too, so a reader
# who opens both reads the same number in both; check 46 holds each one
def shared_figures(m=None):
    m = m or model()
    sp = split(m)
    out = [m["expansion"]["cca"], m["maintenance"]["cca"], m["price"], sp["total"],
           sp["share2"], sp["share3"], sp["growth0"], sp["growthN"], sp["adj"]]
    for x2 in (sp["share_x2"], sp["growth_x2"]):
        if x2 % 2 == 0:
            out.append(x2 // 2)
    return [money(c) for c in out]


SHELL_HEAD = """<!DOCTYPE html>
<html lang="en-CA">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>The Dollarama desk</title>
<meta name="author" content="Leesharam Alexander Rajcoomar">
<link rel="preload" href="InterVariable-sub.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="site.css">
<style>%s</style>
<script>
(function(){try{var t=localStorage.getItem('theme');if(t)document.documentElement.setAttribute('data-theme',t);}catch(e){}
document.documentElement.className+=' js';})();
</script>
<!--__meta--><!--/__meta-->
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="top"></header>
"""

SHELL_FOOT = """
<!--__foot--><!--/__foot-->
<!--__tail--><!--/__tail-->
<script src="site.js" defer></script>
</body>
</html>
"""

_MAIN = re.compile(r"<main id=\"main\">.*?</main>", re.S)
_STYLE = re.compile(r"<style>\n/\* The desk\..*?</style>", re.S)


def stale():
    """What of the finished page is no longer what this module writes: a change
    made here and never carried to the page is a change no reader gets."""
    # the surface beside the answer is the build's (build/opened.py)
    text = opened.strip(open(OUT, encoding="utf-8").read())
    style, main = _STYLE.search(text), _MAIN.search(text)
    return [name for name, same in (("its style", style and style.group(0) == "<style>" + CSS + "</style>"),
                                    ("its main part", main and main.group(0) == render(model()))) if not same]


def write():
    """Write the page, or, once the build has dressed it, replace only what
    this module owns: the desk's style block and the main element. The
    head, foot and tail the build writes are left as they are, so a second
    run of either the build or this module rewrites nothing."""
    m = model()
    main = render(m)
    if os.path.exists(OUT):
        text = open(OUT, encoding="utf-8").read()
        if not (_MAIN.search(text) and _STYLE.search(text)):
            raise SystemExit("desk: %s has no main element or desk style to replace" % OUT)
        new = _STYLE.sub(lambda _: "<style>" + CSS + "</style>", text, count=1)
        new = _MAIN.sub(lambda _: main, new, count=1)
    else:
        new = SHELL_HEAD % CSS + main + SHELL_FOOT
    if not os.path.exists(OUT) or new != open(OUT, encoding="utf-8").read():
        open(OUT, "w", encoding="utf-8").write(new)
        print("desk: wrote %s" % os.path.relpath(OUT, ROOT))
    else:
        print("desk: %s already current" % os.path.relpath(OUT, ROOT))
    print("desk: %d figures for the engine to match" % leaves(parity(m)))


if __name__ == "__main__":
    write()
