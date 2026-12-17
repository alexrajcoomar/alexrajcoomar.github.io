#!/usr/bin/env python3
"""Write dollarama-model.xlsx: the Dollarama valuation of canadian-dcf-cca.html as a live workbook.

usage: python3 build/dollarama_model.py

It reads content/valuation-inputs.json for every filing figure and content/valuation-output.json
for the beta and the declared assumptions, and writes the method of build/valuation.py as Excel
formulas, so changing an input (a rate, the terminal growth, the growth share) moves the whole
model. The beta is the one input taken from the output, because it is a regression on weekly
returns that a cell formula cannot redo.

openpyxl writes formulas without their results. Recalculate the file once in LibreOffice or Excel
so the stored results are there for a reader whose viewer does not calculate, then run
build/check_dollarama_model.py, which compares the stored results with valuation-output.json.
Not part of the CI build: it needs openpyxl and a spreadsheet engine. Rerun it whenever
valuation.py or the inputs change.
"""
import json, os

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as L

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "dollarama-model.xlsx")
d = json.load(open(os.path.join(ROOT, "content", "valuation-inputs.json"), encoding="utf-8"))
o = json.load(open(os.path.join(ROOT, "content", "valuation-output.json"), encoding="utf-8"))

FONT = "Arial"
BLUE = Font(name=FONT, color="0000FF")
BLACK = Font(name=FONT)
GREEN = Font(name=FONT, color="008000")
BOLD = Font(name=FONT, bold=True)
HEAD = Font(name=FONT, bold=True, size=12)
YELLOW = PatternFill("solid", fgColor="FFFF00")
NUM = '#,##0;(#,##0);"-"'
NUM1 = '#,##0.0;(#,##0.0);"-"'
PCT = '0.00%;(0.00%);"-"'
PCT4 = '0.0000%'
DOL = '$#,##0.00;($#,##0.00);"-"'
MULT = '0.0000'

wb = Workbook()


def style_sheet(ws, widths):
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[L(i)].width = w


def put(ws, ref, value, font=BLACK, fmt=None, fill=None):
    c = ws[ref]
    c.value = value
    c.font = font
    if fmt:
        c.number_format = fmt
    if fill:
        c.fill = fill
    return c


# ----------------------------------------------------------------- Read me --
rm = wb.active
rm.title = "Read me"
style_sheet(rm, [110])
anchors = {a["anchor"]: a for a in o["anchors"]}
lines = [
    ("Dollarama, Canadian business: the two readings as a live model", HEAD),
    ("", None),
    ("A companion to the page canadian-dcf-cca.html on alexrajcoomar.net. It rebuilds the page's valuation from the same "
     "filing figures (content/valuation-inputs.json in the site's repository) by the same method (build/valuation.py), "
     "and its results are checked against the page's own.", None),
    ("Every figure is in CAD thousands unless the label says per share. Every derived cell is a formula, so changing an "
     "input moves the whole model.", None),
    ("", None),
    ("Colours: blue text = an input typed from the filing or declared; black = a formula; green = a formula that reads another "
     "sheet; yellow fill = the assumptions most worth changing (terminal growth, growth share, risk premium, beta).", None),
    ("", None),
    ("Sheets, in the order to open them:", BOLD),
    ("1. Tax base: from the deferred tax liability of note 16(b) to the tax base, and the split of the gap across the CCA classes.", None),
    ("2. WACC: the cost of debt solved from each note's fair value (RATE), the cost of equity from the beta, and the weights at the "
     "year-end price.", None),
    ("3. Expansion and 4. Maintenance: the two readings. Five forecast years, then the schedule run on 30 more years so the "
     "allowance settles, then the terminal value, enterprise value, equity and value per share.", None),
    ("5. Base year: the Canadian base (sales, EBITDA, leases, working capital, the property rows with the Australian business taken out).", None),
    ("6. Inputs: every figure from the filing, with its note and page.", None),
    ("", None),
    ("With the inputs as published, the two readings are %s (expansion) and %s (maintenance) a share, the same as the page." % (
         "$%.2f" % anchors["Expansion reading"]["value_per_share"],
         "$%.2f" % anchors["Maintenance reading"]["value_per_share"]), None),
    ("", None),
    ("Limits:", BOLD),
    ("- The beta is typed in, not recomputed: it is a regression on weekly returns that a cell formula cannot redo. Its source "
     "line on the Inputs sheet gives the window and the interval.", None),
    ("- The page's comparison of the allowance with book depreciation (the tax effect) and its value grid are not rebuilt "
     "here; they are on the page.", None),
    ("- The Canadian net book values on the Base year sheet are derived, not filed. The Canadian share removes the property "
     "acquired with The Reject Shop on 21 July 2025: for each category, note 9 net book value multiplied by closing cost less "
     "additions from business combination and less foreign currency translation adjustments, divided by closing cost. The note 9 "
     "figures as filed are beside them in column G and on the Inputs sheet, and the cost and net book value removed are lines on "
     "the same sheet. The step assumes the acquired property is depreciated in the same proportion as its category as a whole; "
     "note 9 does not disclose its accumulated depreciation separately.", None),
]
for i, (t, f) in enumerate(lines, 1):
    c = rm.cell(row=i, column=1, value=t)
    c.font = f or BLACK
    c.alignment = Alignment(wrap_text=True, vertical="top")

# ------------------------------------------------------------------ Inputs --
inp = wb.create_sheet("Inputs")
style_sheet(inp, [52, 16, 14, 70])
for col, h in enumerate(["Input", "Value", "Unit", "Source"], 1):
    put(inp, "%s1" % L(col), h, BOLD)
I = {}
row = [2]


