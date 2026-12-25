# -*- coding: utf-8 -*-
"""Write would-you-sign.html, the Tax lens case, from content/sign-case.json.

A fictional client's slip envelope and the rows keyed into the return. The
two totals agree, and the reader marks the file (sign, withhold or request)
before any test or consequence is shown. Only the outcome of the mark the
reader chose is ever put on the page.

No figure is typed here. Every total, every test, every line effect is
computed from the rows in content/sign-case.json, and the module refuses to
write a page whose arithmetic does not hold the shape the case depends on:
the totals tie, the sorted amounts tie, and the slips do not, by two
differences of the same size on two different lines.

The page is generated between <!--__case--> and <!--/__case-->. The build
writes its own blocks (the head metadata, the bar, the pill) around that
region, so this module rewrites only the region when the page exists, and
the two can run in either order. Check 47 in build/build_site.py renders
the region again and refuses the build when the page differs from it.

Every form, box and line the page names is cited on the page to the CRA
page that says so (content/sign-case.json, sources). The structure is
adapted from Grok's study "The file" (branch grok/explore-investigation,
file 01), first built in PR 36 (claude/tax-door-on-main) and rebuilt here
on main.

Run:  python3 build/sign_case.py
"""
import html as H
import json, os, re
import heads
import opened
from collections import Counter, OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = "would-you-sign.html"
OUT = os.path.join(ROOT, PAGE)
DATA = os.path.join(ROOT, "content", "sign-case.json")
RESUME = os.path.join(ROOT, "content", "resume.json")
STORE = "sign-case.mark"
START, END = "<!--__case-->", "<!--/__case-->"
# the résumé sentence the tie line quotes; if the résumé stops saying it,
# the page must stop claiming it
RESUME_SAYS = "Reconciled each return to its source slips before it went out for signature"


def esc(s):
    return H.escape(str(s), quote=True)


def money(cents, signed=False):
    sign = ""
    if cents < 0:
        sign = "−"
    elif signed and cents > 0:
        sign = "+"
    whole, part = divmod(abs(int(cents)), 100)
    return "%s$%s.%02d" % (sign, format(whole, ","), part)


def load():
    return json.load(open(DATA, encoding="utf-8"))


def employer():
    """The employer and the sentence the tie line rests on, from the résumé."""
    r = json.load(open(RESUME, encoding="utf-8"))
    for e in r.get("experience") or []:
        for line in e.get("lines") or []:
            if RESUME_SAYS in line:
                return re.sub(r"\s+(Inc|Ltd|LLP|Corp)\.?$", "", e.get("employer") or "").strip()
    raise SystemExit("sign_case: the résumé no longer says %r" % RESUME_SAYS)


def facts(d=None):
    d = d or load()
    env, key = d["envelope"], d["keyed"]
    slip = lambda r: (r["form"], r["issuer"])
    env_sum = sum(r["cents"] for r in env)
    key_sum = sum(r["cents"] for r in key)
    env_amts = sorted(r["cents"] for r in env)
    key_amts = sorted(r["cents"] for r in key)

    # the slip test: align on form and issuer, in the envelope's order
    order = list(OrderedDict.fromkeys([slip(r) for r in env] + [slip(r) for r in key]))
    env_by = Counter(); key_by = Counter(); env_n = Counter(); key_n = Counter(); line_of = {}
    for r in env:
        env_by[slip(r)] += r["cents"]; env_n[slip(r)] += 1; line_of[slip(r)] = r["line"]
    for r in key:
        key_by[slip(r)] += r["cents"]; key_n[slip(r)] += 1; line_of.setdefault(slip(r), r["line"])
    rows = [{"form": f, "issuer": i, "line": line_of[(f, i)],
             "env": env_by[(f, i)], "key": key_by[(f, i)],
             "env_n": env_n[(f, i)], "key_n": key_n[(f, i)],
             "diff": key_by[(f, i)] - env_by[(f, i)]} for f, i in order]
    open_rows = [r for r in rows if r["diff"]]

    # the return, line by line
    lines = []
    for ln in sorted(d["lines"]):
        e = sum(r["cents"] for r in env if r["line"] == ln)
        k = sum(r["cents"] for r in key if r["line"] == ln)
        meta = d["lines"][ln]
        lines.append({"line": ln, "name": meta["name"], "box": meta["box"], "src": meta["src"],
                      "env": e, "key": k, "diff": k - e})

    # every slip keyed or in the envelope falls on a line the case names, and
    # every line and the total cite a source the page lists
    srcs = {x["id"]: x for x in d.get("sources") or []}
    for r in env + key:
        if r["line"] not in d["lines"]:
            raise SystemExit("sign_case: a %s slip falls on line %s, which the case does not name" % (r["form"], r["line"]))
        if not d["lines"][r["line"]]["box"].startswith(r["form"] + " "):
            raise SystemExit("sign_case: a %s slip falls on line %s, which the case reads from %s"
                             % (r["form"], r["line"], d["lines"][r["line"]]["box"]))
    extra_src = [d["net_line"]["src"], d["taxable_line"]["src"], "cra-12100-joint", "cra-20800",
                 "ita-2", "ita-3", "ita-5", "ita-12"]
    extra_src += [x["src"] for x in d.get("deductions") or []]
    extra_src += [f["ita"] for f in d.get("files") or []] + [f["cra"] for f in d.get("files") or []]
    for want in [x["src"] for x in lines] + [d["total_line"]["src"], "cra-change"] + extra_src:
        if want not in srcs:
            raise SystemExit("sign_case: the page cites %s, which content/sign-case.json does not list" % want)

    # the shape the case depends on; a data edit that breaks it is refused
    if env_sum != key_sum:
        raise SystemExit("sign_case: the two totals no longer tie")
    if env_amts != key_amts:
        raise SystemExit("sign_case: the sorted amounts no longer tie")
    if len(open_rows) != 2:
        raise SystemExit("sign_case: the slip test should leave exactly two slips open")
    over = next((r for r in open_rows if r["diff"] > 0), None)
    short = next((r for r in open_rows if r["diff"] < 0), None)
    if not over or not short or over["diff"] != -short["diff"]:
        raise SystemExit("sign_case: the two open slips should be the same size, one over and one short")
    if over["line"] == short["line"]:
        raise SystemExit("sign_case: the two open slips should fall on different lines")
    if over["key_n"] != 2 or over["env_n"] != 1 or short["key_n"] != 0:
        raise SystemExit("sign_case: expected one slip keyed twice and one never keyed")
    if sum(x["diff"] for x in lines) != 0:
        raise SystemExit("sign_case: the line differences do not cancel")

    by_line = {x["line"]: x for x in lines}
    return {"env": env, "key": key, "env_sum": env_sum, "key_sum": key_sum,
            "amts": env_amts, "rows": rows, "over": over, "short": short,
            "lines": lines, "over_line": by_line[over["line"]], "short_line": by_line[short["line"]],
            "gap": over["diff"], "employer": employer(), "year": int(d["year"]),
            "total": d["total_line"], "sources": d["sources"], "srcn": {x["id"]: i for i, x in enumerate(d["sources"], 1)},
            "practice": (d.get("from_practice") or "").strip(),
            "engagement": engagement(d, env, key, env_sum, key_sum)}


def _share(row):
    num = int(row.get("share_num", 1))
    den = int(row.get("share_den", 1))
    if den <= 0 or num < 0 or num > den:
        raise SystemExit("sign_case: a slip share is not a usable fraction")
    cents = int(row["cents"])
    if cents * num % den:
        raise SystemExit("sign_case: a slip share does not land on a whole cent")
    return cents * num // den


def _line_map(rows, supported=False):
    out = {}
    for r in rows:
        amt = _share(r) if supported else int(r["cents"])
        out[r["line"]] = out.get(r["line"], 0) + amt
    return out


