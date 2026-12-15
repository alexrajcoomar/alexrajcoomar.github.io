# -*- coding: utf-8 -*-
"""Beneish M-scores from inputs-as-filed.csv, computed by mscore.py.

This module does not restate the coefficients. It builds each year from the
CSV, checks the figures against the year objects in mscore.py, and calls
mscore.mscore. The cut-off is applied afterwards, which is what a challenge
changes.

The depletion sensitivity uses the depreciation literals in mscore.py. Those
literals are not in the CSV, and they are not the US$746.5 million timber
figure the essay states. The output says so. It does not treat them as the
same number.
"""
import csv
import importlib.util
import io
import os
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CSV_PATH = os.path.join(ROOT, "inputs-as-filed.csv")
SCRIPT = os.path.join(ROOT, "mscore.py")

# CSV line item -> field on mscore.Y. Prior-year cash flow and prior-year
# income are not inputs to the formula. A missing one is recorded, not zeroed
# into a score.
FIELDS = {
    "Revenue": "sales",
    "Revenues": "sales",
    "Cost of sales": "cogs",
    "Cost of revenues": "cogs",
    "SG&A": "sga",
    "Depreciation and amortization": "dep",
    "Amortization and depreciation": "dep",
    "Net income": "ico",
    "Net loss from continuing operations": "ico",
    "Cash from operating activities": "cfo",
    "Cash from operating activities (continuing)": "cfo",
    "Accounts receivable": "ar",
    "Accounts receivable net": "ar",
    "Short-term deposits": "sec",
    "Total current assets": "ca",
    "Capital assets net": "ppe",
    "Plant and equipment net": "ppe",
    "Total assets": "ta",
    "Total current liabilities": "cl",
    "Long-term debt": "ltd",
}

# Fields the formula reads on the prior year. ico and cfo are read on the
# test year only (TATA). A prior-year gap in those two does not enter M.
PRIOR_USED = ("sales", "cogs", "ar", "ca", "ppe", "sec", "ta", "dep", "sga", "cl", "ltd")

PAIRS = (
    # case, period, script test year, script prior year, securities in AQI
    ("Sino-Forest", "FY2010 vs FY2009", "sf10", "sf09c", True, "sino-forest-fy2010"),
    ("Sino-Forest", "FY2009 vs FY2008", "sf09", "sf08", True, "sino-forest-fy2009"),
    ("Nortel", "FY2002 vs FY2001", "nt02", "nt01", False, "nortel-fy2002"),
)

_MOD = None