def add_input(key, label, value, unit, source, fmt=NUM, key_assumption=False):
    r = row[0]
    put(inp, "A%d" % r, label)
    put(inp, "B%d" % r, value, BLUE, fmt, YELLOW if key_assumption else None)
    put(inp, "C%d" % r, unit)
    put(inp, "D%d" % r, source)
    I[key] = "Inputs!$B$%d" % r
    row[0] += 1


def section(title):
    row[0] += 1
    put(inp, "A%d" % row[0], title, BOLD)
    row[0] += 1


seg = d["segments"]
nop = d["non_operating_and_working_capital"]
tax_note = d["tax_note"]
leases = d["leases_note"]
S = d["share_capital"]

section("Tax")
add_input("tax", "Combined statutory tax rate", tax_note["statutory_rate_combined"]["current"] / 100.0, "rate",
          "Note 16, rate reconciliation, PDF page 45", PCT)
add_input("dtl", "Deferred tax liability on property, plant and equipment", tax_note["deferred_tax_liability_ppe"]["current"],
          "CAD 000", "Note 16(b), PDF page 46")
add_input("rou", "Right of use assets, net book value", leases["right_of_use_assets_net_book_value"]["current"], "CAD 000",
          "Note 8, PDF page 31")
add_input("owned_nbv", "Owned property, plant and equipment, net book value", d["ppe_note"]["total_net_book_value_closing"],
          "CAD 000", "Note 9, PDF page 32")

section("Canadian segment, fiscal 2026 (52 weeks to 1 February 2026)")
add_input("sales", "Sales, Canada", seg["sales"]["canada"], "CAD 000", "Note 21, PDF page 60")
add_input("op_inc", "Operating income, Canada", seg["operating_income"]["canada"], "CAD 000", "Note 21, PDF page 60")
add_input("da_face", "Depreciation and amortisation, Canada", seg["depreciation_and_amortisation_face"]["canada"], "CAD 000",
          "Note 21, PDF page 60")
add_input("da_cos", "Depreciation in cost of sales, Canada", seg["depreciation_and_amortisation_in_cost_of_sales"]["canada"],
          "CAD 000", "Note 21, PDF page 60")
add_input("eq_earn", "Share of net earnings of equity accounted investments",
          -d["income_statement"]["share_of_net_earnings_of_equity_accounted_investments"]["current"], "CAD 000",
          "Statement of net earnings, PDF page 10 (inside operating income, so taken out)")
add_input("rev_prior", "Sales, fiscal 2025 (all Canadian)", d["income_statement"]["revenue"]["prior"], "CAD 000",
          "Statement of net earnings, PDF page 10")
add_input("weeks", "Weeks in fiscal 2026", d["issuer"]["weeks_in_fiscal_year"], "weeks", "Fiscal year label", "0")
add_input("weeks_prior", "Weeks in fiscal 2025", 53, "weeks", "build/valuation.py (a 53 week year)", "0")

section("Leases")
add_input("lease_paid", "Lease payments in the year", -d["cash_flow"]["payments_of_lease_liabilities_principal"]["current"],
          "CAD 000", "Cash flow statement, PDF page 11")
add_input("lease_bc", "Lease liability from the Australian acquisition",
          leases["lease_liability_additions_from_business_combination"]["current"], "CAD 000", "Note 8, PDF page 31")
add_input("lease_total", "Total lease liability", leases["total_lease_liability"]["current"], "CAD 000", "Note 8, PDF page 31")
add_input("au_weeks", "Weeks of Australian trading in the year", 28, "weeks",
          "build/valuation.py (acquired 21 July 2025)", "0")

section("Working capital (year end)")
for k, lab in (("accounts_receivable", "Accounts receivable"), ("prepaid_expenses", "Prepaid expenses"),
               ("inventories", "Inventories"), ("accounts_payable_and_accrued_liabilities", "Accounts payable and accrued"),
               ("income_taxes_payable", "Income taxes payable")):
    add_input(k, lab, nop[k]["current"], "CAD 000", "Statement of financial position, PDF page 8")

section("Capital spending")
add_input("capex", "Additions to property, plant and equipment", -d["cash_flow"]["additions_to_property_plant_and_equipment"]["current"],
          "CAD 000", "Cash flow statement, PDF page 11")

section("Non-operating assets and borrowings")
add_input("cash", "Cash and cash equivalents", d["balance_sheet"]["cash_and_cash_equivalents"]["current"], "CAD 000",
          "Statement of financial position, PDF page 8")
add_input("eq_inv", "Equity accounted investments", nop["equity_accounted_investments"]["current"], "CAD 000",
          "Statement of financial position, PDF page 8")
add_input("deriv", "Derivative on equity accounted investments", nop["derivative_on_equity_accounted_investments"]["current"],
          "CAD 000", "Statement of financial position, PDF page 8")
add_input("au_assets", "Australia, total assets", seg["total_assets"]["australia"], "CAD 000", "Note 21, PDF page 60")
add_input("au_liab", "Australia, total liabilities", seg["total_liabilities"]["australia"], "CAD 000", "Note 21, PDF page 60")
add_input("borrowings", "Borrowings, total carrying amount", d["debt_note"]["total_carrying_amount"], "CAD 000",
          "Note 13, PDF page 38")

section("Shares and price")
add_input("shares", "Shares outstanding at year end", S["shares_outstanding_period_end"]["current"], "shares",
          "Note 14, PDF page 41")
add_input("price", "Share price, last trading day of fiscal 2026", S["share_price_at_fiscal_year_end"]["current"], "CAD",
          "Closing price, not from the filing (Yahoo Finance daily series, per the inputs file)", DOL)