def _file_facts(spec, lines_meta):
    env, key = spec["envelope"], spec["keyed"]
    for r in env:
        if r["line"] not in lines_meta:
            raise SystemExit("sign_case: file %s has a slip on unnamed line %s" % (spec["id"], r["line"]))
        if not lines_meta[r["line"]]["box"].startswith(r["form"] + " "):
            raise SystemExit("sign_case: file %s reads a %s from the wrong box" % (spec["id"], r["form"]))
        _share(r)
    for r in key:
        if r["line"] not in lines_meta:
            raise SystemExit("sign_case: file %s keys a slip to unnamed line %s" % (spec["id"], r["line"]))
    env_by = _line_map(env, supported=True)
    key_by = _line_map(key, supported=False)
    line_ids = sorted(set(env_by) | set(key_by) | set(lines_meta))
    rows = []
    for ln in line_ids:
        e, k = env_by.get(ln, 0), key_by.get(ln, 0)
        meta = lines_meta[ln]
        rows.append({"line": ln, "name": meta["name"], "src": meta["src"],
                     "env": e, "key": k, "diff": k - e})
    env_sum = sum(env_by.values())
    key_sum = sum(key_by.values())
    return {"id": spec["id"], "title": spec["title"], "trap": spec["trap"],
            "ita": spec["ita"], "cra": spec["cra"], "envelope": env, "keyed": key,
            "lines": rows, "env_sum": env_sum, "key_sum": key_sum,
            "diff": key_sum - env_sum,
            "open": [x for x in rows if x["diff"]]}


def engagement(d, env, key, env_sum, key_sum):
    """The rest of the synthetic engagement, plus the income bridges."""
    files = [_file_facts(spec, d["lines"]) for spec in d.get("files") or []]
    if len(files) != 3:
        raise SystemExit("sign_case: the engagement needs the three further illustrative files")
    # File B must omit a second T4; File C must key a joint slip above the share;
    # File D must move a real amount to the wrong line while total income ties.
    b, c, dfile = files
    if b["diff"] >= 0 or not any(r["form"] == "T4" and r["issuer"] == "Northline Logistics" for r in b["envelope"]):
        raise SystemExit("sign_case: file B should leave a second T4 unkeyed")
    if any(r["issuer"] == "Northline Logistics" for r in b["keyed"]):
        raise SystemExit("sign_case: file B should not key the second T4")
    if c["env_sum"] * 2 != c["envelope"][0]["cents"] or c["key_sum"] != c["envelope"][0]["cents"]:
        raise SystemExit("sign_case: file C should support half the joint T5 and key the face")
    if dfile["diff"] != 0 or not dfile["open"]:
        raise SystemExit("sign_case: file D should misclassify an amount without moving total income")

    mat = int(d["materiality_cents"])
    if mat <= 0:
        raise SystemExit("sign_case: materiality must be a positive cent amount")

    # The signature pack keeps its own teaching amounts. The income bridge
    # reconstructs the three further full-year files only, so a $1,200 T4
    # from the first envelope is not stacked onto a $48,200 T4 from File B.
    supported, reported = {}, {}
    for f in files:
        for ln, amt in _line_map(f["envelope"], supported=True).items():
            supported[ln] = supported.get(ln, 0) + amt
        for ln, amt in _line_map(f["keyed"], supported=False).items():
            reported[ln] = reported.get(ln, 0) + amt
    income_lines = []
    for ln in sorted(d["lines"]):
        e, k = supported.get(ln, 0), reported.get(ln, 0)
        meta = d["lines"][ln]
        income_lines.append({"line": ln, "name": meta["name"], "src": meta["src"],
                             "env": e, "key": k, "diff": k - e})
    tot_env = sum(supported.values())
    tot_key = sum(reported.values())
    ded = d.get("deductions") or []
    ded_sum = sum(int(x["cents"]) for x in ded)
    z = int(d.get("line_25700_cents") or 0)
    net_env = tot_env - ded_sum
    net_key = tot_key - ded_sum
    tax_env = net_env - z
    tax_key = net_key - z
    if tot_env != sum(f["env_sum"] for f in files):
        raise SystemExit("sign_case: reconstructed supported income does not foot to files B to D")
    if tot_key != sum(f["key_sum"] for f in files):
        raise SystemExit("sign_case: reconstructed reported income does not foot to files B to D")
    if tax_env - tax_key != tot_env - tot_key:
        raise SystemExit("sign_case: the taxable-income difference should equal the total-income difference")
    material_files = [f for f in files if any(abs(x["diff"]) >= mat for x in f["lines"])]
    if len(material_files) != 3:
        raise SystemExit("sign_case: each further file should carry a material line difference")
    return {"client": d["client"], "province": d["province"], "materiality": mat,
            "files": files, "income_lines": income_lines,
            "tot_env": tot_env, "tot_key": tot_key, "tot_diff": tot_key - tot_env,
            "deductions": ded, "ded_sum": ded_sum, "line_25700": z,
            "net_env": net_env, "net_key": net_key, "net_diff": net_key - net_env,
            "tax_env": tax_env, "tax_key": tax_key, "tax_diff": tax_key - tax_env,
            "net_line": d["net_line"], "taxable_line": d["taxable_line"],
            "taxwide": d["taxwide_line"],
            "sign_ok": tot_key == tot_env and all(x["diff"] == 0 for x in income_lines)}


def _cite(f, sid):
    """A numbered reference to one of the page's sources."""
    n = f["srcn"][sid]
    return '<a class="cite" href="#src-%d" aria-label="source %d">[%d]</a>' % (n, n, n)


def _sources(f):
    items = "".join(
        f'<li id="src-{i}"><a href="{esc(x["url"])}">{esc(x["title"])}</a>, {esc(x["who"])}. '
        f'<span class="says">{esc(x["says"])}</span></li>'
        for i, x in enumerate(f["sources"], 1))
    return (f'<section class="sources" aria-labelledby="src-h"><h2 id="src-h">Sources</h2>'
            f'<p class="src-note">The forms, boxes and lines are those of the {f["year"]} return.</p>'
            f'<ol>{items}</ol></section>')


def _slipname(r):
    return "%s · %s" % (r["form"], r["issuer"])


def _papers(f):
    env_rows = "".join(
        '<tr><td data-h="Slip">%s</td><td data-h="Line">%s</td><td class="num" data-h="Amount">%s</td></tr>'
        % (esc(_slipname(r)), esc(r["line"]), money(r["cents"])) for r in f["env"])
    boxes = "; ".join(
        "%s to line %s %s" % (esc(x["box"]), esc(x["line"]), _cite(f, x["src"])) for x in f["lines"])
    key_rows = "".join(
        '<tr><td class="num" data-h="Row">%d</td><td data-h="Slip">%s</td><td class="num" data-h="Amount">%s</td></tr>'
        % (i, esc(_slipname(r)), money(r["cents"])) for i, r in enumerate(f["key"], 1))
    return f'''<details class="papers" id="papers">
  <summary>The papers: {len(f["env"])} slips, {len(f["key"])} keyed rows</summary>
  <div class="papers-two">
    <table class="t t-env"><caption>The envelope: slips the client brought</caption>
      <thead><tr><th scope="col">Slip</th><th scope="col">Line</th><th scope="col" class="num">Amount</th></tr></thead>
      <tbody>{env_rows}</tbody>
      <tfoot><tr><th scope="row" colspan="2">Total</th><td class="num" data-h="Total">{money(f["env_sum"])}</td></tr></tfoot>
    </table>
    <table class="t t-key"><caption>The return: rows keyed, in keying order</caption>
      <thead><tr><th scope="col" class="num">Row</th><th scope="col">Slip</th><th scope="col" class="num">Amount</th></tr></thead>
      <tbody>{key_rows}</tbody>
      <tfoot><tr><th scope="row" colspan="2">Total</th><td class="num" data-h="Total">{money(f["key_sum"])}</td></tr></tfoot>
    </table>
  </div>
  <p class="boxes">Where each slip goes on the {f["year"]} return: {boxes}.</p>
</details>'''


