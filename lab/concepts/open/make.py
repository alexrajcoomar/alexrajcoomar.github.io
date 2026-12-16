"""Concept (c), "The rule": writes index.html beside this file.

Every number on the page is read here from content/pieces.json and
content/metrics.json and injected; none is typed into the template.
Run from the repo root:  python3 lab/concepts/open/make.py
"""
import json, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[3]
HERE = pathlib.Path(__file__).resolve().parent
P = json.loads((ROOT / "content/pieces.json").read_text())
M = json.loads((ROOT / "content/metrics.json").read_text())

site = P["site"]
order = ["independent", "course", "personal"]
names = {"independent": "Independent", "course": "Coursework", "personal": "Personal"}
docs, groups, at = [], [], 0
for g in order:
    start, n, w = at, 0, 0
    for x in P["pieces"]:
        if x["surface"] != g:
            continue
        mm = M[x["slug"]]
        docs.append({"t": x["t"], "u": x["url"], "k": x["k"], "d": x["d"], "g": g,
                     "f": bool(x.get("featured")), "w": mm["words"],
                     "fi": mm["figures"], "ta": mm["tables"], "a": at})
        at += mm["words"]; n += 1; w += mm["words"]
    groups.append({"g": g, "name": names[g], "n": n, "w": w, "a": start})

total = at
data = {"total": total, "docs": docs, "groups": groups,
        "start": next(i for i, d in enumerate(docs) if d["u"] == "flagged-in-hindsight.html")}
assert len(docs) == 69, len(docs)

tpl = (HERE / "template.html").read_text()
fmt = lambda n: f"{n:,}"
out = (tpl.replace("{{DATA}}", json.dumps(data, separators=(",", ":")))
          .replace("{{NAME}}", site["short"])
          .replace("{{TERM}}", site["coop_term"])
          .replace("{{STANDING}}", site["standing"])
          .replace("{{PIECES}}", str(len(docs)))
          .replace("{{WORDS}}", fmt(total)))
(HERE / "index.html").write_text(out)
print("wrote", HERE / "index.html", len(docs), "pieces", fmt(total), "words")
