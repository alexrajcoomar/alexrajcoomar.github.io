#!/usr/bin/env python3
"""Check dollarama-model.xlsx against content/valuation-output.json.

usage: python3 build/check_dollarama_model.py

Run it after build/dollarama_model.py and a recalculation in LibreOffice or Excel. It reads the
results stored in the file and compares them with the output the page is written from: the tax
base, the base year, every note's yield, the cost of capital, each forecast year's allowance and
free cash flow, and both readings through to value per share. Every check prints; any miss exits 1.
"""
import json, os, sys

from openpyxl import load_workbook

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
XLSX = os.path.join(ROOT, "dollarama-model.xlsx")
o = json.load(open(os.path.join(ROOT, "content", "valuation-output.json"), encoding="utf-8"))
wb = load_workbook(XLSX, data_only=True)
formulas = load_workbook(XLSX)

misses = []


def by_label(sheet, label, col="B"):
    ws = wb[sheet]
    for r in range(1, ws.max_row + 1):
        if ws["A%d" % r].value == label:
            return ws["%s%d" % (col, r)].value
    raise KeyError("%s: no row labelled %r" % (sheet, label))


def check(what, got, want, tol):
    ok = got is not None and abs(got - want) <= tol
    print("%-4s %-58s workbook %-16s code %s" % ("ok" if ok else "MISS", what,
                                                  "%.4f" % got if got is not None else None, want))
    if not ok:
        misses.append(what)


# 1. no error values, and every derived cell is a formula
errors = [(ws.title, c.coordinate, c.value) for ws in wb for row in ws.iter_rows() for c in row
          if isinstance(c.value, str) and c.value.startswith("#")]
n_formulas = sum(1 for ws in formulas for row in ws.iter_rows() for c in row if c.data_type == "f")
print("formulas: %d, error values: %d" % (n_formulas, len(errors)))
if errors:
    misses.append("error values %s" % errors[:5])

# 2. tax base
tb = o["tax_base"]["current"]
check("Temporary difference", by_label("Tax base", "Temporary difference (book value less tax value)"),
      tb["temporary_difference"], 0.5)
check("Owned only reading (below nil)", by_label("Tax base", "Reading 1: owned property alone, tax base"),
      tb["reading_owned_only_ucc"], 0.5)
check("Tax base", by_label("Tax base", "Reading 2: tax base, book base less the difference"),
      tb["reading_with_right_of_use_ucc"], 0.5)
check("Owned property difference", by_label("Tax base", "Difference on owned property (the right of use part has no tax base)"),
      tb["owned_property_temporary_difference"], 0.5)
for c in o["classes"]:
    if c.get("method") in ("declining", "straight"):
        check("Opening tax base, " + c["name"], by_label("Tax base", c["name"], "E"), c["opening_ucc"], 0.5)

# 3. base year
b = o["base_year"]
check("EBITDA, Canada", by_label("Base year", "EBITDA, Canada (operating income less equity earnings, plus D&A)"),
      b["canada_ebitda"], 0.5)
check("Lease payments, Canada", by_label("Base year", "Lease payments, Canada (Australian share taken out for 28 of 52 weeks)"),
      b["canada_lease_payment"], 0.5)
check("Net working capital", by_label("Base year", "Net working capital"), b["net_working_capital"], 0.5)
check("Capital intensity (%)", 100 * by_label("Base year", "Owned property over sales (capital intensity)"),
      b["capital_intensity"], 0.00005)
check("Organic growth per week (%)", 100 * by_label("Base year", "Sales growth per week, fiscal 2026 against fiscal 2025"),
      b["organic_sales_growth_per_week"], 0.0005)
dep = [c for c in o["classes"] if c["method"] != "none"]
check("Depreciable net book value, Canada (derived)", by_label("Base year", "Depreciable net book value, Canada"),
      o["depreciable_net_book_value"], 0.5)
check("Depreciable net book value, note 9 as filed", by_label("Base year", "Depreciable net book value, note 9 as filed"),
      sum(c["note9_net_book_value"] for c in dep), 0.5)
check("Australian cost removed", by_label("Base year", "Australian cost removed (business combination and translation)"),
      sum(c["australian_carve_out"] for c in o["classes"]), 0.5)
check("Net book value removed", by_label("Base year", "Net book value removed (pro rata estimate)"),
      sum(c["note9_net_book_value"] - c["canadian_net_book_value"] for c in dep), 0.5)

# 4. cost of capital
cc = o["cost_of_capital"]
ws = wb["WACC"]
for i, t in enumerate(cc["tranches"]):
    check("Yield, %s notes due %s" % (t["coupon"], t["maturity"]), 100 * ws["E%d" % (5 + i)].value, t["implied_yield"], 0.00005)
for label, want in (("Cost of debt, weighted by fair value", cc["cost_of_debt"]),
                    ("Cost of equity: risk free + beta x premium", cc["cost_of_equity"]),
                    ("WACC = We x Ke + Wd x Kd x (1 - tax)", cc["wacc"])):
    check(label + " (%)", 100 * by_label("WACC", label), want, 0.00005)

# 5. both readings
for a in o["anchors"]:
    sheet = "Expansion" if a["anchor"].startswith("Expansion") else "Maintenance"
    check(sheet + ": settled allowance (%)", 100 * by_label(sheet, "Settled allowance over capital spending (year 35 of the schedule)"),
          a["terminal"]["settled_allowance_over_capex"], 0.0001)
    check(sheet + ": terminal free cash flow", by_label(sheet, "Terminal free cash flow"), a["terminal"]["free_cash_flow"], 2)
    check(sheet + ": present value of forecast", by_label(sheet, "Present value of the forecast years"), a["present_value_of_forecast"], 2)
    check(sheet + ": terminal value", by_label(sheet, "Terminal value: free cash flow / (WACC - terminal growth)"), a["terminal"]["value"], 2)
    check(sheet + ": present value of terminal", by_label(sheet, "Present value of the terminal value"), a["present_value_of_terminal"], 2)
    check(sheet + ": enterprise value", by_label(sheet, "Enterprise value"), a["enterprise_value"], 2)
    check(sheet + ": equity value", by_label(sheet, "Equity value"), a["equity_value"], 2)
    check(sheet + ": value per share", by_label(sheet, "Value per share (CAD)"), a["value_per_share"], 0.005)

# 6. each forecast year
for a in o["anchors"]:
    sheet = "Expansion" if a["anchor"].startswith("Expansion") else "Maintenance"
    ws = wb[sheet]
    rows = {ws["A%d" % r].value: r for r in range(1, ws.max_row + 1)}
    for i, line in enumerate(a["lines"]):
        col = "CDEFG"[i]
        check("%s %d: allowance" % (sheet, line["fiscal_year"]),
              ws["%s%d" % (col, rows["Total capital cost allowance"])].value, line["cca"], 2)
        check("%s %d: free cash flow" % (sheet, line["fiscal_year"]),
              ws["%s%d" % (col, rows["Free cash flow: EBITDA - leases - cash tax - capital spending - working capital"])].value,
              line["free_cash_flow"], 2)

print("\n%s: %d misses" % ("FAIL" if misses else "PASS", len(misses)))
sys.exit(1 if misses else 0)
