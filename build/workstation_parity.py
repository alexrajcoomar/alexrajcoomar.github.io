# -*- coding: utf-8 -*-
"""Prove the desk reproduces build/valuation.py where the two overlap.

Compares the generated model to content/valuation-output.json cell by cell,
then runs lab/workstation/engine.js on the same cases and requires the same
cents. Exits 0 only when every compared figure matches.
"""
import json, os, subprocess, sys
from decimal import Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import workstation as W

FIELDS = ["high", "high_book", "low", "low_book"]


def main():
    raw = W.load()
    model = W.build_model(raw)
    mismatches = []
    compared = 0

    def check(label, got, want):
        nonlocal compared
        compared += 1
        if got != want:
            mismatches.append(f"{label}: desk {got!r}, recorded {want!r}")

    for i, row in enumerate(raw["lattice"]["rows"]):
        for k, field in enumerate(FIELDS):
            check(f"lattice[{i}].{field}", model["lattice"][i][k], W.cents(row[field]))
    by_name = {a["anchor"]: a for a in raw["anchors"]}
    for key, name in (("expansion", "Expansion reading"), ("maintenance", "Maintenance reading")):
        src, got = by_name[name], model["anchors"][key]
        check(f"{key} cca", got["cca_cents"], W.cents(src["value_per_share"]))
        check(f"{key} book", got["book_cents"], W.cents(src["value_per_share_on_book_depreciation"]))
        check(f"{key} gap", got["gap_cents"], W.cents(src["cca_versus_book_per_share"]))
        check(f"{key} equity", got["equity"], int(src["equity_value"]))
        check(f"{key} ev", got["ev"], int(src["enterprise_value"]))
        check(f"{key} tv", got["tv_share"], W.numstr(src["terminal_share_of_enterprise_value"]))
    check("price", model["price_cents"], W.cents(raw["cost_of_capital"]["share_price"]))
    check("shares", model["shares"], int(raw["cost_of_capital"]["shares_outstanding"]))
    check("exact", model["exact_g"], W.numstr(raw["expansion_growth_capex_share"]))
    tb = raw["tax_base"]["current"]
    check("owned only", model["tax"]["owned_only"], int(tb["reading_owned_only_ucc"]))
    check("with rou", model["tax"]["with_rou"], int(tb["reading_with_right_of_use_ucc"]))
    check("td", model["tax"]["td"], int(tb["temporary_difference"]))
    v = raw["validation"]
    check("validation difference", model["validation"]["difference"], int(v["difference"]))
    check("validation percent", model["validation"]["percent"], W.numstr(v["difference_percent"]))
    check("spread", model["allocation"]["spread_cents"], W.cents(raw["allocation_sensitivity"]["spread_per_share"]))
    for case in model["allocation"]["cases"]:
        check("alloc " + case["name"], case["cents"],
              W.cents(raw["allocation_sensitivity"]["cases"][case["name"]]["value_per_share"]))
    for rec, src in zip(model["reverse"], raw["reverse"]):
        check(src["anchor"] + " implied wacc", rec["implied_wacc"], W.numstr(src["implied_wacc"]))
        check(src["anchor"] + " implied growth", rec["implied_growth"],
              W.numstr(src["implied_terminal_growth_at_declared_wacc"]))

    # The published identities the page states.
    exp, maint = model["anchors"]["expansion"], model["anchors"]["maintenance"]
    check("diagonal", exp["cca_cents"] - maint["cca_cents"], 6202)
    n = model["nearest_g"]
    check("share at 2", W.cell(model, n, 2, "cca") - W.cell(model, 0, 2, "cca"), 1099)
    check("share at 3", W.cell(model, n, 3, "cca") - W.cell(model, 0, 3, "cca"), 1606)
    check("growth at step", W.cell(model, n, 3, "cca") - W.cell(model, n, 2, "cca"), 5094)
    check("exact minus step", exp["cca_cents"] - W.cell(model, n, 3, "cca"), 9)
    check("price below expansion", exp["cca_cents"] - model["price_cents"], 366)
    check("price above maintenance", model["price_cents"] - maint["cca_cents"], 5836)

    fresh = W.render(model)
    on_disk = open(W.OUT_HTML, encoding="utf-8").read() if os.path.exists(W.OUT_HTML) else ""
    check("html matches generator", on_disk == fresh, True)
    disk_model = json.load(open(W.OUT_JSON, encoding="utf-8")) if os.path.exists(W.OUT_JSON) else None
    check("model.json matches generator", disk_model == json.loads(json.dumps(model)), True)

    cases = []
    for g, growth, shield in (
        ("exact", 3, "cca"), ("exact", 3, "book"),
        (0, 2, "cca"), (0, 2, "book"), (0, 3, "cca"), (0, 3, "book"),
        (n, 2, "cca"), (n, 3, "cca"), (n, 3, "book"), (100, 3, "book"), (100, 2, "cca"),
    ):
        cases.append({"op": "quote", "state": {"g": g, "growth": growth, "shield": shield}})
    cases.append({"op": "bridge", "a": {"g": "exact", "growth": 3, "shield": "cca"},
                  "b": {"g": 0, "growth": 2, "shield": "cca"}})
    cases.append({"op": "bridge", "a": {"g": 100, "growth": 2, "shield": "book"},
                  "b": {"g": 0, "growth": 3, "shield": "cca"}})
    cases.append({"op": "bridge", "a": {"g": "exact", "growth": 3, "shield": "book"},
                  "b": {"g": "exact", "growth": 3, "shield": "cca"}})
    cases.append({"op": "theorem"})
    cases.append({"op": "presets"})
    cases.append({"op": "price", "price": model["price_cents"], "a": exp["cca_cents"], "b": maint["cca_cents"]})
    cases.append({"op": "price", "price": 10000, "a": 12514, "b": 18716})
    cases.append({"op": "price", "price": 20000, "a": 12514, "b": 18716})
    cases.append({"op": "price", "price": 12514, "a": 12514, "b": 18716})
    cases.append({"op": "price", "price": 18716, "a": 12514, "b": 18716})
    cases.append({"op": "price", "price": 15000, "a": 15000, "b": 15000})
    spec = {"pick": "growth", "shareFrom": 0, "shareTo": n, "shareGrowth": 2, "shareShield": "cca",
            "growthAt": n, "growthShield": "cca", "shieldAt": n, "shieldGrowth": 3}
    cases.append({"op": "claim", "spec": spec})
    cases.append({"op": "claim", "spec": dict(spec, pick="share", shareFrom=0, shareTo=1)})
    for c in (0, 9, 1099, 6202, -9, 18716):
        cases.append({"op": "money", "cents": c})

    case_path = os.path.join(ROOT, "lab", "workstation", ".parity-cases.json")
    with open(case_path, "w", encoding="utf-8") as f:
        json.dump(cases, f)
    try:
        proc = subprocess.run(
            ["node", os.path.join(ROOT, "lab", "workstation", "engine.js"), W.OUT_JSON, case_path],
            check=False, capture_output=True, text=True)
    finally:
        if os.path.exists(case_path):
            os.remove(case_path)
    if proc.returncode != 0:
        print(proc.stderr)
        print("parity: engine failed to run")
        return 1
    js = json.loads(proc.stdout)
    if len(js) != len(cases):
        mismatches.append(f"engine returned {len(js)} results for {len(cases)} cases")

    def expect(case):
        op = case["op"]
        if op == "quote":
            return W.quote(model, case["state"])
        if op == "bridge":
            return W.bridge(model, case["a"], case["b"])
        if op == "theorem":
            return W.theorem(model)
        if op == "presets":
            return W.presets(model)
        if op == "price":
            return W.price_relation(case["price"], case["a"], case["b"])
        if op == "claim":
            return W.test_claim(model, case["spec"])
        if op == "money":
            return W.money(case["cents"])
        raise SystemExit(op)

    for case, got in zip(cases, js):
        want = expect(case)
        compared += 1
        if got != want:
            mismatches.append(f"engine {case['op']}: {json.dumps(got)[:240]} != {json.dumps(want)[:240]}")

    # The page's own opening figures are the recorded ones, as text.
    for needle in ("$187.16", "$125.14", "$62.02", "$10.99", "$16.06", "$50.94",
                   "$0.09", "$1.78", "$2.27", "$0.05", "$3.66", "$58.36",
                   "$44.75", "$29.93", "$3.39", "between the estimates",
                   "89.6153", "-5.5117", "-5.5116"):
        compared += 1
        if needle not in on_disk:
            mismatches.append(f"page is missing {needle}")
    if "\u2014" in on_disk or "\u2013" in on_disk:
        mismatches.append("page contains an em dash or an en dash")

    print(f"parity: {compared} figures compared, {len(mismatches)} mismatches")
    for line in mismatches[:30]:
        print("  " + line)
    if mismatches:
        print("parity: failed")
        return 1
    print("parity: held")
    return 0


if __name__ == "__main__":
    sys.exit(main())