def _outcomes(f):
    o, s = f["over"], f["short"]
    ol, sl = f["over_line"], f["short_line"]
    total = money(f["env_sum"])
    return {
        "sign": (
            "You signed",
            f"The return goes out reporting {money(ol['key'])} on line {ol['line']}, where the slips support "
            f"{money(ol['env'])}, and {money(sl['key'])} on line {sl['line']}, where {esc(s['issuer'])}&#8217;s "
            f"{esc(s['form'])} reports {money(s['env'])}. Total income is {total} and right, but only because "
            f"the two errors are the same size. Once it is filed, the fix is a request to the CRA to change "
            f"the return after the notice of assessment: Change my return or ReFILE online, or Form T1-ADJ on "
            f"paper {_cite(f, 'cra-change')}."),
        "withhold": (
            "You withheld",
            f"A wrong return did not go out. But a hold with no question leaves the file where it was: "
            f"{esc(o['issuer'])}&#8217;s {esc(o['form'])} is still keyed twice, {esc(s['issuer'])}&#8217;s "
            f"{esc(s['form'])} is still not keyed, and the client is still waiting."),
        "request": (
            "You sent it back with a question",
            f"The papers back you. {esc(o['issuer'])}&#8217;s {esc(o['form'])} is keyed twice, and "
            f"{esc(s['issuer'])}&#8217;s {esc(s['form'])} is in the envelope but was never keyed. Delete the "
            f"second row and key the {esc(s['form'])}: line {ol['line']} falls to {money(ol['env'])}, line "
            f"{sl['line']} rises to {money(sl['env'])}, and the total stays at {total}."),
    }


def _figure(f):
    """A single scale ties source slips, keying and return lines together."""
    scale = 0.0006
    marks, links = [], []
    o, s = f["over"], f["short"]
    for kind, rows, x in (("env", f["env"], 0), ("key", f["key"], 160)):
        for i, r in enumerate(rows):
            y = 39 + i * 70
            note = ""
            if kind == "env" and _slipname(r) == _slipname(o):
                note = '<text class="tie-note" x="0" y="%s">keyed twice</text>' % (y + 43)
            elif kind == "env" and _slipname(r) == _slipname(s):
                note = '<text class="tie-note missing" x="0" y="%s">not keyed</text>' % (y + 43)
                links.append(f'<path class="tie-gap" d="M 100 {y + 39} H 145"/>')
            repeat = ' data-repeat=""' if kind == "key" and r in rows[:i] else ""
            marks.append(f'''<g class="tie-{kind}-mark" data-index="{i}"{repeat}>
      <text x="{x}" y="{y}">{esc(r['form'])}</text><text x="{x}" y="{y + 14}"{(' textLength="120" lengthAdjust="spacingAndGlyphs"' if len(r['issuer']) > 16 else '')}>{esc(r['issuer'])}</text>
      <text class="tie-amount" x="{x}" y="{y + 29}">{money(r['cents'])}</text>
      <rect class="tie-{'slip' if kind == 'env' else 'key'}" x="{100 - r['cents'] * scale if kind == 'env' else x:.2f}" y="{y + 34}" width="{r['cents'] * scale:.2f}" height="10"/>{note}</g>''')
    for i, e in enumerate(f["env"]):
        for j, k in enumerate(f["key"]):
            if _slipname(e) == _slipname(k):
                a, b = 78 + i * 70, 78 + j * 70
                links.append(f'<path class="tie-connector" data-env="{i}" data-key="{j}" d="M 100 {a} C 130 {a}, 130 {b}, 160 {b}"/>')
    lines = []
    line_data = f["lines"] + [{"line": f["total"]["line"], "env": f["env_sum"],
                               "key": f["key_sum"], "diff": f["key_sum"] - f["env_sum"]}]
    for i, x in enumerate(line_data):
        y = 39 + i * 70
        start = min(x["env"], x["key"]) * scale
        lines.append(f'''<g class="tie-line" data-line="{esc(x['line'])}">
      <text class="tie-line-title" x="0" y="{y}">Line {esc(x['line'])}</text>
      <text x="0" y="{y + 15}">Slips support</text><text class="tie-amount" x="280" y="{y + 15}" text-anchor="end">{money(x['env'])}</text>
      <rect class="tie-line-env" x="0" y="{y + 19}" width="{x['env'] * scale:.2f}" height="6"/>
      <text x="0" y="{y + 38}">Return reports</text><text class="tie-amount" x="280" y="{y + 38}" text-anchor="end">{money(x['key'])}</text>
      <rect class="tie-line-key" x="0" y="{y + 42}" width="{x['key'] * scale:.2f}" height="6"/>
      <rect class="tie-diff {'tie-over' if x['diff'] > 0 else 'tie-short'}" data-diff="{x['diff']}" x="{start:.2f}" y="{y + (42 if x['diff'] >= 0 else 19)}" width="{abs(x['diff']) * scale:.2f}" height="6"/>
      <text class="tie-note" x="280" y="{y}" text-anchor="end">{money(x['diff'], signed=True)} {'over' if x['diff'] > 0 else 'short' if x['diff'] < 0 else 'difference'}</text></g>''')
    return f'''<figure class="tieout">
  <div class="tie-panels"><svg viewBox="0 0 280 302" role="img" aria-labelledby="tie-title tie-desc" xmlns="http://www.w3.org/2000/svg">
    <title id="tie-title">The tie-out</title>
    <desc id="tie-desc">{esc(_slipname(o))} is keyed twice and {esc(_slipname(s))} is not keyed. Line {esc(o['line'])} is over by {money(o['diff'])} and line {esc(s['line'])} is short by {money(-s['diff'])}, so the errors cancel on line {esc(f['total']['line'])}.</desc>
    <text class="tie-heading" x="0" y="15">Envelope</text><text class="tie-heading" x="160" y="15">Return rows</text>
    {''.join(links)}{''.join(marks)}
  </svg><svg viewBox="0 0 280 302" aria-hidden="true" xmlns="http://www.w3.org/2000/svg">
    <text class="tie-heading" x="0" y="15">Line differences</text>
    {''.join(lines)}
  </svg></div>
  <figcaption><strong>{money(o['diff'], signed=True)} {money(s['diff'], signed=True)} = {money(f['key_sum'] - f['env_sum'])}</strong> The slip errors cancel in total income. The tables below give the same figures for each slip and return line.</figcaption>
</figure>'''


