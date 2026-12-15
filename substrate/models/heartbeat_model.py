# -*- coding: utf-8 -*-
"""The lifetime-beat budget the heartbeat essay plots.

The essay's chart is years = (70 bpm x 80 years) / resting heart rate, written
in the page as 5600 / hr. This module reads the inputs transcribed in
substrate/data/heartbeat-inputs.json and evaluates that identity. It does not
execute the page's JavaScript. substrate/verify.py checks that the transcribed
sentences are still in heartbeat-budget.html, and that the rounded results are
the ones the page prints (12.9, 0.45, 0.90, 1.75).

SIGNIFY's measured outcome is not produced here. It is a cited claim.
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, "substrate", "data", "heartbeat-inputs.json")


def run(overrides=None, lattice_on=True):
    del lattice_on
    doc = json.load(open(DATA, encoding="utf-8"))
    base = dict(doc["baseline"])
    if overrides:
        unknown = set(overrides) - set(base)
        if unknown:
            raise ValueError("heartbeat override is not a declared input: %s" % ", ".join(sorted(unknown)))
        base.update(overrides)
    budget = base["budget_bpm"] * base["budget_years"]

    def years(hr):
        return budget / float(hr)

    gain = years(base["treated_hr"]) - years(base["placebo_hr"])
    hr0 = base["coffee_baseline_hr"]
    cost = years(hr0) - years(hr0 + base["coffee_delta"])
    low = years(hr0) - years(hr0 + base["coffee_lo"])
    high = years(hr0) - years(hr0 + base["coffee_hi"])
    return {
        "budget_constant": budget,
        "signify_gain": gain,
        "signify_gain_1dp": round(gain, 1),
        "coffee_cost_2dp": round(cost, 2),
        "coffee_low_2dp": round(low, 2),
        "coffee_high_2dp": round(high, 2),
        "placebo_years": round(years(base["placebo_hr"]), 1),
        "treated_years": round(years(base["treated_hr"]), 1),
    }
