# -*- coding: utf-8 -*-
"""Load the substrate, check it, and compile the graph and the challenge sweeps.

    python3 substrate/verify.py          report, change nothing, exit 1 on a miss
    python3 substrate/verify.py --write  also refresh substrate/compiled/

The site build calls publish() and then check(). Both run the models. The
second call hits the same process cache.
"""
import csv
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from substrate.engine import all_edges, baseline_problems, growth, run_model, sweep

HERE = os.path.dirname(os.path.abspath(__file__))
RECORDS = os.path.join(HERE, "records")
COMPILED = os.path.join(HERE, "compiled")

FILES = (
    ("works", "works.json", "work"),
    ("methods", "methods.json", "method"),
    ("models", "models.json", "model"),
    ("claims", "claims.json", "claim"),
    ("datasets", "datasets.json", "dataset"),
    ("sources", "sources.json", "source"),
    ("evidence", "evidence.json", "evidence"),
    ("revisions", "revisions.json", "revision"),
    ("relations", "relations.json", "relation"),
    ("challenges", "challenges.json", "challenge"),
    ("questions", "questions.json", "question"),
)

PROVENANCE = {"own", "collaborative", "synthetic", "cited", "uncertain"}
PREDICATES = {
    "uses_method", "part_of", "reads", "cites", "revises", "produced_by",
    "depends_on", "supports", "concerns", "challenges",
}
OPS = {"eq", "ne", "lt", "gt", "lte", "gte"}


def _read(name):
    with open(os.path.join(RECORDS, name), encoding="utf-8") as fh:
        return json.load(fh)


def load():
    bundle = {}
    for key, name, _kind in FILES:
        bundle[key] = _read(name)
    by_id = {}
    for key, _name, _kind in FILES:
        for row in bundle[key]:
            by_id[row["id"]] = row
    bundle["by_id"] = by_id
    return bundle