def _tests(f):
    amts = ", ".join(money(a) for a in f["amts"])
    rows = []
    for r in f["rows"]:
        note = ""
        if r["key_n"] > r["env_n"]:
            note = " <span class=\"why\">keyed %s</span>" % ("twice" if r["key_n"] == 2 else "%d times" % r["key_n"])
        elif r["key_n"] == 0:
            note = ' <span class="why">not keyed</span>'
        cls = ' class="open"' if r["diff"] else ""
        rows.append(
            f'<tr{cls}><th scope="row" data-h="Slip">{esc(_slipname(r))}</th>'
            f'<td class="num" data-h="Envelope">{money(r["env"])}</td>'
            f'<td class="num" data-h="Keyed">{money(r["key"])}{note}</td>'
            f'<td class="num" data-h="Difference">{money(r["diff"], signed=True)}</td></tr>')
    lrows = []
    for x in f["lines"]:
        cls = ' class="open"' if x["diff"] else ""
        lrows.append(
            f'<tr{cls}><th scope="row" data-h="Line">{esc(x["line"])} {_cite(f, x["src"])} <span class="why">{esc(x["name"])}</span></th>'
            f'<td class="num" data-h="Slips support">{money(x["env"])}</td>'
            f'<td class="num" data-h="Return reports">{money(x["key"])}</td>'
            f'<td class="num" data-h="Difference">{money(x["diff"], signed=True)}</td></tr>')
    return f'''<ol class="tests">
      <li class="pass"><p><b>Sum</b> <span class="verdict">passes</span></p><p>Both sides total {money(f["env_sum"])}.</p></li>
      <li class="pass"><p><b>Amounts</b> <span class="verdict">passes</span></p><p>Sorted, both sides read {amts}.</p></li>
      <li class="fail"><p><b>Slips</b> <span class="verdict">fails</span></p><p>Matched by form and issuer, two slips are open by {money(f["gap"])} each, in opposite directions.</p>
        <table class="t t-slips"><caption>Slip test, aligned on form and issuer</caption>
          <thead><tr><th scope="col">Slip</th><th scope="col" class="num">Envelope</th><th scope="col" class="num">Keyed</th><th scope="col" class="num">Difference</th></tr></thead>
          <tbody>{"".join(rows)}</tbody>
        </table>
      </li>
    </ol>
    <table class="t t-lines"><caption>What the return reports, line by line</caption>
      <thead><tr><th scope="col">Line</th><th scope="col" class="num">Slips support</th><th scope="col" class="num">Return reports</th><th scope="col" class="num">Difference</th></tr></thead>
      <tbody>{"".join(lrows)}</tbody>
      <tfoot><tr><th scope="row">{esc(f["total"]["line"])} {_cite(f, f["total"]["src"])} <span class="why">{esc(f["total"]["name"])}</span></th><td class="num" data-h="Slips support">{money(f["env_sum"])}</td><td class="num" data-h="Return reports">{money(f["key_sum"])}</td><td class="num" data-h="Difference">{money(f["key_sum"] - f["env_sum"], signed=True)}</td></tr></tfoot>
    </table>'''


def _file_table(f, file):
    env_rows = "".join(
        '<tr><td>%s</td><td>%s</td><td class="num">%s</td><td class="num">%s</td></tr>'
        % (esc(_slipname(r)), esc(r["line"]), money(r["cents"]), money(_share(r)))
        for r in file["envelope"])
    key_rows = "".join(
        '<tr><td class="num">%d</td><td>%s</td><td>%s</td><td class="num">%s</td></tr>'
        % (i, esc(_slipname(r)), esc(r["line"]), money(r["cents"]))
        for i, r in enumerate(file["keyed"], 1))
    line_rows = "".join(
        '<tr%s><th scope="row">%s %s <span class="why">%s</span></th>'
        '<td class="num">%s</td><td class="num">%s</td><td class="num">%s</td></tr>'
        % (' class="open"' if x["diff"] else "", esc(x["line"]), _cite(f, x["src"]), esc(x["name"]),
           money(x["env"]), money(x["key"]), money(x["diff"], signed=True))
        for x in file["lines"] if x["env"] or x["key"] or x["diff"])
    return f'''<section class="file" id="file-{esc(file["id"])}">
  <h3>File {esc(file["id"])}: {esc(file["title"])}</h3>
  <p>{esc(file["trap"])} {_cite(f, file["cra"])} {_cite(f, file["ita"])}</p>
  <div class="papers-two">
    <table class="t"><caption>File {esc(file["id"])} slips, with the share the return may report</caption>
      <thead><tr><th>Slip</th><th>Line</th><th class="num">Face</th><th class="num">Supported</th></tr></thead>
      <tbody>{env_rows}</tbody>
      <tfoot><tr><th colspan="3">Supported total</th><td class="num">{money(file["env_sum"])}</td></tr></tfoot>
    </table>
    <table class="t"><caption>File {esc(file["id"])} rows keyed into the return</caption>
      <thead><tr><th class="num">Row</th><th>Slip</th><th>Keyed line</th><th class="num">Amount</th></tr></thead>
      <tbody>{key_rows}</tbody>
      <tfoot><tr><th colspan="3">Keyed total</th><td class="num">{money(file["key_sum"])}</td></tr></tfoot>
    </table>
  </div>
  <table class="t t-lines"><caption>File {esc(file["id"])}: slips to return lines</caption>
    <thead><tr><th>Line</th><th class="num">Slips support</th><th class="num">Return reports</th><th class="num">Difference</th></tr></thead>
    <tbody>{line_rows}</tbody>
    <tfoot><tr><th>File total</th><td class="num">{money(file["env_sum"])}</td><td class="num">{money(file["key_sum"])}</td><td class="num">{money(file["diff"], signed=True)}</td></tr></tfoot>
  </table>
</section>'''


def _engagement(f):
    e = f["engagement"]
    files_html = "".join(_file_table(f, file) for file in e["files"])
    line_rows = "".join(
        '<tr%s><th scope="row">%s %s <span class="why">%s</span></th>'
        '<td class="num">%s</td><td class="num">%s</td><td class="num">%s</td></tr>'
        % (' class="open"' if x["diff"] else "", esc(x["line"]), _cite(f, x["src"]), esc(x["name"]),
           money(x["env"]), money(x["key"]), money(x["diff"], signed=True))
        for x in e["income_lines"])
    ded_rows = "".join(
        '<tr><th scope="row">%s %s <span class="why">%s</span></th><td class="num">%s</td></tr>'
        % (esc(x["line"]), _cite(f, x["src"]), esc(x["name"]), money(x["cents"]))
        for x in e["deductions"])
    verdict = ("The reconstructed return is not ready for signature."
               if not e["sign_ok"] else
               "The reconstructed income lines tie.")
    return f'''<section class="engage" id="engagement">
  <h2>The rest of the engagement</h2>
  <p>The signature pack above is the first envelope, with its own teaching amounts. Files B, C and D are three further illustrative files for {esc(e["client"])}. They use full-year synthetic amounts and are not stacked onto the {money(f["env_sum"])} signature pack. Every name and amount is synthetic. Materiality for this review is {money(e["materiality"])}: a line difference at or above that amount stops a signature.</p>
  {files_html}
  <h2>Income through to taxable income</h2>
  <p>Income Tax Act s. 3 starts from income from each office, employment, business and property {_cite(f, "ita-3")}. Subsection 5(1) is the employment inclusion {_cite(f, "ita-5")}. Paragraph 12(1)(c) is the interest inclusion {_cite(f, "ita-12")}. CRA then places those amounts on lines 10100, 12100 and 13000, and totals them on line 15000 {_cite(f, f["total"]["src"])}. Line 23600 is line 15000 minus lines 20700 to 23500 {_cite(f, e["net_line"]["src"])}. Line 26000 is line 23600 minus line 25700, and that taxable income is the base for federal tax and, except Quebec, for Form 428 {_cite(f, e["taxable_line"]["src"])} {_cite(f, "ita-2")}. This page computes those income bridges. It does not compute tax payable.</p>
  <table class="t t-lines"><caption>Files B to D reconstructed: slips to income lines</caption>
    <thead><tr><th>Line</th><th class="num">Slips support</th><th class="num">Return reports</th><th class="num">Difference</th></tr></thead>
    <tbody>{line_rows}</tbody>
    <tfoot><tr><th>{esc(f["total"]["line"])} {_cite(f, f["total"]["src"])} <span class="why">{esc(f["total"]["name"])}</span></th>
      <td class="num">{money(e["tot_env"])}</td><td class="num">{money(e["tot_key"])}</td><td class="num">{money(e["tot_diff"], signed=True)}</td></tr></tfoot>
  </table>
  <table class="t"><caption>Illustrative deductions used only for the income bridge</caption>
    <thead><tr><th>Line</th><th class="num">Amount</th></tr></thead>
    <tbody>{ded_rows}</tbody>
    <tfoot><tr><th>Total deductions</th><td class="num">{money(e["ded_sum"])}</td></tr></tfoot>
  </table>
  <table class="t t-lines"><caption>Net income and taxable income, supported against reported</caption>
    <thead><tr><th>Line</th><th class="num">Supported</th><th class="num">Reported</th><th class="num">Difference</th></tr></thead>
    <tbody>
      <tr class="open"><th scope="row">{esc(e["net_line"]["line"])} {_cite(f, e["net_line"]["src"])} <span class="why">{esc(e["net_line"]["name"])}</span></th>
        <td class="num">{money(e["net_env"])}</td><td class="num">{money(e["net_key"])}</td><td class="num">{money(e["net_diff"], signed=True)}</td></tr>
      <tr class="open"><th scope="row">{esc(e["taxable_line"]["line"])} {_cite(f, e["taxable_line"]["src"])} <span class="why">{esc(e["taxable_line"]["name"])}</span></th>
        <td class="num">{money(e["tax_env"])}</td><td class="num">{money(e["tax_key"])}</td><td class="num">{money(e["tax_diff"], signed=True)}</td></tr>
    </tbody>
  </table>
  <p>Supported taxable income is {money(e["tax_env"])}. The keyed return reports {money(e["tax_key"])}. The difference is {money(e["tax_diff"], signed=True)}, the same {money(e["tot_diff"], signed=True)} that total income is out, because the illustrative deductions and line 25700 do not change. {verdict}</p>
  <h2>Sign-off criteria</h2>
  <ol class="criteria">
    <li>Every slip in every envelope is keyed once, to the line CRA assigns to that box.</li>
    <li>A joint-account T5 is keyed at the taxpayer's contribution share, not at the slip face {_cite(f, "cra-12100-joint")}.</li>
    <li>Line 10100 equals box 14 of all T4 slips {_cite(f, "cra-10100")}.</li>
    <li>Line 15000 equals the sum of the supported income lines, and a tying total is not enough if two lines are wrong in opposite directions.</li>
    <li>Line 23600 and line 26000 are recomputed from the corrected line 15000.</li>
    <li>Any line difference at or above {money(e["materiality"])} is material for this review. The file is sent back with the question that names the slip, the line and the computed difference.</li>
    <li>A hold with no question is not a review. After assessment, a filed error is corrected through Change my return, ReFILE or Form T1-ADJ {_cite(f, "cra-change")}.</li>
  </ol>
  <p>On these criteria the reconstructed return is withheld. File A ties in total and fails slip by slip. File B omits a second T4. File C reports the joint-account face rather than the contribution share. File D puts T4A box 028 on the interest line. {esc(e["taxwide"])}</p>
</section>'''


