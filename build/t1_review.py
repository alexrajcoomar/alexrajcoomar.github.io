"""Generate the Ontario review from content/t1-review.json, then run build_site.py.

The renderer owns the marked blocks only. Check 60 compares the publication
with those blocks. Check 61 runs the browser evaluator without its answer key.
"""
import datetime
import html
import json
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PAGE = "t1-review-diagnostic.html"
DATA = ROOT / "content/t1-review.json"
OUT = ROOT / PAGE
esc = html.escape


def load():
    return json.loads(DATA.read_text(encoding="utf-8"))


def resume_line():
    resume = json.loads((ROOT / "content/resume.json").read_text(encoding="utf-8"))
    job = next(j for j in resume["experience"] if j["employer"].startswith("Taxwide"))
    sentence = job["lines"][0].split(", assembling")[0]
    return f'At {job["employer"]}, Alex {sentence[0].lower()}{sentence[1:]}.'


def active(data):
    return [f for f in data["flags"] if f.get("op")]


def validate(data):
    flags = active(data)
    if [f["id"] for f in data["flags"]] != list(range(1, 11)):
        raise ValueError("expected ten ordered review slots")
    for f in data["flags"]:
        if f["origin"] not in ("", "seen_in_practice", "textbook"):
            raise ValueError("unknown origin")
        if f not in flags and set(f) != {"id", "origin"}:
            raise ValueError("partially filled review slot")
    for f in flags:
        if f["op"] == "spouse" and (type(f["base"]) is not int or "{base}" not in f["note"]):
            raise ValueError("the spouse comparison must show the recorded basic personal amount")
        if f["op"] not in ("gt", "neq", "missing", "spouse") or len(f["fields"]) != 2:
            raise ValueError(f"unknown comparison for {f['title']}")
        if not all(f[k] for k in ("question", "line", "note", "sources")):
            raise ValueError(f"incomplete review question for {f['title']}")
    for s in [data["source"]] + [s for f in flags for s in f["sources"]]:
        if not s["url"].startswith("https://www.canada.ca/") or not s["label"]:
            raise ValueError("missing CRA citation")
        datetime.date.fromisoformat(s["read"])
    if len(data["cases"]) not in (3, 4):
        raise ValueError("expected three or four fictional returns")
    for case in data["cases"]:
        if len(case["values"]) != len(flags):
            raise ValueError(f"{case['title']} needs an input pair for every active flag")
        for f, pair in zip(flags, case["values"]):
            if len(pair) != 2:
                raise ValueError("incomplete input pair")
            for i, value in enumerate(pair):
                checkbox = i == 1 and f["op"] == "missing"
                if type(value) is not (bool if checkbox else int) or value < 0:
                    raise ValueError(f"invalid input for {f['title']}")


def payload(data):
    # The answer key stays in the record. No placeholder enters the page.
    return {"flags": active(data),
            "cases": [{k: c[k] for k in ("title", "description", "values")} for c in data["cases"]]}


def run_cases(data, script):
    runner = """
const review = JSON.parse(require('fs').readFileSync(0, 'utf8'));
process.stdout.write(JSON.stringify(review.cases.map(c => module.exports(review.flags, c.values))));
"""
    result = subprocess.run(["node", "-e", script + runner], input=json.dumps(payload(data)),
                            text=True, capture_output=True, timeout=10)
    if result.returncode:
        raise ValueError("the review evaluator failed: " + result.stderr[:200])
    return json.loads(result.stdout)


def check_cases(data):
    text = OUT.read_text(encoding="utf-8")
    match = re.search(r'<script id="t1-engine">(.*?)</script>', text, re.S)
    if not match:
        raise ValueError("missing review evaluator")
    embedded = re.search(r'<script type="application/json" id="t1-data">(.*?)</script>', text, re.S)
    if not embedded or json.loads(embedded[1]) != payload(data):
        raise ValueError("the published inputs differ from the fictional returns")
    results = run_cases(data, match[1])
    for c, result in zip(data["cases"], results, strict=True):
        if sorted(result) != sorted(c["expected"]):
            raise ValueError(f"{c['title']} fired {result}, expected {c['expected']}")
    if set().union(*map(set, results)) != {f["id"] for f in active(data)}:
        raise ValueError("an active question has no positive case")


def cite(s):
    return f'<a href="{esc(s["url"])}">{esc(s["label"])}</a>'


def display(v):
    if isinstance(v, bool):
        return "Yes" if v else "No"
    return f"${v:,}"


def question(f, pair, opened):
    compare = "".join(f"<span>{esc(k)} <b>{display(v)}</b></span>" for k, v in zip(f["fields"], pair))
    note = f["note"].replace("{base}", display(f["base"])) if "base" in f else f["note"]
    links = " · ".join(map(cite, f["sources"]))
    return f'''<article data-flag-id="{f['id']}"{'' if opened else ' hidden'}>
  <div class="t1-question-meta">{esc(f['line'])} · {esc(f['title'])}</div>
  <h3>{esc(f['question'])}</h3>
  <p data-comparison>{compare}</p>
  <p>{esc(note)}</p>
  <div class="t1-sources">{links} <a class="t1-edit" href="#t1-edit-{f['id']}">Edit inputs</a></div>
</article>'''


