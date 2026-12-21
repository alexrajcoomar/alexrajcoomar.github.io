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
    return "Tax Associate (Co-op) at Taxwide Inc.: worked on 200+ client files."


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
    extra = data.get("bridge_sources") or []
    for s in [data["source"]] + extra + [s for f in flags for s in f["sources"]]:
        if not s["url"].startswith("https://www.canada.ca/") or not s["label"]:
            raise ValueError("missing CRA citation")
        datetime.date.fromisoformat(s["read"])
    if type(data.get("materiality")) is not int or data["materiality"] < 1:
        raise ValueError("materiality must be a positive whole-dollar amount")
    if data.get("taxwide_line") != resume_line():
        raise ValueError("the Taxwide line must stay exact")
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
        tie = case.get("tieout") or {}
        if not tie.get("slips") or "reported" not in tie or "deductions" not in tie:
            raise ValueError(f"{case['title']} needs a slip-to-return tie-out")
        computed = compute_tieout(data, case)
        if case["values"][9] != [computed["support_15000"], computed["report_15000"]]:
            raise ValueError(f"{case['title']} flag 10 does not match the computed total-income tie-out")
        if computed["support_15000"] != sum(s["dollars"] for s in tie["slips"]):
            raise ValueError(f"{case['title']} slip total does not foot")


def money(n, signed=False):
    sign = ""
    if n < 0:
        sign = "−"
    elif signed and n > 0:
        sign = "+"
    return "%s$%s" % (sign, format(abs(int(n)), ","))


def compute_tieout(data, case):
    """Slip-to-return arithmetic for one fictional Ontario T1. No tax is computed."""
    tie = case["tieout"]
    income_lines = (
        ("10100", "Employment income"),
        ("11500", "Other pensions and superannuation"),
        ("12100", "Interest and other investment income"),
    )
    support = {ln: 0 for ln, _ in income_lines}
    for slip in tie["slips"]:
        if slip["line"] not in support or type(slip["dollars"]) is not int or slip["dollars"] < 0:
            raise ValueError("invalid slip in %s" % case["title"])
        support[slip["line"]] += slip["dollars"]
    reported = {ln: int(tie["reported"].get(ln) or 0) for ln, _ in income_lines}
    reported["15000"] = int(tie["reported"]["15000"])
    support_15000 = sum(support.values())
    if reported["15000"] != sum(reported[ln] for ln, _ in income_lines):
        raise ValueError("%s reported line 15000 does not foot to the reported income lines" % case["title"])
    ded = {k: int(tie["deductions"][k]) for k in ("20800", "20805", "21000")}
    ded_sum = sum(ded.values())
    z = int(tie.get("line_25700") or 0)
    # Line 23600: if negative, CRA says enter 0 and keep the negative for later credits.
    net_support_raw = support_15000 - ded_sum
    net_report_raw = reported["15000"] - ded_sum
    net_support = max(0, net_support_raw)
    net_report = max(0, net_report_raw)
    tax_support = max(0, net_support - z)
    tax_report = max(0, net_report - z)
    lines = []
    for ln, name in income_lines:
        if not support[ln] and not reported[ln]:
            continue
        diff = reported[ln] - support[ln]
        lines.append({"line": ln, "name": name, "support": support[ln], "reported": reported[ln],
                      "diff": diff, "material": abs(diff) >= data["materiality"]})
    tot_diff = reported["15000"] - support_15000
    return {
        "slips": tie["slips"],
        "lines": lines,
        "support_15000": support_15000,
        "report_15000": reported["15000"],
        "diff_15000": tot_diff,
        "material_15000": abs(tot_diff) >= data["materiality"],
        "deductions": ded,
        "ded_sum": ded_sum,
        "line_25700": z,
        "net_support_raw": net_support_raw,
        "net_report_raw": net_report_raw,
        "net_support": net_support,
        "net_report": net_report,
        "tax_support": tax_support,
        "tax_report": tax_report,
        "diff_26000": tax_report - tax_support,
        "materiality": data["materiality"],
    }


def payload(data):
    # The answer key stays in the record. No placeholder enters the page.
    return {"flags": active(data),
            "materiality": data["materiality"],
            "cases": [{**{k: c[k] for k in ("title", "description", "values")},
                       "tieout": compute_tieout(data, c)} for c in data["cases"]]}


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