def region(d=None):
    """The generated region of the page, exactly as check 47 expects it."""
    f = facts(d)
    outs = _outcomes(f)
    tpl = "".join(
        f'\n<template id="out-{k}"><h2 class="out-h" id="outcome" tabindex="-1">{esc(h)}</h2><p class="out-p">{p}</p></template>'
        for k, (h, p) in outs.items())
    n_env, n_key = len(f["env"]), len(f["key"])
    return f'''{START}
<main id="main" class="case">
  <div class="first">
    <header class="lead">
      <p class="kicker">Tax case · {f["year"]} T1 return · illustrative synthetic files</p>
      <h1>Would you sign?</h1>
      <p class="tie">{esc(f["engagement"]["taxwide"])} This file stages one check: does the return agree with its slips? The taxpayer, the issuers and every amount on this page are illustrative and synthetic. The signature pack is the first envelope. Three further full-year files, the income bridges and the sign-off criteria appear after the mark.</p>{('<p class="practice">' + esc(f["practice"]) + '</p>') if f["practice"] else ""}
    </header>
    <section class="totals" aria-label="The two totals">
      <p><span class="tl">Slips in the envelope</span><strong>{money(f["env_sum"])}</strong><span class="tn">{n_env} slips</span></p>
      <p><span class="tl">Keyed into the return</span><strong>{money(f["key_sum"])}</strong><span class="tn">{n_key} rows</span></p>
      <p class="prep">The preparer tied the two totals and recommends a signature.</p>
    </section>
    <section class="marking" id="mark" aria-labelledby="mark-h">
      <h2 id="mark-h">Mark the file</h2>
      <p class="ask" id="ask">No test runs until you choose.</p>
      <div class="marks" id="marks" role="group" aria-labelledby="mark-h" hidden>
        <button type="button" data-mark="sign"><b>Sign</b><span>The totals tie.</span></button>
        <button type="button" data-mark="withhold"><b>Withhold</b><span>Hold it for now.</span></button>
        <button type="button" data-mark="request"><b>Request</b><span>Send it back with a question.</span></button>
      </div>
      <p class="kept" id="kept" hidden></p>
      <p class="kept-do" id="kept-do" hidden><button type="button" id="clear">Clear my mark</button></p>
      <noscript><p class="ask">Marking needs a browser that runs scripts. The papers below are all there is to go on.</p></noscript>
    </section>
  </div>
  {_papers(f)}
  <section class="after" id="after" aria-live="polite"></section>
  {_sources(f)}
  <p class="src">Every amount on this page is computed, never typed. Your mark is kept in this browser only.</p>
</main>{tpl}
<template id="tests">{_figure(f)}<h2 class="tests-h">Three tests</h2>
    {_tests(f)}{_engagement(f)}</template>
<script>
(function(){{
  var K="{STORE}", names={{sign:"Sign",withhold:"Withhold",request:"Request"}};
  var marks=document.getElementById("marks"), kept=document.getElementById("kept"),
      keptDo=document.getElementById("kept-do"), ask=document.getElementById("ask"), after=document.getElementById("after");
  function read(){{ try{{ var v=JSON.parse(localStorage.getItem(K)||"null"); return v&&names[v.m]?v:null; }}catch(e){{ return null; }} }}
  function when(t){{ try{{ return new Date(t).toLocaleString("en-CA",{{dateStyle:"long",timeStyle:"short"}}).replace(/\\.$/,""); }}catch(e){{ return ""; }} }}
  function show(v, fresh){{
    after.innerHTML="";
    if(!v){{ marks.hidden=ask.hidden=false; kept.hidden=true; keptDo.hidden=true; document.documentElement.removeAttribute("data-mark"); return; }}
    document.documentElement.setAttribute("data-mark", v.m);
    marks.hidden=ask.hidden=true; kept.hidden=false; keptDo.hidden=false;
    var w=when(v.t);
    kept.innerHTML=(fresh?"You marked this file ":"Welcome back. You marked this file ")+"<b>"+names[v.m]+"</b>"+(w?" on "+w:"")+".";
    after.appendChild(document.getElementById("out-"+v.m).content.cloneNode(true));
    after.appendChild(document.getElementById("tests").content.cloneNode(true));
    if(fresh){{ var h=document.getElementById("outcome"); if(h) h.focus(); }}
  }}
  marks.addEventListener("click",function(e){{
    var b=e.target.closest("button[data-mark]"); if(!b) return;
    var v={{m:b.getAttribute("data-mark"),t:Date.now()}};
    try{{ localStorage.setItem(K,JSON.stringify(v)); }}catch(err){{}}
    show(v,true);
  }});
  document.getElementById("clear").addEventListener("click",function(){{
    try{{ localStorage.removeItem(K); }}catch(err){{}}
    show(null,false);
    var first=marks.querySelector("button"); if(first) first.focus();
  }});
  show(read(),false);
}})();
</script>
{END}'''