def editor(f, pair, opened):
    inputs = []
    for i, (label, v) in enumerate(zip(f["fields"], pair)):
        if isinstance(v, bool):
            attrs = 'type="checkbox"' + (' checked' if v else '')
        else:
            attrs = f'type="number" min="0" step="1" inputmode="numeric" value="{v}" required'
        inputs.append(f'<label>{esc(label)} <input data-field="{i}" {attrs} autocomplete="off" disabled></label>')
    return f'''<details id="t1-edit-{f['id']}" data-editor-id="{f['id']}"{' class="is-flagged"' if opened else ''}>
  <summary>{esc(f['title'])}<span data-editor-state>{'Review' if opened else ''}</span></summary>
  <div class="t1-editor-fields">{''.join(inputs)}</div>
  <a class="t1-editor-return" href="#t1-status">Back to questions</a>
</details>'''


def region(data):
    validate(data)
    script = (HERE / "t1_review.js").read_text(encoding="utf-8")
    cases, flags = data["cases"], active(data)
    first = cases[0]
    opened = run_cases(data, script)[0]
    options = "".join(f'<button type="button" data-case-index="{i}" aria-pressed="{str(i==0).lower()}">{esc(c["title"])}</button>'
                      for i, c in enumerate(cases))
    rows = [(f, pair, f["id"] in opened) for f, pair in zip(flags, first["values"])]
    encoded = json.dumps(payload(data), ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    dates = sorted({s["read"] for f in flags for s in f["sources"]} | {data["source"]["read"]})
    return f'''<!--__review-->
<main id="t1-review" class="shell">
  <header>
    <p class="t1-kicker">{esc(data['province'])} · {data['year']} · Fictional returns</p>
    <h1>{esc(data['title'])}</h1>
    <p class="t1-lead">Choose a return or edit the figures to see what to ask before filing.</p>
  </header>
  <div class="t1-casebar">
    <div class="t1-case-options">
      <div id="t1-case" role="group" aria-label="Fictional returns">{options}</div>
      <button type="button" id="t1-reset">Reset case</button>
    </div>
    <p id="t1-case-description">{esc(first['description'])}</p>
    <noscript><p>Showing {esc(first['title'])}. Switching returns and editing figures need JavaScript.</p></noscript>
  </div>
  <div class="t1-columns">
    <section aria-labelledby="t1-status">
      <h2 id="t1-status" tabindex="-1" aria-live="polite">{len(opened)} question{'' if len(opened)==1 else 's'}</h2>
      <p id="t1-clear"{' hidden' if opened else ''}>No differences found in these comparisons. Other issues may still need review.</p>
      <div id="t1-questions">{''.join(question(*row) for row in rows)}</div>
    </section>
    <section aria-labelledby="t1-editors-heading">
      <h2 id="t1-editors-heading">Return inputs</h2>
      <div id="t1-editors">{''.join(editor(*row) for row in rows)}</div>
      <p class="t1-units">{esc(data['units'])}. Use fictional figures only. Edits stay in this tab and reset when you switch cases.</p>
    </section>
  </div>
  <section class="t1-method" aria-labelledby="t1-method-heading">
    <h2 id="t1-method-heading">How the review works</h2>
    <p>These fictional cases cover selected federal lines for {esc(data['province'])} residents in {data['year']}. Fixed comparisons ask questions only. They give no recommendations, calculate no tax and do not check eligibility, provincial credits or missing documents outside the inputs.</p>
    <p>{cite(data['source'])} · Sources read {', '.join(dates)}.</p>
    <p>{esc(resume_line())}</p>
  </section>
</main>
<script type="application/json" id="t1-data">{encoded}</script>
<script id="t1-engine">{script}</script>
<!--/__review-->'''


def style():
    css = (HERE / "t1_review.css").read_text(encoding="utf-8")
    return f'<style id="t1-style">{css}</style>'


def check_figures(data):
    page = OUT.read_text(encoding="utf-8")
    block = region(data)
    if page.count(block) != 1 or style() not in page:
        raise ValueError("the published review differs from its sources. Run python3 build/t1_review.py")

    # An otherwise matching render could itself contain a hand-typed
    # numeral. Permit only data tokens, the computed question count and
    # the separate, verbatim résumé evidence.
    def numbers(text):
        return set(re.findall(r"\d+(?:,\d{3})*", text))
    allowed = {n.replace(",", "") for n in numbers(json.dumps(data, ensure_ascii=False))}
    markup = block.split("</main>")[0].replace(esc(resume_line()), "")
    visible = html.unescape(re.sub(r"<[^>]+>", " ", markup))
    allowed.add(str(len(data["cases"][0]["expected"])))
    foreign = {n.replace(",", "") for n in numbers(visible)} - allowed
    if foreign:
        raise ValueError("unrecorded figures: " + ", ".join(sorted(foreign)))


def write():
    data = load()
    block = region(data)
    if OUT.exists():
        page = OUT.read_text(encoding="utf-8")
        for pattern, replacement in [(r"<!--__review-->.*?<!--/__review-->", block),
                                     (r'<style id="t1-style">.*?</style>', style())]:
            page, count = re.subn(pattern, lambda _: replacement, page, flags=re.S)
            if count != 1:
                raise ValueError(f"lost or duplicated marker in {PAGE}")
    else:
        page = f'''<!DOCTYPE html>
<html lang="en-CA">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(data['title'])}</title>
<link rel="stylesheet" href="site.css">
{style()}
<noscript><style>.t1-case-options, .t1-edit, .t1-editor-return {{display:none !important}} #t1-editors input {{pointer-events:none}}</style></noscript>
</head>
<body>
{block}
</body>
</html>
'''
    OUT.write_text(page, encoding="utf-8")


if __name__ == "__main__":
    write()