section("Cost of capital assumptions")
A = o["assumed"]
add_input("rf", "Risk free rate", A["risk_free_rate"]["value"] / 100.0, "rate", A["risk_free_rate"]["source"], PCT)
add_input("erp", "Equity risk premium", A["equity_risk_premium"]["value"] / 100.0, "rate",
          "Declared by the analyst. The one unsourced input.", PCT, True)
br = o["cost_of_capital"]["beta_regression"]
add_input("beta", "Equity beta", A["beta"]["value"], "multiple",
          "From build/valuation.py: regression on %d weekly returns, %s to %s; r squared %.1f%%; 95%% interval %.2f to %.2f."
          % (br["observations"], br["from"], br["to"], br["r_squared"] * 100, br["low"], br["high"]), MULT, True)
add_input("ye", "Fiscal year end as a year fraction (1 February 2026)", 2026.085, "year", "build/valuation.py", "0.000")

section("Forecast settings")
add_input("n", "Forecast years", A["forecast_years"]["value"], "years", "Declared in build/valuation.py", "0")
add_input("c13", "Class 13 write-off years", A["class13_write_off_years"]["value"], "years",
          "Derived and rounded in build/valuation.py from the average remaining lease term (7.8 years)", "0")
add_input("first_year", "First forecast fiscal year", 2027, "year", "build/valuation.py", "0")
add_input("first_cal", "Its calendar year, for the first-year CCA rules", 2026, "year", "build/valuation.py", "0")
add_input("tg_exp", "Terminal growth, expansion reading", 0.03, "rate", "Declared in build/valuation.py", PCT, True)
add_input("tg_mnt", "Terminal growth, maintenance reading", 0.02, "rate", "Declared in build/valuation.py", PCT, True)
add_input("g_mnt", "Growth share of capital spending, maintenance reading", 0.0, "share", "Declared: none of it is growth", PCT, True)

# debt tranches
section("Debt: senior notes (note 13, PDF page 38)")
r0 = row[0]
for col, h in enumerate(["Note", "Face", "Coupon", "Maturity year", "Maturity month", "Fair value"], 1):
    put(inp, "%s%d" % (L(col) if col == 1 else ["", "B", "C", "E", "F", "G"][col - 1], r0), h, BOLD)
inp.column_dimensions["E"].width = 14
inp.column_dimensions["F"].width = 14
inp.column_dimensions["G"].width = 14
row[0] += 1
tr_rows = []
for t in d["debt_note"]["tranches"]:
    if t["principal_face_amount"] <= 0:
        continue
    r = row[0]
    put(inp, "A%d" % r, "%.3f%% notes due %s" % (t["coupon_rate"], t["maturity_date"]))
    put(inp, "B%d" % r, t["principal_face_amount"], BLUE, NUM)
    put(inp, "C%d" % r, t["coupon_rate"] / 100.0, BLUE, '0.000%')
    put(inp, "E%d" % r, int(t["maturity_date"][:4]), BLUE, "0")
    put(inp, "F%d" % r, int(t["maturity_date"][5:7]), BLUE, "0")
    put(inp, "G%d" % r, t["fair_value"], BLUE, NUM)
    tr_rows.append(r)
    row[0] += 1
put(inp, "D%d" % r0, "")

# property rows
section("Property, plant and equipment by category (note 9, PDF page 32)")
pr0 = row[0]
heads = ["Category", "Cost, closing", "Australian carve-out", "", "Net book value, as filed", "Depreciation", "Additions",
         "CCA class", "CCA rate", "Method", "First-year rule"]
cols = ["A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K"]
for c, h in zip(cols, heads):
    if h:
        put(inp, "%s%d" % (c, pr0), h, BOLD)
for c in "HIJK":
    inp.column_dimensions[c].width = 14
row[0] += 1
CLASSES = {
    "Buildings and roofs": ("1", 0.04, "declining", "general"),
    "Store and warehouse equipment": ("8", 0.20, "declining", "general"),
    "Computer equipment": ("50", 0.55, "declining", "class50"),
    "Vehicles": ("10", 0.30, "declining", "general"),
    "Leasehold improvements": ("13", None, "straight", "class13"),
    "Land": (None, None, "none", "none"),
    "Work in progress": (None, None, "none", "none"),
}
P = {}
for c in d["ppe_note"]["categories"]:
    r = row[0]
    cls = CLASSES[c["name"]]
    put(inp, "A%d" % r, c["name"])
    put(inp, "B%d" % r, c["cost_closing"], BLUE, NUM)
    put(inp, "C%d" % r, c["transfers"], BLUE, NUM)
    put(inp, "E%d" % r, c["net_book_value_closing"], BLUE, NUM)
    put(inp, "F%d" % r, c["depreciation_charge"], BLUE, NUM)
    put(inp, "G%d" % r, c["additions"], BLUE, NUM)
    put(inp, "H%d" % r, cls[0] or "none", BLUE)
    put(inp, "I%d" % r, cls[1] if cls[1] is not None else 0, BLUE, '0%')
    put(inp, "J%d" % r, cls[2], BLUE)
    put(inp, "K%d" % r, cls[3], BLUE)
    P[c["name"]] = r
    row[0] += 1
prow_first, prow_last = min(P.values()), max(P.values())
row[0] += 1
put(inp, "A%d" % row[0], "The Australian carve-out is the note's transfers column (business combination and translation). "
    "CCA classes, rates and first-year rules are from the Income Tax Regulations, as build/valuation.py sets them.")

# --------------------------------------------------------------- Base year --
by = wb.create_sheet("Base year")
style_sheet(by, [46, 16, 16, 16, 16, 16, 16])
put(by, "A1", "The Canadian base year, fiscal 2026 (CAD 000)", HEAD)
for c, h in zip("ABCDEFG", ["Category", "Canadian cost share", "Canadian net book value (derived)",
                            "Canadian book depreciation", "Depreciable?", "Share of depreciable additions",
                            "Note 9 net book value, as filed"]):
    put(by, "%s3" % c, h, BOLD)
