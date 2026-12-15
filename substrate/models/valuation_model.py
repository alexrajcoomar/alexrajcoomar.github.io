# -*- coding: utf-8 -*-
"""Dollarama anchors from build/valuation.py.

The challenge path calls the same main() with an override and does not write
content/valuation-output.json. The lattice the valuation page already
precomputes is skipped on a challenge, because the claims below do not read it.
"""
import importlib.util
import io
import os
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPT = os.path.join(ROOT, "build", "valuation.py")
_MOD = None


def _load():
    global _MOD
    if _MOD is None:
        spec = importlib.util.spec_from_file_location("valuation_canonical", SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _MOD = mod
    return _MOD


def run(overrides=None, lattice_on=True):
    mod = _load()
    buf = io.StringIO()
    with redirect_stdout(buf):
        out = mod.main(overrides=overrides or None, write=False, lattice_on=lattice_on)
    by = {a["anchor"]: a for a in out["anchors"]}
    exp = by["Expansion reading"]
    maint = by["Maintenance reading"]
    reg = out["cost_of_capital"]["beta_regression"]
    return {
        "expansion_per_share": exp["value_per_share"],
        "maintenance_per_share": maint["value_per_share"],
        "fork_per_share": round(exp["value_per_share"] - maint["value_per_share"], 2),
        "expansion_cca_gap": exp["cca_versus_book_per_share"],
        "maintenance_cca_gap": maint["cca_versus_book_per_share"],
        "beta": reg["beta"],
        "beta_low": reg["low"],
        "beta_high": reg["high"],
        "asserted_0_75_outside_interval": reg["high"] < 0.75 or reg["low"] > 0.75,
        "r_squared": reg["r_squared"],
        "wacc": out["cost_of_capital"]["wacc"],
        "beta_used": out["assumed"]["beta"]["value"],
        "validation_difference_percent": out["validation"]["difference_percent"],
        "expansion_terminal_share": exp["terminal_share_of_enterprise_value"],
        "anchor_count": len(out["anchors"]),
        "midpoint_published": "midpoint" in out,
        "erp": out["assumed"]["equity_risk_premium"]["value"],
        "class13_years": out["assumed"]["class13_write_off_years"]["value"],
    }
