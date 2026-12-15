# -*- coding: utf-8 -*-
"""The challenge protocol.

A challenge names a model and one parameter. The engine reruns that model at
each grid point and re-evaluates every claim bound to the model, then every
claim that only survives while those claims still hold. Nothing in here is
special to a page. A new project is a new record and, if it computes, a new
entrypoint.
"""
import importlib
import json

OPS = ("eq", "ne", "lt", "gt", "lte", "gte")


def load_entrypoint(spec):
    module_name, func_name = spec.split(":")
    module = importlib.import_module(module_name)
    return getattr(module, func_name)


_CACHE = {}


def run_model(model, overrides, lattice_on):
    key = (model["id"], json.dumps(overrides or {}, sort_keys=True, default=str), bool(lattice_on))
    if key not in _CACHE:
        fn = load_entrypoint(model["entrypoint"])
        _CACHE[key] = fn(overrides or None, lattice_on=lattice_on)
    return _CACHE[key]


def clear_cache():
    _CACHE.clear()


def _norm(value):
    """One spelling for a number, so 80 and 80.0 are the same grid point."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return value
    rounded = round(float(value), 6)
    if abs(rounded - round(rounded)) < 1e-9:
        return int(round(rounded))
    return rounded


def expand_grid(spec, baseline):
    if isinstance(spec, list):
        values = [_norm(item) for item in spec]
    else:
        values = []
        step = float(spec["step"])
        cursor = float(spec["start"])
        stop = float(spec["stop"])
        guard = 0
        while cursor <= stop + step * 0.001 and guard < 500:
            values.append(_norm(cursor))
            cursor += step
            guard += 1
        values.extend(_norm(item) for item in (spec.get("also") or []))
    values.append(_norm(baseline))

    def sort_key(value):
        if isinstance(value, bool):
            return (0, int(value))
        if isinstance(value, (int, float)):
            return (1, float(value))
        return (2, str(value))

    out, seen = [], set()
    for value in sorted(values, key=sort_key):
        marker = json.dumps(value)
        if marker not in seen:
            seen.add(marker)
            out.append(value)
    return out


def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def holds(spec, output):
    if not spec:
        return None
    actual = output
    for part in spec["path"].split("."):
        actual = actual[part]
    op = spec["op"]
    expect = spec["value"]
    if op not in OPS:
        raise ValueError("unknown predicate %s" % op)
    if _number(actual) and _number(expect):
        tol = float(spec.get("tolerance") or 0.0000005)
        diff = float(actual) - float(expect)
        return {
            "eq": abs(diff) <= tol,
            "ne": abs(diff) > tol,
            "lt": float(actual) < float(expect),
            "gt": float(actual) > float(expect),
            "lte": float(actual) < float(expect) or abs(diff) <= tol,
            "gte": float(actual) > float(expect) or abs(diff) <= tol,
        }[op]
    return {
        "eq": actual == expect,
        "ne": actual != expect,
        "lt": actual < expect,
        "gt": actual > expect,
        "lte": actual <= expect,
        "gte": actual >= expect,
    }[op]


def _summarize(template, output):
    flat = {}
    for key, value in output.items():
        if isinstance(value, (str, int, float)) and not isinstance(value, bool):
            flat[key] = value
        elif isinstance(value, bool):
            flat[key] = "yes" if value else "no"

    class Missing(dict):
        def __missing__(self, key):
            return "?"

    return template.format_map(Missing(flat))


def _actual(spec, output):
    if not spec:
        return None
    actual = output
    for part in spec["path"].split("."):
        actual = actual[part]
    if isinstance(actual, float):
        return round(actual, 6)
    return actual


def evaluate(records, challenge, point_overrides, lattice_on):
    """One grid point. Returns the claim results this challenge can see."""
    by_id = records["by_id"]
    model = by_id[challenge["model"]]
    output = run_model(model, point_overrides, lattice_on)
    bound = [c for c in records["claims"] if c.get("evaluation") == "model" and c.get("model") == model["id"]]
    bound_ids = {c["id"] for c in bound}
    results = {}
    for claim in bound:
        ok = holds(claim.get("holds_when"), output)
        results[claim["id"]] = {
            "id": claim["id"],
            "short": claim["short"],
            "touched": True,
            "holds": bool(ok),
            "actual": _actual(claim.get("holds_when"), output),
        }
    for claim in records["claims"]:
        if claim.get("evaluation") != "derived":
            continue
        deps = claim.get("depends_on") or []
        if not any(dep in bound_ids for dep in deps):
            continue
        ok = True
        for dep in deps:
            dep_claim = by_id[dep]
            if dep in results:
                ok = ok and results[dep]["holds"]
            elif dep_claim.get("evaluation") == "cited":
                ok = ok and True
            else:
                ok = False
        results[claim["id"]] = {
            "id": claim["id"],
            "short": claim["short"],
            "touched": True,
            "holds": ok,
            "actual": None,
        }
    summary = _summarize(challenge.get("summary") or "", output)
    return {"summary": summary, "claims": results, "output_keys": {
        key: (round(value, 6) if isinstance(value, float) else value)
        for key, value in output.items()
        if isinstance(value, (str, int, float, bool)) or value is None
    }}


def sweep(records, challenge):
    model = records["by_id"][challenge["model"]]
    parameter = challenge["parameter"]
    baseline = challenge["baseline"]
    points = []
    for value in expand_grid(challenge["grid"], baseline):
        overrides = {parameter: value}
        # The published lattice is not part of a challenge. The baseline of the
        # valuation model is also checked, separately, against the full run.
        lattice_on = False
        result = evaluate(records, challenge, overrides, lattice_on)
        points.append({
            "value": value,
            "baseline": value == baseline if not isinstance(value, float) else abs(float(value) - float(baseline)) <= 1e-9,
            "summary": result["summary"],
            "claims": result["claims"],
        })
    return {
        "id": challenge["id"],
        "title": challenge["title"],
        "question": challenge["question"],
        "model": challenge["model"],
        "parameter": parameter,
        "unit": challenge.get("unit") or "",
        "baseline": baseline,
        "points": points,
    }


def baseline_problems(records):
    """Every model-bound claim at the recorded assumptions, and the derived
    claims that rest on them. A cited claim is not recomputed."""
    problems = []
    outputs = {}
    for model in records["models"]:
        outputs[model["id"]] = run_model(model, None, lattice_on=model["id"] == "model.dollarama-cca")
    for claim in records["claims"]:
        if claim.get("evaluation") != "model":
            continue
        output = outputs[claim["model"]]
        ok = holds(claim.get("holds_when"), output)
        if not ok:
            problems.append("%s does not hold: expected %s at %s, model returned %s" % (
                claim["id"], claim["holds_when"]["value"], claim["holds_when"]["path"],
                _actual(claim.get("holds_when"), output)))
    by_id = records["by_id"]
    for claim in records["claims"]:
        if claim.get("evaluation") != "derived":
            continue
        for dep in claim.get("depends_on") or []:
            dep_claim = by_id[dep]
            if dep_claim.get("evaluation") == "model":
                output = outputs[dep_claim["model"]]
                if not holds(dep_claim.get("holds_when"), output):
                    problems.append("%s depends on %s, which does not hold at the recorded assumptions" % (
                        claim["id"], dep))
    return problems


def all_edges(records):
    """Explicit relations plus the links the records already carry.

    A claim's work and model are edges even when nobody copied them into
    relations.json. Duplicates collapse, so the count cannot be inflated by
    writing the same link twice.
    """
    edges = []

    def add(src, dst, predicate, provenance):
        if src and dst:
            edges.append({
                "from": src, "to": dst, "predicate": predicate,
                "provenance": provenance, "derived": True,
            })

    for rel in records["relations"]:
        edges.append(dict(rel, derived=False))
    for claim in records["claims"]:
        add(claim["id"], claim.get("work"), "part_of", claim["provenance"])
        add(claim["id"], claim.get("model"), "produced_by", claim["provenance"])
        for dep in claim.get("depends_on") or []:
            add(claim["id"], dep, "depends_on", claim["provenance"])
    for evidence in records["evidence"]:
        add(evidence["id"], evidence.get("work"), "part_of", evidence["provenance"])
        add(evidence["id"], evidence.get("source"), "cites", evidence["provenance"])
        for claim_id in evidence.get("supports") or []:
            add(evidence["id"], claim_id, "supports", evidence["provenance"])
    for revision in records["revisions"]:
        add(revision["id"], revision.get("claim"), "revises", revision["provenance"])
    for question in records["questions"]:
        add(question["id"], question.get("work"), "concerns", question["provenance"])
    for challenge in records["challenges"]:
        add(challenge["id"], challenge.get("model"), "challenges", challenge["provenance"])
    for model in records["models"]:
        add(model["id"], model.get("work"), "part_of", model["provenance"])
        for dataset_id in model.get("datasets") or []:
            add(model["id"], dataset_id, "reads", model["provenance"])
    seen, out = set(), []
    for edge in edges:
        key = (edge["from"], edge["to"], edge["predicate"])
        if key in seen:
            continue
        seen.add(key)
        out.append(edge)
    return out


def growth(records):
    """How the graph accumulates as works are added in recorded order.

    A node is kept when a kept work reaches it through the relations, and a
    work is kept only when its sequence has been reached. Shared methods gain
    a degree with each later work that uses them.
    """
    works = sorted(records["works"], key=lambda row: row["sequence"])
    relations = all_edges(records)
    work_ids = {row["id"] for row in works}
    series = []
    for end in works:
        keep_works = {row["id"] for row in works if row["sequence"] <= end["sequence"]}
        include = set(keep_works)
        changed = True
        while changed:
            changed = False
            for rel in relations:
                ends = (rel["from"], rel["to"])
                if any(item in include for item in ends):
                    for item in ends:
                        if item in include:
                            continue
                        if item in work_ids and item not in keep_works:
                            continue
                        include.add(item)
                        changed = True
        edges = [rel for rel in relations if rel["from"] in include and rel["to"] in include]
        shared = "method.prediction-vs-measurement"
        degree = sum(1 for rel in edges if rel["predicate"] == "uses_method" and rel["to"] == shared)
        series.append({
            "sequence": end["sequence"],
            "through": end["id"],
            "title": end["title"],
            "works": len(keep_works),
            "nodes": len(include),
            "edges": len(edges),
            "shared_degree": degree,
        })
    return series