def _load():
    global _MOD
    if _MOD is None:
        spec = importlib.util.spec_from_file_location("mscore_canonical", SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        buf = io.StringIO()
        with redirect_stdout(buf):
            spec.loader.exec_module(mod)
        _MOD = mod
    return _MOD


def _cell(text):
    text = (text or "").strip()
    if text.lower() in ("", "not shown", "n/a"):
        return None
    return float(text.replace(",", ""))


def _read_csv():
    scored = {}
    poseidon = []
    with open(CSV_PATH, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row["case"] == "Poseidon":
                poseidon.append({
                    "period": row["period"],
                    "revenue": _cell(row["test_year"]),
                    "ar": _cell(row["prior_year"]),
                    "source": row["source"],
                })
                continue
            key = (row["case"], row["period"])
            field = FIELDS.get(row["line_item"])
            if field is None:
                raise ValueError("unmapped line item %r" % row["line_item"])
            bucket = scored.setdefault(key, {})
            bucket[field] = {
                "test": _cell(row["test_year"]),
                "prior": _cell(row["prior_year"]),
                "source": row["source"],
            }
    return scored, poseidon


def _year(mod, fields, side, include_sec):
    data = {}
    missing = []
    for name in ("sales", "cogs", "ar", "ca", "ppe", "sec", "ta", "dep", "sga", "cl", "ltd", "ico", "cfo"):
        cell = fields.get(name)
        value = None if cell is None else cell[side]
        if value is None:
            missing.append(name)
            value = 0.0
        data[name] = value
    if not include_sec:
        data["sec"] = 0.0
    return mod.Y(**data), missing


def _same(got, canon, fields, side, include_sec):
    diffs = []
    for name, cell in fields.items():
        if side == "prior" and name not in PRIOR_USED:
            continue
        if name == "sec" and not include_sec:
            continue
        raw = cell[side]
        if raw is None:
            continue
        have = getattr(canon, name)
        if float(raw) != float(have):
            diffs.append("%s %s csv %s script %s" % (side, name, raw, have))
    return diffs


def _poseidon(rows):
    """The diagnostic mscore.py prints and the essay states: receivables
    divided by quarterly revenue, times 91.25. Not an M-score."""
    out = []
    base = None
    for row in rows:
        ratio = row["ar"] / row["revenue"]
        if base is None:
            base = ratio
        out.append({
            "period": row["period"],
            "revenue": row["revenue"],
            "ar": row["ar"],
            "ratio": ratio,
            "dso": ratio * 91.25,
            "index": ratio / base,
            "source": row["source"],
        })
    return out


def run(overrides=None, lattice_on=True):
    del lattice_on
    overrides = overrides or {}
    mod = _load()
    scored, poseidon_rows = _read_csv()
    notes = []
    diffs = []
    cases = []
    depletion = bool(overrides.get("depletion"))
    for case, period, test_name, prior_name, include_sec, cid in PAIRS:
        fields = scored[(case, period)]
        canon_t = getattr(mod, test_name)
        canon_p = getattr(mod, prior_name)
        diffs.extend(_same(None, canon_t, fields, "test", include_sec))
        diffs.extend(_same(None, canon_p, fields, "prior", include_sec))
        for name, cell in fields.items():
            if name not in PRIOR_USED and cell["prior"] is None:
                notes.append("%s prior-year %s is blank in the CSV and is not an input to M" % (cid, name))
        if cid == "sino-forest-fy2010" and depletion:
            test_y, prior_y = mod.sf10d, mod.sf09d
            label = "Sino-Forest FY2010 vs FY2009, depreciation replaced with the script's depletion literals"
        else:
            test_y, _missing_t = _year(mod, fields, "test", include_sec)
            prior_y, _missing_p = _year(mod, fields, "prior", include_sec)
            label = "%s %s" % (case, period)
        buf = io.StringIO()
        with redirect_stdout(buf):
            scored_y = mod.mscore(test_y, prior_y, include_sec, label)
        cases.append({
            "id": cid,
            "label": label,
            "M": scored_y["M"],
            "computable": True,
            "include_securities": include_sec,
        })

    cutoff = float(overrides.get("cutoff", -1.78))
    permissive = -2.22
    flagged = [c["id"] for c in cases if c["M"] > cutoff]
    flagged_permissive = [c["id"] for c in cases if c["M"] > permissive]
    sino = next(c for c in cases if c["id"] == "sino-forest-fy2010")
    pos = _poseidon(poseidon_rows)
    q1, q3 = pos[0], pos[2]
    return {
        "inputs_agree": not diffs,
        "input_diffs": diffs,
        "input_notes": notes,
        "depletion_applied": depletion,
        "depletion_dep_test": mod.sf10d.dep,
        "depletion_dep_prior": mod.sf09d.dep,
        "cases": [{"id": c["id"], "M": round(c["M"], 6)} for c in cases],
        "computable": len(cases),
        "flag_count": len(flagged),
        "flagged": flagged,
        "flag_count_at_minus_2_22": len(flagged_permissive),
        "flagged_at_minus_2_22": flagged_permissive,
        "sino_2010_m": round(sino["M"], 6),
        "sino_2009_m": round(next(c["M"] for c in cases if c["id"] == "sino-forest-fy2009"), 6),
        "nortel_2002_m": round(next(c["M"] for c in cases if c["id"] == "nortel-fy2002"), 6),
        "poseidon_scored": False,
        "poseidon_q3_index": round(q3["index"], 3),
        "poseidon_q3_dso": round(q3["dso"], 1),
        "poseidon_revenue_fell": q3["revenue"] < q1["revenue"],
        "poseidon_receivables_rose": q3["ar"] > q1["ar"],
        "poseidon_diverged": q3["revenue"] < q1["revenue"] and q3["ar"] > q1["ar"],
        "cutoff": cutoff,
    }
