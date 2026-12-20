"""Regenerate Threshold's source extract. Usage: python3 tools/threshold.py /path/to/59f35ed"""
import csv
import json
from pathlib import Path
import runpy
import sys

root = Path(sys.argv[1]).resolve()
dest = Path(__file__).resolve().parents[1] / 'dist' / 'proof'
models = runpy.run_path(str(root / 'build/flagged_figures.py'))
with (root / "inputs-as-filed.csv").open(newline="") as fh:
    reader = csv.DictReader(fh)
    rows = [r for r in reader if r["case"] == "Sino-Forest" and r["period"] == "FY2010 vs FY2009"]
    assert len(rows) == len(models["ITEMS"]) == 19
    assert {r["line_item"] for r in rows} == set(models["ITEMS"])
t, p, _ = models["load"]()
indices, wc = models["indices"], models["wc_accruals"]
forms = [indices(t, p), indices(t, p, tata=wc(t, p, t["dep"])),
         indices(t, p, tata=wc(t, p, t["dep"] + t["depletion"])),
         indices(t, p, timber=True)]
with (root / "mscore-results.csv").open(newline="") as fh:
    result = next(r for r in csv.DictReader(fh) if r["case"] == "Sino-Forest" and r["test_year"] == "FY2010")
for k, value in forms[0].items():
    assert "%.6f" % value == result["M_score" if k == "M" else k], k
assert models["CUTS"] == (-1.78, -2.22)
for cut in models["CUTS"]:
    assert (result[f"flag_at_{cut}"].upper() == "YES") == (forms[0]["M"] > cut)
assert [round(f["M"], 4) for f in forms] == [-1.9482, -1.5142, -2.1238, -1.3826]
assert t["net_income"] != t["ico"]
trial = indices(dict(t, ico=t["net_income"]), p)
assert round(trial["M"], 6) != round(forms[0]["M"], 6)
assert all((trial["M"] > cut) == (forms[0]["M"] > cut) for cut in models["CUTS"])
data = dict(names={v:k for k,v in models["ITEMS"].items()}, weights=models["WEIGHT"], terms=models["LONG"],
            intercept=models["CONST"], t=t, p=p, reference=forms)
(dest / "filing.js").write_text("// Extracted by tools/threshold.py from snapshot 59f35ed\nconst filing = " +
                                 json.dumps(data, indent=2, sort_keys=True) + ";\n")
with (dest / "sino-forest-2010.csv").open("w", newline="") as fh:
    writer = csv.DictWriter(fh, reader.fieldnames)
    writer.writeheader()
    writer.writerows(rows)