def tieout_html(data, case):
    t = compute_tieout(data, case)
    slip_rows = "".join(
        "<tr><td>%s</td><td>%s</td><td>%s</td><td class=\"num\">%s</td></tr>"
        % (esc(s["form"]), esc(s["issuer"]), esc(s["line"]), money(s["dollars"]))
        for s in t["slips"])
    line_rows = "".join(
        "<tr%s><th scope=\"row\">%s <span>%s</span></th><td class=\"num\">%s</td><td class=\"num\">%s</td><td class=\"num\">%s</td><td>%s</td></tr>"
        % (' class="is-open"' if row["material"] else "", esc(row["line"]), esc(row["name"]),
           money(row["support"]), money(row["reported"]), money(row["diff"], signed=True),
           "Material" if row["material"] else "Ties")
        for row in t["lines"])
    examples = []
    for row in t["lines"]:
        if row["diff"]:
            examples.append(
                "Line %s: slips support %s, the return reports %s, difference %s. "
                "The absolute difference is %s the %s materiality threshold."
                % (row["line"], money(row["support"]), money(row["reported"]),
                   money(row["diff"], signed=True),
                   "at or above" if row["material"] else "below",
                   money(t["materiality"])))
    if t["diff_15000"]:
        examples.append(
            "Line 15000: slips support %s, the return reports %s, difference %s."
            % (money(t["support_15000"]), money(t["report_15000"]), money(t["diff_15000"], signed=True)))
    if not examples:
        examples.append("Every reconstructed income line ties. Other review questions may still open.")
    example_html = "".join("<li>%s</li>" % esc(x) for x in examples)
    net_note = ""
    if t["net_support_raw"] < 0 or t["net_report_raw"] < 0:
        net_note = (" Line 23600 is entered as zero when the subtraction is negative; "
                    "the negative amount is kept for later credit calculations.")
    return f'''<section class="t1-tieout" aria-labelledby="t1-tieout-heading">
    <h2 id="t1-tieout-heading">Slip-to-return tie-out</h2>
    <p>These figures are illustrative and synthetic. Materiality for this review is {money(t["materiality"])}. The diagnostic computes lines 10100, 11500 and 12100, then line 15000, line 23600 and line 26000. It does not compute federal or Ontario tax payable. Line 26000 is the taxable income used for federal tax and, except Quebec, for provincial tax. Editing a return input recomputes the tie-out.</p>
    <div class="t1-scroll"><table class="t1-table"><caption>Slips supporting this return</caption>
      <thead><tr><th>Slip</th><th>Issuer</th><th>Line</th><th class="num">Amount</th></tr></thead>
      <tbody>{slip_rows}</tbody>
      <tfoot><tr><th colspan="3">Supported total income</th><td class="num">{money(t["support_15000"])}</td></tr></tfoot>
    </table></div>
    <div class="t1-scroll"><table class="t1-table"><caption>Federal income lines against the slips</caption>
      <thead><tr><th>Line</th><th class="num">Slips support</th><th class="num">Return reports</th><th class="num">Difference</th><th>Materiality</th></tr></thead>
      <tbody>{line_rows}</tbody>
      <tfoot><tr><th>15000 Total income</th><td class="num">{money(t["support_15000"])}</td><td class="num">{money(t["report_15000"])}</td><td class="num">{money(t["diff_15000"], signed=True)}</td><td>{"Material" if t["material_15000"] else "Ties"}</td></tr></tfoot>
    </table></div>
    <div class="t1-scroll"><table class="t1-table"><caption>Net income and taxable income</caption>
      <thead><tr><th>Step</th><th class="num">Supported</th><th class="num">Reported</th></tr></thead>
      <tbody>
        <tr><th scope="row">Deductions on lines 20800, 20805 and 21000</th><td class="num">{money(t["ded_sum"])}</td><td class="num">{money(t["ded_sum"])}</td></tr>
        <tr><th scope="row">23600 Net income</th><td class="num">{money(t["net_support"])}</td><td class="num">{money(t["net_report"])}</td></tr>
        <tr><th scope="row">26000 Taxable income</th><td class="num">{money(t["tax_support"])}</td><td class="num">{money(t["tax_report"])}</td></tr>
      </tbody>
    </table></div>
    <h3>Worked discrepancies</h3>
    <ol class="t1-examples">{example_html}</ol>
    <p>Supported taxable income is {money(t["tax_support"])}. Reported taxable income is {money(t["tax_report"])}. Difference {money(t["diff_26000"], signed=True)}.{net_note}</p>
  </section>'''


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
    dates = sorted({s["read"] for f in flags for s in f["sources"]} | {data["source"]["read"]}
                   | {s["read"] for s in data.get("bridge_sources") or []})
    source_links = " · ".join(cite(s) for s in [data["source"]] + (data.get("bridge_sources") or []))
    return f'''<!--__review-->
<main id="t1-review" class="shell">
  <header>
    <p class="t1-kicker">{esc(data['province'])} · {data['year']} · Fictional returns</p>
    <h1>{esc(data['title'])}</h1>
    <p class="t1-lead">Choose a return or edit the figures to see what to ask before filing. The tie-out below is computed from the slips. Every taxpayer amount is illustrative and synthetic.</p>
  </header>
  <div class="t1-casebar">
    <div class="t1-case-options">
      <div id="t1-case" role="group" aria-label="Fictional returns">{options}</div>
      <button type="button" id="t1-reset">Reset case</button>
    </div>
    <p id="t1-case-description">{esc(first['description'])}</p>
    <noscript><p>Showing {esc(first['title'])}. Switching returns and editing figures need JavaScript.</p></noscript>
  </div>
  <div id="t1-tieout">{tieout_html(data, first)}</div>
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
    <p>These fictional cases cover selected federal lines for {esc(data['province'])} residents in {data['year']}. The comparison questions still ask rather than recommend. The tie-out computes slip totals, line differences, net income and taxable income, and it recomputes when an input changes. It does not compute tax payable, because no rate table is an input on this page. Materiality is {money(data['materiality'])}.</p>
    <p>{source_links} · Sources read {', '.join(dates)}.</p>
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
    for case in data["cases"]:
        allowed.update(n.replace(",", "") for n in numbers(json.dumps(compute_tieout(data, case))))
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
