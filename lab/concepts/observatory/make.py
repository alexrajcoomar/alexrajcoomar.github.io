"""Concept (a), the observatory. Writes index.html beside this file.

Every word and number the page shows about the work is read here from the
repository: the site block, roles and pieces from content/pieces.json, and the
sphere (marks, documents, prose links) from the built home page, which is the
build's own placement. Nothing is typed into the template but prose labels.
Run from anywhere: python3 lab/concepts/observatory/make.py
"""
import json, re, html, pathlib

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
content = json.loads((ROOT / "content/pieces.json").read_text())
home = (ROOT / "index.html").read_text()

pts = re.search(r'id="atlasmini" data-pts="([^"]*)"', home).group(1)
atlas = json.loads(re.search(r'id="atlasmini-docs">(.*?)</script>', home, re.S).group(1).replace("<\\/", "</"))
site = content["site"]
by = {p["slug"]: p for p in content["pieces"]}
roles = []
for r in content["lenses"]["roles"]:
    ps = [by[s] for s in r["pieces"] if s in by]
    roles.append({"id": r["id"], "label": r["label"], "line": r["line"],
                  "pieces": [{"u": p["url"], "t": p["t"], "s": p["s"]} for p in ps]})

data = {
    "pts": pts,
    "docs": [{k: d[k] for k in ("t", "u", "o")} for d in atlas["docs"]],
    "zones": [float(v) for v in re.search(r'data-zones="([^"]*)"', home).group(1).split(",") if v],
    "own": atlas["own"], "lk": atlas["lk"],
    "roles": roles,
    "n": {"sections": len(pts.split(";")), "pieces": len(content["pieces"]), "links": len(atlas["lk"]), "featured": sum(1 for p in content["pieces"] if p.get("featured"))},
}
tpl = (HERE / "template.html").read_text()
out = (tpl.replace("{{SHORT}}", html.escape(site["short"]))
          .replace("{{HEADLINE}}", site["headline"])
          .replace("{{TERM}}", html.escape(site["coop_term"]))
          .replace("{{EYEBROW}}", html.escape(site["eyebrow"]))
          .replace("{{STANDING}}", html.escape(site["standing"]))
          .replace("{{SECTIONS}}", format(data["n"]["sections"], ","))
          .replace("{{PIECES}}", str(data["n"]["pieces"]))
          .replace("{{LINKS}}", str(data["n"]["links"]))
          .replace("{{DATA}}", json.dumps(data, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")))
(HERE / "index.html").write_text(out)
print("wrote", HERE / "index.html", len(out), "bytes")