CSS = r"""
@font-face{font-family:"InterVar";font-style:normal;font-weight:100 900;font-display:swap;src:url("InterVariable-sub.woff2") format("woff2")}
:root{
  color-scheme:light;
  --paper:#faf9f6;--panel:#f2f0e9;--panel-2:#ebe8df;
  --ink:#16150f;--ink-2:#55524a;--ink-3:#66635a;
  --rule:#ddd9cf;--rule-strong:#bfb9aa;--edge:#8a847c;
  --accent:#14509b;--doubt:#8a6200;
  --meta-size:1rem;--meta-track:0em;--meta-weight:500;
}
@media (prefers-color-scheme:dark){
  :root:where(:not([data-theme="light"])){
    color-scheme:dark;
    --paper:#0d0e11;--panel:#15161a;--panel-2:#1c1d22;
    --ink:#f3f3f0;--ink-2:#b9bbc1;--ink-3:#8f929a;
    --rule:#26282d;--rule-strong:#3c3e45;--edge:#6f727b;
    --accent:#8fb6ee;--doubt:#e6c067;
  }
}
:root[data-theme="dark"]{
  color-scheme:dark;
  --paper:#0d0e11;--panel:#15161a;--panel-2:#1c1d22;
  --ink:#f3f3f0;--ink-2:#b9bbc1;--ink-3:#8f929a;
  --rule:#26282d;--rule-strong:#3c3e45;--edge:#6f727b;
  --accent:#8fb6ee;--doubt:#e6c067;
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
/* the page grows with the site on a wide screen, by the site's own rule */
@media (min-width:100rem){html{font-size:clamp(100%,min(.5rem + .5vw,1.76svh),125%)}}
body{margin:0;background:var(--paper);color:var(--ink);
  font:400 1rem/1.55 InterVar,-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;
  font-feature-settings:"cv11","ss01";-webkit-font-smoothing:antialiased}
:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
a{color:var(--accent)}
code{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:.88em}
.case{max-width:82rem;margin:0 auto;padding:clamp(1.9rem,4.4vw,3.4rem) clamp(1.25rem,4vw,3rem) 4rem}
.first{display:grid;gap:1.15rem 0;min-width:0}
.kicker,.tl,.tn,.ask,caption,.verdict,.papers summary{font-size:var(--meta-size);letter-spacing:var(--meta-track);
  text-transform:none;font-weight:var(--meta-weight);color:var(--ink-3)}
.kicker{margin:0;font-size:.95rem;font-weight:480}
h1{margin:.7rem 0 0;font-family:"SourceSerif4","Iowan Old Style",Georgia,serif;font-size:clamp(2.5rem,5.4vw,4.9rem);line-height:1.02;letter-spacing:-.028em;font-weight:400}
.tie{margin:1.2rem 0 0;max-width:38rem;font-size:1.06rem;line-height:1.5;color:var(--ink-2)}
/* the two totals sit side by side until the wide layout gives them a
   column of their own, so on a phone the marks are on the first screen */
.totals{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1.1rem 1rem;min-width:0;margin:0}
.totals .prep{grid-column:1 / -1}
.totals p{margin:0;display:grid;gap:.15rem;padding-top:.6rem;border-top:1px solid var(--rule)}
.totals strong{font-size:clamp(1.3rem,7vw,3.4rem);line-height:.95;font-family:"SourceSerif4","Iowan Old Style",Georgia,serif;font-weight:400;letter-spacing:-.032em;
  font-variant-numeric:lining-nums;color:var(--ink);white-space:nowrap}
.totals .prep{border-top:0;padding-top:0;font-size:1.06rem;font-weight:560;color:var(--ink)}
.marking h2{margin:0;font-size:1.2rem;font-weight:600;letter-spacing:-.01em}
.ask{margin:.3rem 0 0}
.marks{display:grid;grid-template-columns:minmax(0,1fr);gap:.55rem;margin-top:.9rem;max-width:36rem}
.marks button{display:grid;grid-template-columns:6.2rem minmax(0,1fr);align-items:baseline;gap:.6rem;
  min-height:48px;padding:.65rem .9rem;text-align:left;cursor:pointer;
  font:inherit;color:var(--ink);background:transparent;border:1px solid var(--edge);border-radius:0}
.marks button b{font-size:1.02rem;font-weight:600}
.marks button span{color:var(--ink-2);font-size:.92rem}
.marks button:hover{background:var(--panel)}
.marks[hidden],.kept[hidden],.kept-do[hidden]{display:none}
.kept{margin:.9rem 0 0;max-width:36rem;padding:.8rem 0 0;border-top:1px solid var(--ink);font-size:1rem}
.kept-do{margin:.55rem 0 0}
.kept-do button{min-height:44px;padding:0 .85rem;font:inherit;font-size:.88rem;color:var(--ink);
  background:transparent;border:1px solid var(--edge);border-radius:0;cursor:pointer}
.papers{margin:2.2rem 0 0;border-top:1px solid var(--rule);padding-top:.4rem}
.papers summary{cursor:pointer;min-height:44px;display:flex;align-items:center;color:var(--ink-2)}
.papers summary::before{content:"";width:.42em;height:.42em;margin:0 .7em 0 .1em;border:solid currentColor;
  border-width:0 2px 2px 0;transform:rotate(-45deg);flex:none}
.papers[open] summary::before{transform:rotate(45deg)}
.papers summary:hover{color:var(--ink)}
.papers-two{display:grid;grid-template-columns:minmax(0,1fr);gap:1.4rem;margin-top:.6rem}
.t{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:.95rem}
.t caption{text-align:left;padding:0 0 .45rem}
.t th,.t td{padding:.45rem .5rem .45rem 0;border-top:1px solid var(--rule);text-align:left;vertical-align:baseline}
.t thead th{font-size:.8rem;font-weight:620;color:var(--ink-2);border-top:0;border-bottom:1px solid var(--ink)}
.t tbody th{font-weight:560}
.t tfoot th,.t tfoot td{border-top:1px solid var(--ink);font-weight:600}
.t .num{text-align:right;white-space:nowrap}
.why{display:block;font-size:.8rem;font-weight:500;color:var(--ink-3)}
.t td .why{color:var(--doubt)}
.t tr.open th,.t tr.open td:last-child{color:var(--doubt)}
.after:empty{display:none}
.after{margin-top:2rem;border-top:1px solid var(--ink);padding-top:1.1rem;display:grid;gap:1rem;max-width:52rem}
.out-h{margin:0;font-family:"SourceSerif4","Iowan Old Style",Georgia,serif;font-size:clamp(1.8rem,3.4vw,2.6rem);line-height:1.1;letter-spacing:-.022em;font-weight:400}
.out-p{margin:0;max-width:40rem;font-size:1.06rem;line-height:1.55}
.tieout{margin:1rem 0 0;max-width:52rem;break-inside:avoid;border-top:1px solid currentColor;padding-top:.6rem}
.tie-panels{display:grid;grid-template-columns:minmax(0,1fr);gap:.5rem}
.tieout svg{display:block;width:100%;height:auto;overflow:visible;color:var(--ink);font-variant-numeric:tabular-nums}
.tie-panels svg{max-width:300px}
.tieout svg text{fill:var(--ink);font-family:inherit;font-size:12px}
.tieout svg .tie-heading{font-size:11.5px;font-weight:650;fill:var(--ink-2)}
.tieout svg .tie-line-title,.tieout svg g:not(.tie-line) text:first-child{font-weight:620}
.tieout svg .tie-amount{fill:var(--ink-2)}
.tieout svg .tie-note{fill:var(--ink-2);font-weight:650}
.tieout svg .tie-env-mark .tie-note{font-size:11.5px}
.tie-slip,.tie-line-env{fill:var(--ink-2)}
.tie-key,.tie-line-key{fill:var(--ink)}
.tie-connector,.tie-gap{fill:none;stroke:var(--ink-2);stroke-width:1.5}
.tie-gap{stroke-dasharray:4 3}
.tieout svg .tie-env-mark .tie-note,.tieout svg .tie-line:has([data-diff]:not([data-diff="0"])) .tie-note{fill:var(--doubt)}
.tie-env-mark:has(.tie-note) .tie-slip,.tie-key-mark[data-repeat] .tie-key{fill:var(--doubt)}
.tie-env-mark:has(.missing) .tie-slip{fill:var(--paper);stroke:var(--doubt);stroke-dasharray:3 2;stroke-width:1.5}
.tie-over{fill:var(--doubt)}
.tie-short{fill:var(--panel);stroke:var(--doubt);stroke-width:1.5;stroke-dasharray:3 2}
.tieout figcaption strong{display:block;font-size:1.05rem;font-variant-numeric:tabular-nums;color:var(--ink);margin-bottom:.3rem}
.tieout figcaption{border-top:1px solid var(--rule-strong);padding-top:.65rem;color:var(--ink-2);font-size:.85rem;line-height:1.45}
@media (min-width:42rem),print{.tie-panels{grid-template-columns:repeat(2,minmax(0,1fr));gap:1.5rem}.tie-panels svg{max-width:none}}
@media print{
  .tieout{--ink:black;--ink-2:black;--doubt:black;--panel:white;--paper:white;color:black}
  .tie-diff.tie-over{stroke:white;stroke-width:1}
}
.tests-h{margin:1rem 0 0;font-size:1.12rem;font-weight:600}
.tests{list-style:none;margin:0;padding:0;display:grid;gap:.9rem}
.tests li{border-top:1px solid var(--rule);padding-top:.55rem}
.tests li p{margin:0 0 .2rem}
.tests li p:first-child{display:flex;gap:.7rem;align-items:baseline}
.tests b{font-weight:600}
/* what is wrong is gold, as on the journal case; what holds is plain ink */
.fail .verdict{color:var(--doubt)}
.t-slips{margin-top:.6rem}
.src{margin:1.4rem 0 0;max-width:40rem;font-size:.88rem;color:var(--ink-2)}
.cite{font-size:.78em;font-weight:560;text-decoration:none;white-space:nowrap}
.cite:hover{text-decoration:underline}
.boxes{margin:1rem 0 0;max-width:44rem;font-size:.92rem;color:var(--ink-2)}
.practice{margin:.8rem 0 0;max-width:36rem;font-size:1rem;color:var(--ink)}
.engage{margin:1.4rem 0 0;display:grid;gap:1rem}
.engage h2,.engage h3{margin:0;font-weight:600}
.engage h2{font-size:1.12rem}
.engage h3{font-size:1.02rem}
.engage p{margin:0;max-width:44rem}
.file{display:grid;gap:.7rem;padding-top:.4rem;border-top:1px solid var(--rule)}
.criteria{margin:0;padding-left:1.3rem;display:grid;gap:.45rem;max-width:44rem}
.sources{margin:2.4rem 0 0;max-width:48rem;border-top:1px solid var(--rule);padding-top:.8rem}
.sources h2{margin:0;font-size:1rem;font-weight:600}
.src-note{margin:.3rem 0 0;font-size:.88rem;color:var(--ink-2)}
.sources ol{margin:.6rem 0 0;padding-left:1.4rem;display:grid;gap:.55rem;font-size:.9rem}
.sources li{overflow-wrap:anywhere}
.says{display:block;color:var(--ink-2)}
@media (min-width:48rem){
  .first{row-gap:1.6rem}
  .papers-two{grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:2.5rem}
  .marks{grid-template-columns:repeat(3,minmax(0,1fr))}
  .marks button{grid-template-columns:minmax(0,1fr);gap:.15rem}
}
@media (min-width:64rem){
  .first{grid-template-columns:minmax(0,1.1fr) minmax(0,.9fr);column-gap:clamp(2.5rem,5vw,5rem);align-items:start}
  .lead{grid-column:1;grid-row:1}
  .marking{grid-column:1;grid-row:2}
  .totals{grid-column:2;grid-row:1 / span 2;align-self:start;margin-top:1.6rem;grid-template-columns:minmax(0,1fr)}
  .totals strong{font-size:clamp(2.3rem,4.4vw,4.4rem)}
}
/* below 34rem the wide tables stack: the slip on its own line, then each
   figure under its own label */
@media (max-width:34rem){
  .t-slips thead,.t-lines thead{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
  .t-slips tr,.t-lines tr{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));column-gap:.5rem;
    border-top:1px solid var(--rule);padding:.45rem 0}
  .t-slips th,.t-slips td,.t-lines th,.t-lines td{border:0;padding:.1rem 0}
  .t-slips tbody th,.t-lines tbody th,.t-lines tfoot th{grid-column:1 / -1}
  .t-slips td::before,.t-lines td::before{content:attr(data-h);display:block;font-size:.7rem;
    color:var(--ink-3);font-weight:560;white-space:normal}
  .t-lines tfoot tr{border-top:1px solid var(--ink)}
  .t-lines tfoot th,.t-lines tfoot td{border:0;padding:.1rem 0}
  .t-slips .num,.t-lines .num{text-align:left}
}
@media print{.marks,.kept-do,.papers summary{display:none}.papers{display:block}}
"""