B = {}
rr = 4
for name, ir in P.items():
    put(by, "A%d" % rr, "=Inputs!A%d" % ir, GREEN)
    put(by, "B%d" % rr, "=IF(Inputs!B{0}=0,1,(Inputs!B{0}-Inputs!C{0})/Inputs!B{0})".format(ir), GREEN, '0.0000%')
    put(by, "C%d" % rr, "=Inputs!E%d*B%d" % (ir, rr), GREEN, NUM)
    put(by, "D%d" % rr, "=Inputs!F%d*B%d" % (ir, rr), GREEN, NUM)
    put(by, "E%d" % rr, '=IF(Inputs!J%d="none",0,1)' % ir, GREEN, "0")
    put(by, "G%d" % rr, "=Inputs!E%d" % ir, GREEN, NUM)
    B[name] = rr
    rr += 1
b0, b1 = 4, rr - 1
first_ir = prow_first
for name, r in B.items():
    ir = P[name]
    put(by, "F%d" % r, "=E{0}*Inputs!G{1}/SUMPRODUCT($E${2}:$E${3},Inputs!$G${4}:$G${5})".format(
        r, ir, b0, b1, prow_first, prow_last), GREEN, '0.0000%')
rr += 1
BASE = {}


def base_line(key, label, formula, fmt=NUM, font=BLACK):
    global rr
    put(by, "A%d" % rr, label)
    put(by, "B%d" % rr, formula, font, fmt)
    BASE[key] = "'Base year'!$B$%d" % rr
    rr += 1


base_line("ebitda", "EBITDA, Canada (operating income less equity earnings, plus D&A)",
          "=%s-%s+%s+%s" % (I["op_inc"], I["eq_earn"], I["da_face"], I["da_cos"]), NUM, GREEN)
base_line("lease_ca", "Lease payments, Canada (Australian share taken out for 28 of 52 weeks)",
          "=%s*(1-%s/%s*%s/%s)" % (I["lease_paid"], I["lease_bc"], I["lease_total"], I["au_weeks"], I["weeks"]), NUM, GREEN)
base_line("nwc", "Net working capital", "=%s+%s+%s-%s-%s" % (I["accounts_receivable"], I["prepaid_expenses"], I["inventories"],
                                                             I["accounts_payable_and_accrued_liabilities"], I["income_taxes_payable"]),
          NUM, GREEN)
base_line("book_dep", "Book depreciation, Canada", "=SUM(D%d:D%d)" % (b0, b1))
base_line("dep_nbv", "Depreciable net book value, Canada", "=SUMPRODUCT(C%d:C%d,E%d:E%d)" % (b0, b1, b0, b1))
base_line("all_nbv", "All owned property, Canada", "=SUM(C%d:C%d)" % (b0, b1))
base_line("dep_nbv9", "Depreciable net book value, note 9 as filed", "=SUMPRODUCT(G%d:G%d,E%d:E%d)" % (b0, b1, b0, b1))
base_line("au_cost", "Australian cost removed (business combination and translation)", "=SUM(Inputs!C%d:C%d)" % (prow_first, prow_last))
base_line("au_nbv", "Net book value removed (pro rata estimate)", "=%s-%s" % (BASE["dep_nbv9"], BASE["dep_nbv"]))
base_line("margin", "EBITDA margin", "=%s/%s" % (BASE["ebitda"], I["sales"]), PCT4, GREEN)
base_line("lease_int", "Lease payments over sales", "=%s/%s" % (BASE["lease_ca"], I["sales"]), PCT4, GREEN)
base_line("nwc_int", "Working capital over sales", "=%s/%s" % (BASE["nwc"], I["sales"]), PCT4, GREEN)
base_line("bdr", "Book depreciation rate on the depreciable base", "=%s/%s" % (BASE["book_dep"], BASE["dep_nbv"]), PCT4)
base_line("das", "Depreciable share of additions",
          "=SUMPRODUCT(E{0}:E{1},Inputs!G{2}:G{3})/SUM(Inputs!G{2}:G{3})".format(b0, b1, prow_first, prow_last), PCT4, GREEN)
base_line("organic", "Sales growth per week, fiscal 2026 against fiscal 2025",
          "=(%s/%s)/(%s/%s)-1" % (I["sales"], I["weeks"], I["rev_prior"], I["weeks_prior"]), PCT4, GREEN)
base_line("capex_int", "Capital spending over sales", "=%s/%s" % (I["capex"], I["sales"]), PCT4, GREEN)
base_line("maint_int", "Book depreciation over sales (maintenance intensity)", "=%s/%s" % (BASE["book_dep"], I["sales"]), PCT4, GREEN)
base_line("cap_int", "Owned property over sales (capital intensity)", "=%s/%s" % (BASE["all_nbv"], I["sales"]), PCT4, GREEN)
base_line("g_exp", "Growth share, expansion reading (programme replaces exactly the book charge)",
          "=1-%s/%s" % (BASE["maint_int"], BASE["capex_int"]), PCT4)
base_line("nonop", "Non-operating assets (cash, investments, derivative, Australian net assets)",
          "=%s+%s+%s+(%s-%s)" % (I["cash"], I["eq_inv"], I["deriv"], I["au_assets"], I["au_liab"]), NUM, GREEN)

# ---------------------------------------------------------------- Tax base --
tb = wb.create_sheet("Tax base", 1)
style_sheet(tb, [58, 18, 18, 18, 18])
put(tb, "A1", "From the deferred tax liability to the tax base (CAD 000)", HEAD)
T = {}