def _dump(obj):
    return json.dumps(obj, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def _write_if_changed(path, text):
    old = open(path, encoding="utf-8").read() if os.path.exists(path) else None
    if old != text:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        return True
    return False


def validate(bundle):
    problems = []
    seen = set()
    for key, _name, kind in FILES:
        rows = bundle[key]
        if not isinstance(rows, list) or not rows:
            problems.append("substrate/records/%s: expected a non-empty list" % _name)
            continue
        for row in rows:
            ident = row.get("id")
            if not ident or not isinstance(ident, str):
                problems.append("a %s record has no id" % kind)
                continue
            if ident in seen:
                problems.append("%s is used twice" % ident)
            seen.add(ident)
            if row.get("type") != kind:
                problems.append("%s is in the %s file but its type is %s" % (ident, kind, row.get("type")))
            if row.get("provenance") not in PROVENANCE:
                problems.append("%s has provenance %r" % (ident, row.get("provenance")))
    by_id = bundle["by_id"]
    for rel in bundle["relations"]:
        if rel.get("predicate") not in PREDICATES:
            problems.append("%s uses predicate %r" % (rel.get("id"), rel.get("predicate")))
        for end in ("from", "to"):
            if rel.get(end) not in by_id:
                problems.append("%s points %s at %s, which is not a record" % (rel.get("id"), end, rel.get(end)))
    for claim in bundle["claims"]:
        evaluation = claim.get("evaluation")
        if evaluation == "model":
            if claim.get("model") not in by_id:
                problems.append("%s names a model that is not a record" % claim["id"])
            spec = claim.get("holds_when") or {}
            if spec.get("op") not in OPS or not spec.get("path"):
                problems.append("%s has no usable holds_when" % claim["id"])
        elif evaluation == "derived":
            for dep in claim.get("depends_on") or []:
                if dep not in by_id:
                    problems.append("%s depends on %s, which is not a record" % (claim["id"], dep))
            if not claim.get("depends_on"):
                problems.append("%s is derived from nothing" % claim["id"])
        elif evaluation != "cited":
            problems.append("%s has evaluation %r" % (claim["id"], evaluation))
        if claim.get("work") not in by_id:
            problems.append("%s is not tied to a work" % claim["id"])
    for model in bundle["models"]:
        names = {item["name"] for item in model.get("parameters") or []}
        declared = {item["name"]: item.get("baseline") for item in model.get("parameters") or []}
        for dataset_id in model.get("datasets") or []:
            if dataset_id not in by_id:
                problems.append("%s reads %s, which is not a record" % (model["id"], dataset_id))
        if ":" not in (model.get("entrypoint") or ""):
            problems.append("%s has no entrypoint" % model["id"])
        if not names:
            problems.append("%s declares no parameters" % model["id"])
        model["_baselines"] = declared
    for challenge in bundle["challenges"]:
        model = bundle["by_id"].get(challenge.get("model"))
        if not model or model.get("type") != "model":
            problems.append("%s does not name a model" % challenge.get("id"))
            continue
        baselines = model.get("_baselines") or {}
        if challenge.get("parameter") not in baselines:
            problems.append("%s changes %s, which %s does not declare" % (
                challenge["id"], challenge.get("parameter"), model["id"]))
        elif challenge.get("baseline") != baselines[challenge["parameter"]]:
            problems.append("%s baseline %r is not the model's recorded baseline %r" % (
                challenge["id"], challenge.get("baseline"), baselines[challenge["parameter"]]))
    for dataset in bundle["datasets"]:
        path = os.path.join(ROOT, dataset.get("path") or "")
        if not os.path.exists(path):
            problems.append("%s path %s is not in the repository" % (dataset["id"], dataset.get("path")))
    for evidence in bundle["evidence"]:
        path = os.path.join(ROOT, evidence.get("locator") or "")
        excerpt = evidence.get("excerpt")
        if not os.path.exists(path):
            problems.append("%s locator %s is not in the repository" % (evidence["id"], evidence.get("locator")))
        elif excerpt and excerpt not in open(path, encoding="utf-8").read():
            problems.append("%s excerpt is not in %s" % (evidence["id"], evidence.get("locator")))
        for claim_id in evidence.get("supports") or []:
            if claim_id not in by_id:
                problems.append("%s supports %s, which is not a record" % (evidence["id"], claim_id))
    return problems


def check_heartbeat_page(bundle):
    problems = []
    data_path = os.path.join(ROOT, "substrate", "data", "heartbeat-inputs.json")
    page = open(os.path.join(ROOT, "heartbeat-budget.html"), encoding="utf-8").read()
    doc = json.load(open(data_path, encoding="utf-8"))
    for excerpt in doc.get("excerpts") or []:
        if excerpt not in page:
            problems.append("heartbeat transcription %r is no longer in heartbeat-budget.html" % excerpt)
    return problems


def check_mscore_file(output):
    problems = []
    path = os.path.join(ROOT, "mscore-results.csv")
    rows = {row["case"] + " " + row["test_year"]: row for row in csv.DictReader(open(path, encoding="utf-8"))}
    expected = {
        "Sino-Forest FY2010": output["sino_2010_m"],
        "Sino-Forest FY2009": output["sino_2009_m"],
        "Nortel FY2002": output["nortel_2002_m"],
    }
    for key, got in expected.items():
        have = rows[key]["M_score"]
        if abs(float(have) - float(got)) > 0.0000005:
            problems.append("mscore-results.csv %s is %s; the model returned %s" % (key, have, got))
    if rows["Poseidon 2012"]["M_score"] != "model inapplicable":
        problems.append("mscore-results.csv no longer marks Poseidon inapplicable")
    if "not retrievable" not in rows["Livent FY1997"]["M_score"]:
        problems.append("mscore-results.csv no longer marks Livent not retrievable")
    if "not retrievable" not in rows["Philip Services FY1996"]["M_score"]:
        problems.append("mscore-results.csv no longer marks Philip Services not retrievable")
    return problems


def check_valuation_file(bundle):
    problems = []
    model = bundle["by_id"]["model.dollarama-cca"]
    full = run_model(model, None, True)
    fast = run_model(model, None, False)
    published = json.load(open(os.path.join(ROOT, "content", "valuation-output.json"), encoding="utf-8"))
    by_anchor = {row["anchor"]: row for row in published["anchors"]}
    pairs = (
        ("expansion_per_share", by_anchor["Expansion reading"]["value_per_share"]),
        ("maintenance_per_share", by_anchor["Maintenance reading"]["value_per_share"]),
        ("expansion_cca_gap", by_anchor["Expansion reading"]["cca_versus_book_per_share"]),
        ("maintenance_cca_gap", by_anchor["Maintenance reading"]["cca_versus_book_per_share"]),
        ("expansion_terminal_share", by_anchor["Expansion reading"]["terminal_share_of_enterprise_value"]),
        ("beta", published["cost_of_capital"]["beta_regression"]["beta"]),
        ("wacc", published["cost_of_capital"]["wacc"]),
        ("validation_difference_percent", published["validation"]["difference_percent"]),
    )
    for key, want in pairs:
        if abs(float(full[key]) - float(want)) > 0.0000005:
            problems.append("valuation output %s is %s; a fresh full run returned %s" % (key, want, full[key]))
        if abs(float(full[key]) - float(fast[key])) > 0.0000005:
            problems.append("valuation challenge run disagrees with the full run on %s (%s vs %s)" % (
                key, fast[key], full[key]))
    if full.get("beta_used") in (None, ""):
        problems.append("the valuation run did not report the beta it used")
    return problems


def graph_document(bundle):
    nodes = []
    for key, _name, kind in FILES:
        if kind == "relation":
            continue
        for row in bundle[key]:
            nodes.append({
                "id": row["id"],
                "type": kind,
                "title": row.get("title") or row.get("short") or row.get("prompt"),
                "provenance": row["provenance"],
                "sequence": row.get("sequence"),
            })
    nodes.sort(key=lambda row: row["id"])
    edges = []
    for edge in all_edges(bundle):
        edges.append({
            "from": edge["from"],
            "to": edge["to"],
            "predicate": edge["predicate"],
            "provenance": edge.get("provenance"),
        })
    edges.sort(key=lambda row: (row["from"], row["predicate"], row["to"]))
    return {
        "@context": {
            "id": "@id",
            "type": "@type",
            "sub": "https://alexrajcoomar.net/substrate/",
            "Work": "sub:Work",
            "Claim": "sub:Claim",
            "Evidence": "sub:Evidence",
            "Dataset": "sub:Dataset",
            "Model": "sub:Model",
            "Source": "sub:Source",
            "Revision": "sub:Revision",
            "Method": "sub:Method",
            "Challenge": "sub:Challenge",
        },
        "nodes": nodes,
        "edges": edges,
        "series": growth(bundle),
    }


def sweeps_document(bundle):
    out = {}
    for challenge in bundle["challenges"]:
        out[challenge["id"]] = sweep(bundle, challenge)
    return out


def _baseline_sweep_problems(bundle, sweeps):
    problems = []
    for challenge in bundle["challenges"]:
        points = [point for point in sweeps[challenge["id"]]["points"] if point["baseline"]]
        if len(points) != 1:
            problems.append("%s does not have exactly one baseline point" % challenge["id"])
            continue
        for claim_id, result in sorted(points[0]["claims"].items()):
            if not result["holds"]:
                problems.append("at the recorded %s, %s does not hold (%s)" % (
                    challenge["parameter"], claim_id, result["actual"]))
    return problems


def publish(write=False):
    bundle = load()
    problems = []
    problems.extend(validate(bundle))
    problems.extend(check_heartbeat_page(bundle))
    if not any(item.startswith("substrate/records") or "no usable" in item or "names a model" in item for item in problems):
        try:
            problems.extend(baseline_problems(bundle))
            mscore = run_model(bundle["by_id"]["model.beneish"], None, False)
            problems.extend(check_mscore_file(mscore))
            problems.extend(check_valuation_file(bundle))
            sweeps = sweeps_document(bundle)
            problems.extend(_baseline_sweep_problems(bundle, sweeps))
            graph = graph_document(bundle)
        except Exception as exc:
            problems.append("the models did not run: %s" % exc)
            sweeps, graph = {}, {}
    else:
        sweeps, graph = {}, {}
    changed = []
    if write and graph and sweeps and not problems:
        if _write_if_changed(os.path.join(COMPILED, "graph.json"), _dump(graph)):
            changed.append("substrate/compiled/graph.json")
        if _write_if_changed(os.path.join(COMPILED, "sweeps.json"), _dump(sweeps)):
            changed.append("substrate/compiled/sweeps.json")
    elif graph and sweeps and not write:
        for name, doc in (("graph.json", graph), ("sweeps.json", sweeps)):
            path = os.path.join(COMPILED, name)
            if not os.path.exists(path):
                problems.append("substrate/compiled/%s is missing; the page has nothing to read" % name)
            elif open(path, encoding="utf-8").read() != _dump(doc):
                problems.append("substrate/compiled/%s does not match a fresh compile" % name)
    synthetic = sum(
        1 for key, _n, kind in FILES if kind != "relation"
        for row in bundle[key] if row.get("provenance") == "synthetic"
    )
    tally = {
        "check": 43,
        "works": len(bundle["works"]),
        "claims": len(bundle["claims"]),
        "bound": sum(1 for row in bundle["claims"] if row.get("evaluation") == "model"),
        "challenges": len(bundle["challenges"]),
        "questions": len(bundle["questions"]),
        "mismatches": len(problems),
        "synthetic": synthetic,
        "nodes": len(graph.get("nodes") or []),
        "edges": len(graph.get("edges") or []),
    }
    return {
        "problems": problems,
        "tally": tally,
        "bundle": bundle,
        "graph": graph,
        "sweeps": sweeps,
        "changed": changed,
    }


def check():
    report = publish(write=False)
    return {"problems": report["problems"], "tally": report["tally"]}


def main(argv):
    report = publish(write="--write" in argv)
    for line in report["problems"]:
        print(line)
    print("substrate: %d works, %d claims, %d challenges, %d mismatches" % (
        report["tally"]["works"], report["tally"]["claims"],
        report["tally"]["challenges"], report["tally"]["mismatches"]))
    if report["changed"]:
        print("wrote: " + ", ".join(report["changed"]))
    return 1 if report["problems"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