def page(d=None):
    return f'''<!DOCTYPE html>
<html lang="en-CA">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Would you sign?</title>
<style>{CSS}</style>
</head>
<body>
{region(d)}
</body>
</html>
'''


def write():
    """Rewrite the region in place, or write the page whole if it is new.
    Returns True when the file changed."""
    new_region = region()
    if os.path.exists(OUT):
        s = open(OUT, encoding="utf-8").read()
        i, j = s.find(START), s.find(END)
        if i < 0 or j < 0:
            raise SystemExit("sign_case: %s has lost its %s markers" % (PAGE, START))
        out = s[:i] + new_region + s[j + len(END):]
        # the stylesheet is the module's too
        out = re.sub(r"<style>\n@font-face\{font-family:\"InterVar\".*?</style>", lambda m: "<style>" + CSS + "</style>", out, count=1, flags=re.S)
    else:
        s, out = None, page()
    if out != s:
        open(OUT, "w", encoding="utf-8").write(out)
        return True
    return False


def stale():
    """What check 47 asks: is the page's region the one these rows produce?"""
    if not os.path.exists(OUT):
        return "the page does not exist"
    # the drawing in the page's head is the build's (build/heads.py)
    s = opened.strip(heads.strip(open(OUT, encoding="utf-8").read()))
    i, j = s.find(START), s.find(END)
    if i < 0 or j < 0:
        return "the page has lost its generated region"
    if s[i:j + len(END)] != region():
        return "the page differs from what content/sign-case.json computes; run python3 build/sign_case.py"
    if ("<style>" + CSS + "</style>") not in s:
        return "the page's stylesheet differs from build/sign_case.py"
    return ""