def tline(r, key, label, formula, fmt=NUM, font=BLACK):
    put(tb, "A%d" % r, label)
    put(tb, "B%d" % r, formula, font, fmt)
    T[key] = "'Tax base'!$B$%d" % r


tline(3, "dtl", "Deferred tax liability on property, note 16(b)", "=%s" % I["dtl"], NUM, GREEN)
tline(4, "rate", "Divided by the combined statutory rate", "=%s" % I["tax"], PCT, GREEN)
tline(5, "td", "Temporary difference (book value less tax value)", "=B3/B4")
tline(7, "owned", "Owned property, net book value", "=%s" % I["owned_nbv"], NUM, GREEN)
tline(8, "owned_only", "Reading 1: owned property alone, tax base", "=B7-B5")
put(tb, "C8", '=IF(B8<0,"below nil, which a tax base cannot be, so this reading is out","")')
tline(10, "rou", "Right of use assets, net book value", "=%s" % I["rou"], NUM, GREEN)
tline(11, "book_base", "Book base, owned plus right of use", "=B7+B10")
tline(12, "tax_base", "Reading 2: tax base, book base less the difference", "=B11-B5")
tb["A12"].font = BOLD
tb["B12"].font = BOLD
tline(14, "td_owned", "Difference on owned property (the right of use part has no tax base)", "=B5-B10")
put(tb, "A16", "The owned difference split across the depreciable classes, in proportion to the derived Canadian net book value", BOLD)
for c, h in zip("ABCDE", ["Category", "Canadian net book value (derived)", "Weight", "Share of difference", "Opening tax base (UCC)"]):
    put(tb, "%s17" % c, h, BOLD)
UCC = {}
r = 18
for name, brow in B.items():
    put(tb, "A%d" % r, "='Base year'!A%d" % brow, GREEN)
    put(tb, "B%d" % r, "='Base year'!C%d*'Base year'!E%d" % (brow, brow), GREEN, NUM)
    UCC[name] = r
    r += 1
u0, u1 = 18, r - 1
for name, ur in UCC.items():
    put(tb, "C%d" % ur, "=B%d/SUM($B$%d:$B$%d)" % (ur, u0, u1), BLACK, '0.00%')
    put(tb, "D%d" % ur, "=$B$14*C%d" % ur, BLACK, NUM)
    put(tb, "E%d" % ur, "=B%d-D%d" % (ur, ur), BLACK, NUM)
put(tb, "A%d" % (r), "Total", BOLD)
put(tb, "B%d" % r, "=SUM(B%d:B%d)" % (u0, u1), BOLD, NUM)
put(tb, "D%d" % r, "=SUM(D%d:D%d)" % (u0, u1), BOLD, NUM)
put(tb, "E%d" % r, "=SUM(E%d:E%d)" % (u0, u1), BOLD, NUM)
T["ucc_total"] = "'Tax base'!$E$%d" % r
put(tb, "A%d" % (r + 2), "Land and work in progress carry no difference: land is never written down, and neither basis has "
    "started on work in progress. How the difference is split is a judgment, not a disclosure.")

# -------------------------------------------------------------------- WACC --
wc = wb.create_sheet("WACC", 2)
style_sheet(wc, [44, 16, 16, 16, 16, 16])
put(wc, "A1", "The discount rate", HEAD)
put(wc, "A3", "Cost of debt: each note's yield from its fair value", BOLD)
for c, h in zip("ABCDEF", ["Note", "Years to maturity", "Periods used", "Coupon payment", "Implied yield", "Fair value x yield"]):
    put(wc, "%s4" % c, h, BOLD)
r = 5
for ir in tr_rows:
    put(wc, "A%d" % r, "=Inputs!A%d" % ir, GREEN)
    put(wc, "B%d" % r, "=MAX(0.5,Inputs!E{0}+Inputs!F{0}/12-{1})".format(ir, I["ye"]), GREEN, "0.00")
    put(wc, "C%d" % r, "=MAX(1,ROUND(B%d,0))" % r, BLACK, "0")
    put(wc, "D%d" % r, "=Inputs!B%d*Inputs!C%d" % (ir, ir), GREEN, NUM)
    put(wc, "E%d" % r, "=RATE(C{0},D{0},-Inputs!G{1},Inputs!B{1})".format(r, ir), GREEN, PCT4)
    put(wc, "F%d" % r, "=Inputs!G%d*E%d" % (ir, r), GREEN, NUM1)
    r += 1
t0, t1 = 5, r - 1
W = {}


def wline(r, key, label, formula, fmt, font=BLACK):
    put(wc, "A%d" % r, label)
    put(wc, "B%d" % r, formula, font, fmt)
    W[key] = "WACC!$B$%d" % r


base_r = r + 1
wline(base_r, "kd", "Cost of debt, weighted by fair value",
      "=SUM(F{0}:F{1})/SUMPRODUCT(Inputs!G{2}:G{3})".format(t0, t1, tr_rows[0], tr_rows[-1]), PCT4, GREEN)
wline(base_r + 2, "ke", "Cost of equity: risk free + beta x premium", "=%s+%s*%s" % (I["rf"], I["beta"], I["erp"]), PCT4, GREEN)
wline(base_r + 4, "mcap", "Market capitalisation (CAD 000)", "=%s*%s/1000" % (I["shares"], I["price"]), NUM, GREEN)
wline(base_r + 5, "debt", "Borrowings (CAD 000)", "=%s" % I["borrowings"], NUM, GREEN)
wline(base_r + 6, "we", "Weight of equity", "=B%d/(B%d+B%d)" % (base_r + 4, base_r + 4, base_r + 5), PCT4)
wline(base_r + 7, "wd", "Weight of debt", "=B%d/(B%d+B%d)" % (base_r + 5, base_r + 4, base_r + 5), PCT4)
wline(base_r + 8, "tax", "Tax rate", "=%s" % I["tax"], PCT, GREEN)
wline(base_r + 10, "wacc", "WACC = We x Ke + Wd x Kd x (1 - tax)",
      "=B{0}*B{1}+B{2}*B{3}*(1-B{4})".format(base_r + 6, base_r + 2, base_r + 7, base_r, base_r + 8), PCT4)
wc["A%d" % (base_r + 10)].font = BOLD
wc["B%d" % (base_r + 10)].font = BOLD
put(wc, "A%d" % (base_r + 12), "The note with no face amount (the credit facility) is left out. RATE solves the same equation "
    "as build/valuation.py's bisection: whole periods, annual coupons, face repaid at maturity.")


# ----------------------------------------------------------------- Readings --
DECL = ["Buildings and roofs", "Store and warehouse equipment", "Computer equipment", "Vehicles"]
NY = 35          # 5 forecast years and 30 more so the allowance settles


def reading(title, tg_ref, g_ref, sheet_name):
    ws = wb.create_sheet(sheet_name)
    ws.column_dimensions["A"].width = 50
    ws.column_dimensions["B"].width = 14
    for j in range(NY):
        ws.column_dimensions[L(3 + j)].width = 12
    put(ws, "A1", title + " (CAD 000)", HEAD)
    put(ws, "A3", "Terminal growth")
    put(ws, "B3", "=%s" % tg_ref, GREEN, PCT)
    put(ws, "A4", "Growth share of the fiscal 2026 capital programme")
    put(ws, "B4", "=%s" % g_ref, GREEN, PCT4)
    put(ws, "A5", "Terminal capital spending over sales: (1 - growth share) x capex intensity + terminal growth x capital intensity")
    put(ws, "B5", "=(1-B4)*%s+B3*%s" % (BASE["capex_int"], BASE["cap_int"]), GREEN, PCT4)
    C = lambda j: L(3 + j)           # column of year j (0 based)
    last = C(NY - 1)
    R = {}
    rr = 7

    def lab(key, label, bold=False):
        nonlocal rr
        put(ws, "A%d" % rr, label, BOLD if bold else BLACK)
        R[key] = rr
        rr += 1
        return R[key]

    lab("t", "Year of the schedule", True)
    put(ws, "B%d" % R["t"], "Base", BOLD)
    lab("fy", "Fiscal year")
    lab("cal", "Calendar year (sets the first-year CCA rules)")
    lab("g", "Sales growth (fades to terminal over the forecast, then terminal)")
    lab("sales", "Sales")
    lab("adds", "Capital spending (additions)")
    put(ws, "B%d" % R["sales"], "=%s" % I["sales"], GREEN, NUM)
    for j in range(NY):
        c = C(j)
        put(ws, "%s%d" % (c, R["t"]), j + 1, BOLD, "0")
        put(ws, "%s%d" % (c, R["fy"]), "=%s+%s%d-1" % (I["first_year"], c, R["t"]), GREEN, "0")
        put(ws, "%s%d" % (c, R["cal"]), "=%s+%s%d-1" % (I["first_cal"], c, R["t"]), GREEN, "0")
        put(ws, "%s%d" % (c, R["g"]), "=IF({c}{t}<={n},{o}+($B$3-{o})*{c}{t}/{n},$B$3)".format(
            c=c, t=R["t"], n=I["n"], o=BASE["organic"]), GREEN, PCT4)
        prev = L(2 + j)
        put(ws, "%s%d" % (c, R["sales"]), "=%s%d*(1+%s%d)" % (prev, R["sales"], c, R["g"]), BLACK, NUM)
        put(ws, "%s%d" % (c, R["adds"]), "=%s%d*IF(%s%d<=%s,%s,$B$5)" % (c, R["sales"], c, R["t"], I["n"], BASE["capex_int"]),
            GREEN, NUM)
    rr += 1
    lab("cca_head", "Capital cost allowance by class", True)
    cca_rows = []
    for name in DECL:
        ir, br_ = P[name], B[name]
        put(ws, "A%d" % rr, "=Inputs!A%d&\", class \"&Inputs!H%d&\" at \"&TEXT(Inputs!I%d,\"0%%\")" % (ir, ir, ir), GREEN, None)
        ws["A%d" % rr].font = Font(name=FONT, bold=True, color="008000")
        rr += 1
        ra, rf, rc, rcl = rr, rr + 1, rr + 2, rr + 3
        put(ws, "A%d" % ra, "  Additions (depreciable share of spending, in the fiscal 2026 mix)")
        put(ws, "A%d" % rf, "  First-year factor (Reg. 1100(2); reaccelerated to 2033, Reg. 1104(4.01))")
        put(ws, "A%d" % rc, "  Allowance claimed")
        put(ws, "A%d" % rcl, "  Closing tax base (opening in column B)")
        put(ws, "B%d" % rcl, "='Tax base'!E%d" % UCC[name], GREEN, NUM)
        rule = "Inputs!$K$%d" % ir
        for j in range(NY):
            c, prev = C(j), L(2 + j)
            put(ws, "%s%d" % (c, ra), "=%s%d*%s*'Base year'!$F$%d" % (c, R["adds"], BASE["das"], br_), GREEN, NUM)
            put(ws, "%s%d" % (c, rf), ('=IF({r}="general",IF({c}{cal}<2030,1.5,IF({c}{cal}<2034,1,0.5)),IF({r}="class50",'
                                       'IF({c}{cal}<2027,1+9/11,IF({c}{cal}<2034,1,0.5)),0))').format(r=rule, c=c, cal=R["cal"]), GREEN, "0.0000")
            put(ws, "%s%d" % (c, rc), "=MIN(Inputs!$I${ir}*({p}{cl}+{c}{f}*{c}{a}),{p}{cl}+{c}{a})".format(
                ir=ir, p=prev, cl=rcl, c=c, f=rf, a=ra), GREEN, NUM)
            put(ws, "%s%d" % (c, rcl), "=%s%d+%s%d-%s%d" % (prev, rcl, c, ra, c, rc), BLACK, NUM)
        cca_rows.append(rc)
        rr += 5
    # Class 13
    name = "Leasehold improvements"
    ir, br_ = P[name], B[name]
    put(ws, "A%d" % rr, "=Inputs!A%d&\", class 13, straight line over \"&%s&\" years\"" % (ir, I["c13"]), GREEN)
    ws["A%d" % rr].font = Font(name=FONT, bold=True, color="008000")
    rr += 1
    ra, rf, rc, rcl = rr, rr + 1, rr + 2, rr + 3
    put(ws, "A%d" % ra, "  Additions (each year's additions are a new tranche)")
    put(ws, "A%d" % rf, "  First-year factor on that year's tranche (Reg. 1100(1)(b)(i))")
    put(ws, "A%d" % rc, "  Allowance: the fall in the opening pool and in every tranche still running")
    put(ws, "A%d" % rcl, "  Closing tax base (opening in column B)")
    put(ws, "B%d" % rcl, "='Tax base'!E%d" % UCC[name], GREEN, NUM)
    K = I["c13"]
    for j in range(NY):
        c, prev = C(j), L(2 + j)
        rng_a = "$C${0}:{1}{0}".format(ra, c)
        rng_f = "$C${0}:{1}{0}".format(rf, c)
        rng_t = "$C${0}:{1}{0}".format(R["t"], c)
        put(ws, "%s%d" % (c, ra), "=%s%d*%s*'Base year'!$F$%d" % (c, R["adds"], BASE["das"], br_), GREEN, NUM)
        put(ws, "%s%d" % (c, rf), '=IF({c}{cal}<2030,1.5,IF({c}{cal}<2034,1,0.5))'.format(c=c, cal=R["cal"]), GREEN, "0.0000")
        left = "(1-({f}+{c}{t}-{rt})/{K})".format(f=rng_f, c=c, t=R["t"], rt=rng_t, K=K)
        put(ws, "%s%d" % (c, rcl), ("=$B${cl}*MAX(0,1-{c}{t}/{K})+SUMPRODUCT({ra},({left}>0)*{left})").format(
            cl=rcl, c=c, t=R["t"], K=K, ra=rng_a, left=left), GREEN, NUM)
        put(ws, "%s%d" % (c, rc), "=%s%d+%s%d-%s%d" % (prev, rcl, c, ra, c, rcl), BLACK, NUM)
    cca_rows.append(rc)
    rr += 5
    lab("cca", "Total capital cost allowance", True)
    lab("ucc", "Total closing tax base")
    for j in range(NY):
        c = C(j)
        put(ws, "%s%d" % (c, R["cca"]), "=" + "+".join("%s%d" % (c, x) for x in cca_rows), BOLD, NUM)
        put(ws, "%s%d" % (c, R["ucc"]), "=" + "+".join("%s%d" % (c, x + 1) for x in cca_rows[:-1]) + "+%s%d" % (c, cca_rows[-1] + 1),
            BLACK, NUM)
    rr += 1
    lab("book_head", "Book base rolled forward beside it", True)
    lab("bdep", "Book depreciation (rate x opening book base)")
    lab("bb", "Closing depreciable book base (opening in column B)")
    put(ws, "B%d" % R["bb"], "=%s" % BASE["dep_nbv"], GREEN, NUM)
    for j in range(NY):
        c, prev = C(j), L(2 + j)
        put(ws, "%s%d" % (c, R["bdep"]), "=%s*%s%d" % (BASE["bdr"], prev, R["bb"]), GREEN, NUM)
        put(ws, "%s%d" % (c, R["bb"]), "=%s%d+%s%d*%s-%s%d" % (prev, R["bb"], c, R["adds"], BASE["das"], c, R["bdep"]), GREEN, NUM)
    rr += 1
    lab("fc_head", "Free cash flow, forecast years", True)
    lab("ebitda", "EBITDA")
    lab("lease", "Lease payments (deducted in full for tax)")
    lab("taxable", "Taxable income: EBITDA less leases less the allowance")
    lab("ctax", "Cash tax")
    lab("dnwc", "Increase in working capital")
    lab("fcf", "Free cash flow: EBITDA - leases - cash tax - capital spending - working capital", True)
    lab("df", "Discount factor at the WACC")
    lab("pv", "Present value")
    for j in range(5):
        c, prev = C(j), L(2 + j)
        put(ws, "%s%d" % (c, R["ebitda"]), "=%s%d*%s" % (c, R["sales"], BASE["margin"]), GREEN, NUM)
        put(ws, "%s%d" % (c, R["lease"]), "=%s%d*%s" % (c, R["sales"], BASE["lease_int"]), GREEN, NUM)
        put(ws, "%s%d" % (c, R["taxable"]), "=%s%d-%s%d-%s%d" % (c, R["ebitda"], c, R["lease"], c, R["cca"]), BLACK, NUM)
        put(ws, "%s%d" % (c, R["ctax"]), "=%s*%s%d" % (I["tax"], c, R["taxable"]), GREEN, NUM)
        put(ws, "%s%d" % (c, R["dnwc"]), "=%s*(%s%d-%s%d)" % (BASE["nwc_int"], c, R["sales"], prev, R["sales"]), GREEN, NUM)
        put(ws, "%s%d" % (c, R["fcf"]), "=%s%d-%s%d-%s%d-%s%d-%s%d" % (c, R["ebitda"], c, R["lease"], c, R["ctax"], c, R["adds"],
                                                                     c, R["dnwc"]), BOLD, NUM)
        put(ws, "%s%d" % (c, R["df"]), "=1/(1+%s)^%s%d" % (W["wacc"], c, R["t"]), GREEN, "0.0000")
        put(ws, "%s%d" % (c, R["pv"]), "=%s%d*%s%d" % (c, R["fcf"], c, R["df"]), BLACK, NUM)
    rr += 1
    lab("tv_head", "Terminal year (fiscal 2032) and value", True)
    G5 = C(4)
    V = {}

    def tv(key, label, formula, fmt=NUM, font=BLACK):
        nonlocal rr
        put(ws, "A%d" % rr, label, BOLD if font is BOLD else BLACK)
        put(ws, "B%d" % rr, formula, font, fmt)
        V[key] = "B%d" % rr
        rr += 1

    tv("s", "Sales", "=%s%d*(1+B3)" % (G5, R["sales"]))
    tv("e", "EBITDA", "=%s*%s" % (V["s"], BASE["margin"]), NUM, GREEN)
    tv("l", "Lease payments", "=%s*%s" % (V["s"], BASE["lease_int"]), NUM, GREEN)
    tv("k", "Capital spending", "=%s*B5" % V["s"])
    tv("set", "Settled allowance over capital spending (year 35 of the schedule)", "=%s%d/%s%d" % (last, R["cca"], last, R["adds"]),
       '0.0000%')
    tv("a", "Allowance", "=%s*%s" % (V["k"], V["set"]))
    tv("ti", "Taxable income", "=%s-%s-%s" % (V["e"], V["l"], V["a"]))
    tv("ct", "Cash tax", "=%s*%s" % (I["tax"], V["ti"]), NUM, GREEN)
    tv("w", "Increase in working capital", "=%s*(%s-%s%d)" % (BASE["nwc_int"], V["s"], G5, R["sales"]), NUM, GREEN)
    tv("f", "Terminal free cash flow", "=%s-%s-%s-%s-%s" % (V["e"], V["l"], V["ct"], V["k"], V["w"]), NUM, BOLD)
    tv("tvv", "Terminal value: free cash flow / (WACC - terminal growth)", "=%s/(%s-B3)" % (V["f"], W["wacc"]), NUM, GREEN)
    tv("pvtv", "Present value of the terminal value", "=%s*%s%d" % (V["tvv"], G5, R["df"]))
    tv("pvf", "Present value of the forecast years", "=SUM(C%d:%s%d)" % (R["pv"], G5, R["pv"]))
    tv("ev", "Enterprise value", "=%s+%s" % (V["pvf"], V["pvtv"]), NUM, BOLD)
    tv("tshare", "Terminal value's share of enterprise value", "=%s/%s" % (V["pvtv"], V["ev"]), '0.0%')
    tv("nonop", "Add non-operating assets", "=%s" % BASE["nonop"], NUM, GREEN)
    tv("debt", "Less borrowings (leases are already in the cash flow)", "=%s" % I["borrowings"], NUM, GREEN)
    tv("eq", "Equity value", "=%s+%s-%s" % (V["ev"], V["nonop"], V["debt"]), NUM, BOLD)
    tv("vps", "Value per share (CAD)", "=%s*1000/%s" % (V["eq"], I["shares"]), DOL, BOLD)
    ws[V["vps"]].fill = YELLOW
    tv("px", "Share price at year end (CAD)", "=%s" % I["price"], DOL, GREEN)
    tv("gap", "Value less price (CAD)", "=%s-%s" % (V["vps"], V["px"]), DOL)
    ws.freeze_panes = "C8"
    return ws, V