def check_figure(doc, f):
    """Check 58: read the figure on the finished page against the slip facts."""
    import xml.etree.ElementTree as ET

    def require(ok, message):
        if not ok:
            raise ValueError(message)

    figures = re.findall(r'<figure\b[^>]*class="[^"]*\btieout\b[^"]*"[^>]*>.*?</figure>', doc, re.S)
    templates = re.findall(r'<template\b[^>]*\bid="tests"[^>]*>(.*?)</template>', doc, re.S)
    require(len(figures) == len(templates) == 1 and templates[0].lstrip().startswith(figures[0]), "figure placement")
    try:
        figure = ET.fromstring(figures[0])
    except ET.ParseError as error:
        raise ValueError("malformed figure") from error
    for node in figure.iter():
        node.tag = node.tag.rsplit('}', 1)[-1]
    svgs = figure.findall('.//svg')
    require(len(svgs) == 2 and svgs[1].get("aria-hidden") == "true", "figure placement")
    require([s.get("viewBox") for s in svgs] == ["0 0 280 302", "0 0 280 302"], "bar geometry")
    outside = doc.replace(figures[0], "", 1)
    require(not re.search(r'<(?:svg|g|rect|path)\b[^>]*\btie-', outside), "figure placement")
    svg = svgs[0]
    titles, descs = svg.findall('./title'), svg.findall('./desc')
    ids = svg.get('aria-labelledby', '').split()
    require(svg.get('role') == 'img' and len(titles) == len(descs) == 1
            and titles[0].get('id') and descs[0].get('id')
            and ids == [titles[0].get('id'), descs[0].get('id')]
            and ''.join(titles[0].itertext()).strip() and ''.join(descs[0].itertext()).strip(),
            "accessible name")

    description = ''.join(descs[0].itertext())
    require(_slipname(f['over']) in description and _slipname(f['short']) in description
            and 'keyed twice' in description and 'not keyed' in description and 'cancel' in description, 'accessible name')
    require(all(len(re.findall(r'\bid="' + re.escape(ident) + r'"', doc)) == 1 for ident in ids), "accessible name")
    require(len(figure.findall('./figcaption')) == 1, "accessible name")
    equation = "%s %s = %s" % (money(f["over_line"]["diff"], signed=True),
                              money(f["short_line"]["diff"], signed=True),
                              money(f["key_sum"] - f["env_sum"]))
    require(figure.findtext("./figcaption/strong") == equation, "line difference")

    # Only values sourced from the case may appear in SVG text. Form and line
    # identifiers are separately admitted as identifiers, not money amounts.
    allowed = {money(r["cents"]) for r in f["env"] + f["key"]}
    allowed.update(money(x[k]) for x in f["lines"] for k in ("env", "key"))
    allowed.update(money(x["diff"], signed=True) for x in f["lines"])
    allowed.update([money(f["env_sum"]), money(f["key_sum"]), money(f["key_sum"] - f["env_sum"])])
    identifiers = {r['form'] for r in f['env'] + f['key']} | {x['line'] for x in f['lines']} | {f['total']['line']}
    for node in figure.iter():
        if node.tag not in ('text', 'title', 'desc'):
            continue
        value = ''.join(node.itertext())
        amounts = re.findall(r'[+−-]?\$[\d,]+\.\d{2}', value)
        require(all(a in allowed for a in amounts), "SVG numbers")
        remainder = re.sub(r'[+−-]?\$[\d,]+\.\d{2}', '', value)
        for ident in identifiers:
            remainder = re.sub(r'\b' + re.escape(ident) + r'\b', '', remainder)
        require(not re.search(r'\d', remainder), "SVG numbers")

    def members(root, tag, cls):
        return [n for n in root.iter(tag) if cls in n.get('class', '').split()]

    def coord(node, attr, expected, reason):
        try:
            actual = float(node.get(attr, ''))
        except ValueError:
            raise ValueError(reason) from None
        require(abs(actual - expected) <= .01, reason)

    require(not any(n.get('transform') or n.get('style') for n in figure.iter()), "bar geometry")
    # Compare every bar with the same unit, including both total bars.
    scale = .0006
    measured = 0
    labels = 0
    for kind, rows, x, rect_class in (('env', f['env'], 0, 'tie-slip'), ('key', f['key'], 160, 'tie-key')):
        groups = members(figure, 'g', 'tie-' + kind + '-mark')
        require(len(groups) == len(rows), "slip marks")
        require(len(members(figure, 'rect', rect_class)) == len(rows), "slip marks")
        for i, (group, row) in enumerate(zip(groups, rows)):
            require(group.get('data-index') == str(i), "slip marks")
            rects = members(group, 'rect', rect_class)
            texts = group.findall('./text')
            require(len(rects) == 1 and len(texts) >= 3 and
                    ''.join(texts[0].itertext()) == row['form'] and
                    ''.join(texts[1].itertext()) == row['issuer'] and
                    ''.join(texts[2].itertext()) == money(row['cents']), "slip marks")
            y = 39 + i * 70
            for attr, expected in (('x', 100 - row['cents'] * scale if kind == 'env' else x), ('y', y + 34), ('height', 10), ('width', row['cents'] * scale)):
                coord(rects[0], attr, expected, "bar geometry")
            for node, ty in ((texts[0], y), (texts[1], y + 14), (texts[2], y + 29)):
                coord(node, 'x', x, "slip marks")
                coord(node, 'y', ty, "slip marks")
            if kind == 'env':
                notes = members(group, 'text', 'tie-note')
                expected_note = ('keyed twice' if (row['form'], row['issuer']) == (f['over']['form'], f['over']['issuer'])
                                 else 'not keyed' if (row['form'], row['issuer']) == (f['short']['form'], f['short']['issuer']) else None)
                require([n.text for n in notes] == ([expected_note] if expected_note else []), "slip marks")
            measured += 1
            labels += 3

    expected_links = [(i, j) for i, e in enumerate(f['env']) for j, k in enumerate(f['key'])
                      if (e['form'], e['issuer']) == (k['form'], k['issuer'])]
    links = members(figure, 'path', 'tie-connector')
    require(len(links) == len(expected_links), "connectors")
    for link, (i, j) in zip(links, expected_links):
        require(link.get('data-env') == str(i) and link.get('data-key') == str(j), "connectors")
        a, b = 78 + i * 70, 78 + j * 70
        require(link.get('d') == f'M 100 {a} C 130 {a}, 130 {b}, 160 {b}', "connectors")
        measured += 1
    require(len(list(figure.iter('path'))) == len(expected_links) + 1, 'connectors')
    short_i = next(i for i, r in enumerate(f['env'])
                   if (r['form'], r['issuer']) == (f['short']['form'], f['short']['issuer']))
    gaps = members(figure, 'path', 'tie-gap')
    require(len(gaps) == 1 and gaps[0].get('d') == f'M 100 {78 + short_i * 70} H 145', "connectors")

    line_data = f['lines'] + [{'line': f['total']['line'], 'env': f['env_sum'],
                               'key': f['key_sum'], 'diff': f['key_sum'] - f['env_sum']}]
    groups = members(figure, 'g', 'tie-line')
    require(len(groups) == len(line_data), "line difference")
    for cls in ('tie-line-env', 'tie-line-key', 'tie-diff'):
        require(len(members(figure, 'rect', cls)) == len(line_data), 'line difference')
    for i, (group, line) in enumerate(zip(groups, line_data)):
        require(group.get('data-line') == line['line'], "line difference")
        y = 39 + i * 70
        texts = group.findall('./text')
        require(len(texts) == 6 and ''.join(texts[0].itertext()) == 'Line ' + line['line']
                and ''.join(texts[2].itertext()) == money(line['env'])
                and ''.join(texts[4].itertext()) == money(line['key'])
                and ''.join(texts[5].itertext()) == money(line['diff'], signed=True) +
                (' over' if line['diff'] > 0 else ' short' if line['diff'] < 0 else ' difference'), "line difference")
        for node, tx, ty in ((texts[0], 0, y), (texts[2], 280, y + 15), (texts[4], 280, y + 38), (texts[5], 280, y)):
            coord(node, 'x', tx, 'line difference')
            coord(node, 'y', ty, 'line difference')
        for cls, value, ry in (('tie-line-env', line['env'], y + 19), ('tie-line-key', line['key'], y + 42),
                               ('tie-diff', abs(line['diff']), y + (42 if line['diff'] >= 0 else 19))):
            rects = members(group, 'rect', cls)
            require(len(rects) == 1, "line difference")
            rect = rects[0]
            if cls == 'tie-diff':
                require(rect.get('data-diff') == str(line['diff']) and
                        ('tie-over' if line['diff'] > 0 else 'tie-short') in rect.get('class', '').split(), "line difference")
            for attr, expected in (('x', min(line['env'], line['key']) * scale if cls == 'tie-diff' else 0),
                                   ('y', ry), ('height', 6), ('width', value * scale)):
                coord(rect, attr, expected, "line difference")
            measured += 1
        labels += 4
    require(len(list(figure.iter('rect'))) == len(f['env']) + len(f['key']) + 3 * len(line_data), 'bar geometry')
    require(f['over_line']['diff'] == f['over']['diff'] and f['short_line']['diff'] == f['short']['diff']
            and f['over']['diff'] == -f['short']['diff'] and line_data[-1]['diff'] == 0, "line difference")
    return {'labels': labels, 'marks': measured}


if __name__ == "__main__":
    print("%s: %s" % (PAGE, "written" if write() else "already current"))