ws_e, VE = reading("Expansion reading: part of the programme is growth (row 4), higher terminal growth (row 3)", I["tg_exp"], BASE["g_exp"], "Expansion")
ws_m, VM = reading("Maintenance reading: none of the programme is growth (row 4), lower terminal growth (row 3)", I["tg_mnt"], I["g_mnt"], "Maintenance")

# order: Read me, Tax base, WACC, Expansion, Maintenance, Base year, Inputs
order = ["Read me", "Tax base", "WACC", "Expansion", "Maintenance", "Base year", "Inputs"]
wb._sheets = [wb[n] for n in order]

# a summary on the Read me sheet, as formulas
rs = len(lines) + 2
put(rm, "A%d" % rs, "Summary (formulas, so they follow the model)", BOLD)
summary = [("Tax base (CAD 000)", "='Tax base'!B12", NUM), ("WACC", "=%s" % W["wacc"], PCT4),
           ("Expansion reading, value per share", "=Expansion!%s" % VE["vps"], DOL),
           ("Maintenance reading, value per share", "=Maintenance!%s" % VM["vps"], DOL),
           ("Gap between the readings", "=Expansion!%s-Maintenance!%s" % (VE["vps"], VM["vps"]), DOL),
           ("Share price at year end", "=%s" % I["price"], DOL)]
rm.column_dimensions["B"].width = 16
for k, (lab_, f, fmt) in enumerate(summary, 1):
    put(rm, "A%d" % (rs + k), lab_)
    put(rm, "B%d" % (rs + k), f, GREEN, fmt)

# the checker finds the cost of capital cells by their labels on the WACC sheet
wb.properties.title = "Dollarama, Canadian business: the two readings"
wb.properties.creator = "alexrajcoomar.net"
wb.save(OUT)
print("wrote", OUT)
