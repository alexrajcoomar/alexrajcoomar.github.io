#!/usr/bin/env python3
"""Generate the Long Room staging shell from the recorded corpus.

Reads content/pieces.json, content/metrics.json, content/resume.json,
content/capabilities.json and the piece files themselves. Writes the
shell pages and a chrome overlay on every other public page. Research
prose is not rewritten.

Idempotent: a second run rewrites nothing when the inputs have not changed.

usage: python3 build/working_file.py
"""
from __future__ import annotations

import csv
import hashlib
import html
import json
import os
import re
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HREF = re.compile(r"""href=["']([^"'#?]+\.html)""", re.I)
CHROME_MARK = "<!--wf-chrome-->"
CHROME_END = "<!--/wf-chrome-->"

SHELL = {
    "index.html",
    "about.html",
    "library.html",
    "research.html",
    "coursework.html",
    "tools.html",
    "selected.html",
    "resume.html",
    "404.html",
}
SKIP = {"admin.html", "googlec5e9495193e427b6.html"}


def load(name):
    with open(os.path.join(ROOT, "content", name), encoding="utf-8") as fh:
        return json.load(fh)


def esc(value):
    return html.escape("" if value is None else str(value), quote=True)


def write_if_changed(path, text):
    full = os.path.join(ROOT, path)
    old = None
    if os.path.exists(full):
        with open(full, encoding="utf-8") as fh:
            old = fh.read()
    if old == text:
        return False
    with open(full, "w", encoding="utf-8") as fh:
        fh.write(text)
    return True


def fmt(n):
    return f"{n:,}"


def minutes(piece, metrics):
    words = metrics.get(piece["slug"], {}).get("words", 0)
    if piece["k"] == "Tool" or words < 1200:
        return None
    return max(1, round(words / 230))


def corpus():
    pieces_doc = load("pieces.json")
    metrics = load("metrics.json")
    resume = load("resume.json")
    caps = load("capabilities.json")
    pieces = pieces_doc["pieces"]
    site = pieces_doc["site"]
    lenses = pieces_doc["lenses"]
    slugs = {p["slug"] for p in pieces}
    urls = {p["url"]: p["slug"] for p in pieces}

    links = set()
    for piece in pieces:
        path = os.path.join(ROOT, piece["url"])
        if not os.path.exists(path):
            continue
        raw = open(path, encoding="utf-8").read()
        for href in HREF.findall(raw):
            name = os.path.basename(href)
            other = urls.get(name)
            if other and other != piece["slug"]:
                links.add((piece["slug"], other))

    roles_for = defaultdict(list)
    for role in lenses["roles"]:
        for slug in role["pieces"]:
            roles_for[slug].append(role["id"])

    records = []
    totals = {"pieces": 0, "words": 0, "figures": 0, "tables": 0}
    by_surface = defaultdict(lambda: {"pieces": 0, "words": 0, "figures": 0, "tables": 0})
    for piece in pieces:
        m = metrics.get(piece["slug"], {})
        rec = {
            "slug": piece["slug"],
            "t": piece["t"],
            "s": piece["s"],
            "k": piece["k"],
            "surface": piece["surface"],
            "c": piece.get("c") or "",
            "d": piece.get("d") or "",
            "u": piece["url"],
            "featured": bool(piece.get("featured")),
            "tags": piece.get("tags") or [],
            "blurb": piece.get("blurb") or piece["s"],
            "demo": piece.get("demo") or "",
            "built_from": piece.get("built_from") or "",
            "w": m.get("words", 0),
            "f": m.get("figures", 0),
            "b": m.get("tables", 0),
            "mins": minutes(piece, metrics),
            "roles": roles_for.get(piece["slug"], []),
        }
        records.append(rec)
        totals["pieces"] += 1
        totals["words"] += rec["w"]
        totals["figures"] += rec["f"]
        totals["tables"] += rec["b"]
        bucket = by_surface[piece["surface"]]
        bucket["pieces"] += 1
        bucket["words"] += rec["w"]
        bucket["figures"] += rec["f"]
        bucket["tables"] += rec["b"]

    return {
        "site": site,
        "lenses": lenses,
        "resume": resume,
        "caps": caps,
        "pieces": records,
        "by_slug": {p["slug"]: p for p in records},
        "links": sorted(links),
        "totals": totals,
        "by_surface": dict(by_surface),
        "provenance": provenance(),
        "desks": desk_briefs(),
        "trails": reading_trails(),
    }


def money(cents):
    return f"${cents / 100:,.2f}"


def provenance():
    """Three recorded findings, each read from a file already in the repo."""
    sino = None
    with open(os.path.join(ROOT, "mscore-results.csv"), encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row["case"] == "Sino-Forest" and row["test_year"] == "FY2010":
                sino = row
                break
    if not sino:
        raise SystemExit("mscore-results.csv is missing Sino-Forest FY2010")
    score = float(sino["M_score"])
    bridge = load("valuation-output.json")["bridge"]
    sign = load("sign-case.json")
    env = sum(row["cents"] for row in sign["envelope"])
    keyed = sum(row["cents"] for row in sign["keyed"])
    return [
        {
            "id": "sino-forest",
            "label": "Sino-Forest FY2010",
            "claim": (
                f"Sino-Forest fiscal 2010 scores {score:.2f} under the form of the model "
                f"used on the page. It does not cross the standard cut-off of -1.78."
            ),
            "figure": f"{score:.2f}",
            "steps": [
                {
                    "k": "Claim",
                    "t": f"M = {score:.2f}, flag at -1.78: {sino['flag_at_-1.78']}. Flag at -2.22: {sino['flag_at_-2.22']}.",
                },
                {
                    "k": "Recorded source",
                    "t": "mscore-results.csv, computed from inputs-as-filed.csv. The filing source named there is the Sino-Forest news release of 15 March 2011.",
                },
                {
                    "k": "Check",
                    "t": "The piece prints the same score and records that zero of three computable test years flag at -1.78 under this form of the model.",
                },
            ],
            "open": "flagged-in-hindsight.html",
            "open_label": "Open Flagged in Hindsight",
            "instrument": "flagged-in-hindsight.html#thr",
            "instrument_label": "Move the cut-off on the piece",
        },
        {
            "id": "dollarama",
            "label": "Dollarama bridge",
            "claim": (
                f"The gap between the maintenance reading of ${bridge['from_value']:.2f} and the "
                f"expansion reading of ${bridge['to_value']:.2f} is ${bridge['gap']:.2f} a share."
            ),
            "figure": f"${bridge['gap']:.2f}",
            "steps": [
                {
                    "k": "Claim",
                    "t": (
                        f"The recorded gap is ${bridge['gap']:.2f}. "
                        f"Average split: growth share ${bridge['growth_share_average']:.2f}, "
                        f"terminal growth ${bridge['terminal_growth_average']:.2f}, "
                        f"published share ${bridge['adjustment']:.2f}."
                    ),
                },
                {
                    "k": "Recorded source",
                    "t": "content/valuation-output.json, bridge block, computed by build/valuation.py from content/valuation-inputs.json.",
                },
                {
                    "k": "Check",
                    "t": "The Dollarama desk prints the same bridge: both orders total the same gap, and the average splits the interaction evenly.",
                },
            ],
            "open": "dollarama-desk.html#where-the-gap-goes",
            "open_label": "Open the Dollarama desk",
            "instrument": "canadian-dcf-cca.html",
            "instrument_label": "Open the valuation write-up",
        },
        {
            "id": "t1-tie",
            "label": "T1 slip reconciliation",
            "claim": (
                f"On the fictional slip file, the envelope and the keyed rows both total {money(env)}. "
                "The totals agree, and the file is still wrong."
            ),
            "figure": money(env),
            "steps": [
                {
                    "k": "Claim",
                    "t": (
                        f"Envelope {money(env)} from {len(sign['envelope'])} slips. "
                        f"Keyed rows {money(keyed)} from {len(sign['keyed'])} rows. "
                        "Bank of Halden's T5 is keyed twice. Corvale Agency's T4A is not keyed."
                    ),
                },
                {
                    "k": "Recorded source",
                    "t": "content/sign-case.json. The names and amounts are fictional. No Taxwide client file is on this site.",
                },
                {
                    "k": "Check",
                    "t": "build/sign_case.py computes every total from those rows. Would you sign? asks the reader to mark the file before the test runs.",
                },
            ],
            "open": "would-you-sign.html",
            "open_label": "Open Would you sign?",
            "instrument": "would-you-sign.html#mark",
            "instrument_label": "Mark the slip file",
        },
    ]


def desk_briefs():
    return {
        "all": {
            "fit": "Start with the work, then the role. Each desk names one proof, one instrument to test, and two pieces to read.",
            "proof_value": "200+",
            "proof_unit": "client files, 2026 filing season",
            "proof_role": "Tax Associate (Co-op), Taxwide Inc.",
            "proof_line": "Prepared 200+ T1 returns in DT Max, verified figures against source records, documented work for review, and wrote plain-language client explanations.",
            "instrument": "would-you-pass",
            "reads": ["flagged-in-hindsight", "dollarama-desk"],
        },
        "audit": {
            "fit": "Audit work here is testing whether the numbers hold: a journal sample marked before it is tested, then a forensic screen run on filings that existed before five Canadian collapses.",
            "proof_value": "200+",
            "proof_unit": "client files, 2026 filing season",
            "proof_role": "Tax Associate (Co-op), Taxwide Inc.",
            "proof_line": "Prepared and reconciled T1 returns, resolving incomplete source documentation before signature.",
            "instrument": "would-you-pass",
            "reads": ["flagged-in-hindsight", "five-shall-paragraphs"],
        },
        "tax": {
            "fit": "Tax work here is reconciling a return to its slips, then carrying Canadian tax into a valuation instead of proxying it with book depreciation.",
            "proof_value": "200+",
            "proof_unit": "client files, 2026 filing season",
            "proof_role": "Tax Associate (Co-op), Taxwide Inc.",
            "proof_line": "Prepared 200+ T1 returns in DT Max and wrote plain-language client explanations of balances owing.",
            "instrument": "would-you-sign",
            "reads": ["canadian-dcf-cca", "us-canada-legal-architecture"],
        },
        "fpa": {
            "fit": "FP&A work here is turning filings into a model and a decision: which assumption moves a valuation, and what a capital deployment case does to ROA.",
            "proof_value": "$575M",
            "proof_unit": "expansion decision, 2025",
            "proof_role": "Pet Valu Strategic Growth Case, team of four",
            "proof_line": "Built three-year pro forma models for two capital deployment strategies, stress-testing ROA, debt to EBITDA and net profit margin.",
            "instrument": "dollarama-desk",
            "reads": ["canadian-dcf-cca", "the-trillion-dollar-vintage"],
        },
        "data": {
            "fit": "Data work here is a question answered with a method written down before the answer is known, and a dashboard built from multi-variable performance data.",
            "proof_value": "CISA",
            "proof_unit": "dashboard competition, 2024",
            "proof_role": "UW CISA Interactive Business Dashboard Competition, team of four",
            "proof_line": "Built the competition dashboard in Tableau and Excel from multi-variable performance datasets analysed in R.",
            "instrument": "disappearing-exception",
            "reads": ["price-of-divergence", "crucible-run-0"],
        },
        "consulting": {
            "fit": "Consulting work here is a hard question broken down, argued from evidence, and written so the person deciding can act on it.",
            "proof_value": "$575M",
            "proof_unit": "expansion decision, 2025",
            "proof_role": "Pet Valu Strategic Growth Case, team of four",
            "proof_line": "Recommended conservative expansion to a simulated CEO and CFO panel on a sustained 16% ROA against a decline from 17% to 10% under the aggressive case.",
            "instrument": "crucible-cockpit",
            "reads": ["the-trillion-dollar-vintage", "whose-losses-count"],
        },
    }


def reading_trails():
    return [
        {
            "id": "forensic",
            "title": "Forensic accounting and fraud screens",
            "note": "A screen run before the collapse, then the cases that mark a file before any test.",
            "pieces": [
                "flagged-in-hindsight",
                "would-you-pass",
                "five-shall-paragraphs",
                "disappearing-exception",
                "crucible-run-c",
            ],
        },
        {
            "id": "valuation",
            "title": "Valuation and Canadian tax",
            "note": "A Dollarama valuation built on capital cost allowance, then the desk that asks which assumption moves the value.",
            "pieces": [
                "dollarama-desk",
                "canadian-dcf-cca",
                "the-trillion-dollar-vintage",
                "chip-ledger",
                "potter-ledger",
            ],
        },
        {
            "id": "controls",
            "title": "Accounting controls and systems",
            "note": "Revenue recognition, inventory tests, and the course shelf that holds the reporting rules.",
            "pieces": [
                "ifrs15-judgment-trainer",
                "ifrs15-verification-memo",
                "afm291-revenue-atlas",
                "afm291-inventory-gap-map",
                "afm291-reconciliation",
            ],
        },
        {
            "id": "technical",
            "title": "AI and technical analysis",
            "note": "Claim auditing, a locked backtest, and a laboratory of emergent pattern.",
            "pieces": [
                "crucible-cockpit",
                "crucible-run-0",
                "morphogenesis",
                "transformers-study-guide",
                "price-of-divergence",
            ],
        },
    ]


def mark_svg():
    return (
        '<svg class="wf-mark" viewBox="0 0 64 64" width="22" height="22" fill="none" '
        'stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" '
        'aria-hidden="true" focusable="false">'
        '<path d="M12 56 L32 6 L52 56" stroke-width="3.4"/>'
        '<path d="M20 38 H44" stroke-width="3.4"/>'
        '<path d="M32 36 L51 56" stroke-width="3.4"/>'
        "</svg>"
    )


def theme_script():
    return """<script>
(function(){var t=null;try{t=localStorage.getItem('theme');}catch(e){}
try{var q=new URLSearchParams(location.search).get('theme'); if(q==='light'||q==='dark') t=q;}catch(e){}
document.documentElement.setAttribute('data-theme',t==='light'?'light':'dark');
document.documentElement.className+=' js';})();
</script>"""


def head(title, description, canonical, current):
    return f"""<!DOCTYPE html>
<html lang="en-CA">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<meta name="color-scheme" content="light dark">
<meta name="author" content="Leesharam Alexander Rajcoomar">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Alex Rajcoomar">
<meta property="og:url" content="https://alexrajcoomar.net/{esc(canonical)}">
<meta property="og:image" content="https://alexrajcoomar.net/og-card.png">
<link rel="canonical" href="https://alexrajcoomar.net/{esc(canonical)}">
<link rel="preload" href="InterVariable-sub.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="working-file.css">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'><rect width='64' height='64' fill='%231c1914'/><g fill='none' stroke='%23f3eee3' stroke-linecap='round' stroke-linejoin='round'><path d='M12 56 L32 6 L52 56' stroke-width='4.95'/><path d='M20 38 H44' stroke-width='4.95'/><path d='M32 36 L51 56' stroke-width='4.95'/></g></svg>">
{theme_script()}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
{header(current)}
"""


def header(current):
    items = [
        ("index.html", "Home"),
        ("selected.html", "Hire"),
        ("library.html", "Work"),
        ("atlas.html", "Atlas"),
        ("about.html", "About"),
    ]
    nav = []
    for href, label in items:
        cur = ' aria-current="page"' if href == current else ""
        nav.append(f'<a href="{href}"{cur}>{label}</a>')
    return f"""<header class="wf-top">
  <div class="wf-bar">
    <a class="wf-brand" href="index.html">{mark_svg()}Alex Rajcoomar <i>working file</i></a>
    <nav class="wf-nav" aria-label="Sections">{''.join(nav)}</nav>
    <div class="wf-tools">
      <a class="wf-hire" href="resume.html">Resume</a>
      <button class="wf-btn" type="button" id="wf-searchbtn">Search <kbd>/</kbd></button>
      <div class="wf-theme" role="group" aria-label="Theme">
        <button type="button" data-pick="dark" aria-pressed="false">Night ledger</button>
        <button type="button" data-pick="light" aria-pressed="false">Working paper</button>
      </div>
    </div>
  </div>
</header>
"""


def footer(data):
    t = data["totals"]
    return f"""<footer class="wf-foot">
  <div class="shell">
    <p>Available for co-op, January to April 2027.
      <a href="resume.html">Resume</a>
      <a href="mailto:leesharamrajcoomar@gmail.com">leesharamrajcoomar@gmail.com</a>
    </p>
    <p class="small">{t['pieces']} pieces, {fmt(t['words'])} words, {fmt(t['figures'])} figures, {fmt(t['tables'])} tables.
      Counts come from the published files. The original Atlas, colophon and controls remain reachable.</p>
    <p class="row">
      <a href="library.html">Reading room</a>
      <a href="research.html">Research</a>
      <a href="coursework.html">Coursework</a>
      <a href="tools.html">Tools</a>
      <a href="colophon.html">How this is built</a>
      <a href="controls.html">Controls</a>
    </p>
    <p class="small">&copy; 2026 Leesharam Alexander Rajcoomar</p>
  </div>
</footer>
{search_dialog(data)}
<script type="application/json" id="wf-corpus">{json.dumps({"pieces": data["pieces"], "links": data["links"], "provenance": data["provenance"], "desks": data["desks"], "trails": data["trails"]}, ensure_ascii=True, separators=(",", ":"))}</script>
<script src="working-file.js" defer></script>
</body>
</html>
"""


def search_dialog(data):
    return f"""<dialog class="wf-search" id="wf-search" aria-label="Command and search palette">
  <form method="dialog">
    <input id="wf-q" type="search" placeholder="Search {data['totals']['pieces']} pieces, or jump to a desk" autocomplete="off" spellcheck="false" role="combobox" aria-expanded="true" aria-controls="wf-hits">
  </form>
  <ul id="wf-hits" role="listbox" aria-label="Results"></ul>
  <p class="wf-search-foot"><kbd>/</kbd> or <kbd>Ctrl</kbd><kbd>K</kbd> opens this palette. Escape closes it.</p>
</dialog>
"""


def proof_taxwide():
    return """<aside class="proof">
  <b>200+</b>
  <span>client files, 2026 filing season</span>
  <p class="proof-role">Tax Associate (Co-op), Taxwide Inc.</p>
  <p>Prepared 200+ T1 returns in DT Max, verified figures against source records, documented work for review, and wrote plain-language client explanations.</p>
</aside>"""


def proof_petvalu():
    return """<aside class="proof">
  <b>$575M</b>
  <span>expansion decision, 2025</span>
  <p class="proof-role">Pet Valu Strategic Growth Case, team of four</p>
  <p>Built three-year pro forma models for two capital deployment strategies, stress-testing ROA, debt to EBITDA and net profit margin.</p>
</aside>"""


def flagship_list(data, slugs):
    items = []
    for i, slug in enumerate(slugs[:3], 1):
        p = data["by_slug"][slug]
        items.append(
            f'<li><a href="{esc(p["u"])}"><i>0{i}</i><b>{esc(p["t"])}</b><span>{esc(p["s"])}</span></a></li>'
        )
    return '<ol class="flagships">' + "".join(items) + "</ol>"


def desk_panel(data, role, hidden):
    hide = " hidden" if hidden else ""
    proof = proof_petvalu() if role["id"] in {"fpa", "consulting"} else proof_taxwide()
    skills = "".join(f"<li>{esc(s)}</li>" for s in role["skills"])
    more = max(0, len(role["pieces"]) - 3)
    return f"""<div class="desk" data-desk-panel="{esc(role['id'])}"{hide}>
  <div>
    <h3>{esc(role['label'])}</h3>
    <p>{esc(role['line'])}</p>
    <p class="kicker">Skills the pieces evidence</p>
    <ul>{skills}</ul>
    <p class="small">{more} more pieces for this role are in the reading room.</p>
    <p><a href="library.html?role={esc(role['id'])}">Open the {esc(role['label'])} shelf</a></p>
  </div>
  <div>
    {proof}
    <p class="kicker" style="margin-top:1rem">Open first</p>
    {flagship_list(data, role['pieces'])}
  </div>
</div>"""


def page_index(data):
    site = data["site"]
    t = data["totals"]
    roles = data["lenses"]["roles"]
    tabs = ['<button type="button" data-desk="all" aria-selected="true">Everything</button>']
    panels = [
        f"""<div class="desk" data-desk-panel="all">
  <div>
    <h3>Start with the work, then the role.</h3>
    <p>Choose a desk and the file opens on the three pieces to read first, the practice that belongs to that desk, and the skills those pieces actually show.</p>
    <p>Audit, tax, FP&amp;A, data and consulting each have a desk. The reading room holds the rest of the file.</p>
  </div>
  <div>
    <p class="kicker">Open first, any desk</p>
    {flagship_list(data, ["flagged-in-hindsight", "would-you-sign", "dollarama-desk"])}
  </div>
</div>"""
    ]
    for role in roles:
        tabs.append(
            f'<button type="button" data-desk="{esc(role["id"])}" aria-selected="false">{esc(role["label"])}</button>'
        )
        panels.append(desk_panel(data, role, True))

    featured = [p for p in data["pieces"] if p["featured"]]
    cards = "".join(card_html(p) for p in featured)
    instruments = [p for p in data["pieces"] if p["slug"] in {
        "would-you-pass", "would-you-sign", "dollarama-desk",
        "disappearing-exception", "t1-review-diagnostic",
    }]
    inst = "".join(card_html(p) for p in instruments)

    briefs = data["desks"]
    brief_html = []
    for key, brief in briefs.items():
        inst = data["by_slug"][brief["instrument"]]
        reads = "".join(
            f'<li><a href="{esc(data["by_slug"][slug]["u"])}"><b>{esc(data["by_slug"][slug]["t"])}</b>'
            f'<span>{esc(data["by_slug"][slug]["s"])}</span></a></li>'
            for slug in brief["reads"]
        )
        hidden = "" if key == "all" else " hidden"
        brief_html.append(
            f"""<article class="brief" data-brief="{esc(key)}"{hidden}>
  <p class="kicker">Thirty-second briefing</p>
  <p class="brief-fit">{esc(brief['fit'])}</p>
  <div class="brief-grid">
    <aside class="proof">
      <b>{esc(brief['proof_value'])}</b>
      <span>{esc(brief['proof_unit'])}</span>
      <p class="proof-role">{esc(brief['proof_role'])}</p>
      <p>{esc(brief['proof_line'])}</p>
    </aside>
    <div>
      <p class="kicker">Test this now</p>
      <a class="instrument" href="{esc(inst['u'])}"><b>{esc(inst['t'])}</b><span>{esc(inst['s'])}</span></a>
      <p class="kicker">Read next</p>
      <ol class="flagships">{reads}</ol>
    </div>
  </div>
</article>"""
        )

    claims = []
    for item in data["provenance"]:
        steps = "".join(
            f'<li><span>{esc(step["k"])}</span><p>{esc(step["t"])}</p></li>' for step in item["steps"]
        )
        claims.append(
            f"""<article class="claim-card" data-claim="{esc(item['id'])}">
  <button type="button" class="claim-open" aria-expanded="false" aria-controls="chain-{esc(item['id'])}">
    <span class="kicker">{esc(item['label'])}</span>
    <b>{esc(item['figure'])}</b>
    <span>{esc(item['claim'])}</span>
  </button>
  <ol class="chain" id="chain-{esc(item['id'])}" hidden>{steps}
    <li class="chain-acts">
      <a class="btn-go" href="{esc(item['open'])}">{esc(item['open_label'])}</a>
      <a class="btn-line" href="{esc(item['instrument'])}">{esc(item['instrument_label'])}</a>
    </li>
  </ol>
</article>"""
        )

    body = f"""<main id="main">
<section class="threshold shell">
  <p class="kicker">{esc(site.get('standing', '2B'))} · Waterloo AFM Analytics · January to April 2027</p>
  <div class="threshold-grid">
    <div>
      <h1 class="display">Alex<br>Rajcoomar</h1>
      <p class="lede">Second-year Honours Accounting and Financial Management student in the Analytics stream, on the CPA path, interested in forensic accounting. Targeting Winter 2027 co-op roles in audit, tax, FP&amp;A, data analytics and consulting.</p>
      <p class="claim">I make arguments you can <em>audit</em>.</p>
      <div class="actions">
        <a class="btn-go" href="selected.html">Open the hiring file</a>
        <a class="btn-line" href="library.html">Enter the reading room</a>
        <a class="btn-line" href="resume.html">Resume</a>
      </div>
    </div>
    <div id="hero-brief">
      {''.join(brief_html)}
    </div>
  </div>
  <dl class="facts">
    <div><dt>Pieces</dt><dd>{t['pieces']}</dd></div>
    <div><dt>Words</dt><dd>{fmt(t['words'])}</dd></div>
    <div><dt>Figures</dt><dd>{fmt(t['figures'])}</dd></div>
    <div><dt>Tables</dt><dd>{fmt(t['tables'])}</dd></div>
  </dl>
</section>

<section class="band" id="trace">
  <div class="shell">
    <p class="kicker">The evidence board</p>
    <h2>Trace a claim</h2>
    <p class="note">Three findings already on the record. Open one and the chain runs from the claim to the file that holds it, then to the check, then to the piece or the instrument.</p>
    <div class="board">{''.join(claims)}</div>
  </div>
</section>

<section class="band">
  <div class="shell">
    <p class="kicker">The desks</p>
    <h2>I am hiring for</h2>
    <p class="note">Choose a desk. The briefing above reframes with it. The address keeps the desk, so a hiring reader can be sent straight to it.</p>
    <div class="desk-tabs" role="tablist" aria-label="Hiring desks">{''.join(tabs)}</div>
    {''.join(panels)}
  </div>
</section>

<section class="band">
  <div class="shell">
    <p class="kicker">Two speeds</p>
    <h2>Thirty seconds, or an hour</h2>
    <div class="hour">
      <article>
        <h3>Thirty seconds</h3>
        <p>Name, term, Taxwide, resume. Then one desk.</p>
        <ol>
          <li><a href="resume.html">Resume</a></li>
          <li><a href="selected.html">Hiring file</a></li>
          <li><a href="mailto:leesharamrajcoomar@gmail.com">Email</a></li>
        </ol>
      </article>
      <article>
        <h3>Ten minutes</h3>
        <p>Mark a file before it is tested, then read the finding.</p>
        <ol>
          <li><a href="would-you-pass.html">Would you pass the journal?</a></li>
          <li><a href="would-you-sign.html">Would you sign?</a></li>
          <li><a href="dollarama-desk.html">The Dollarama desk</a></li>
        </ol>
      </article>
      <article>
        <h3>An hour</h3>
        <p>One argument, one valuation, one map of the rest.</p>
        <ol>
          <li><a href="flagged-in-hindsight.html">Flagged in Hindsight</a></li>
          <li><a href="canadian-dcf-cca.html">The tax base nobody discloses</a></li>
          <li><a href="library.html#stacks">The stacks</a></li>
        </ol>
      </article>
    </div>
  </div>
</section>

<section class="band" id="stacks">
  <div class="shell">
    <p class="kicker">The stacks</p>
    <h2>Seventy-eight pieces, as documents rather than dots</h2>
    <p class="note">The Atlas still holds every section on a sphere. This map is the readable layer above it: one mark per piece, sized by measured words, joined only where one document's prose links to another.</p>
    {map_block(data)}
  </div>
</section>

<section class="band">
  <div class="shell">
    <p class="kicker">Decision instruments</p>
    <h2>Mark the file before the test runs</h2>
    <p class="note">Five instruments a reader can mark before any test runs. They sit on the ten-minute path.</p>
    <div class="cards">{inst}</div>
  </div>
</section>

<section class="band">
  <div class="shell">
    <p class="kicker">Featured arguments</p>
    <h2>Seven pieces to read in depth</h2>
    <div class="cards">{cards}</div>
    <p style="margin-top:1rem"><a href="library.html">All {t['pieces']} pieces in the reading room</a></p>
  </div>
</section>
</main>
"""
    desc = (
        "Alex Rajcoomar, Waterloo AFM Analytics. Available for co-op, January to April 2027. "
        "Tax Associate (Co-op), Taxwide Inc. 200+ client files. Research, tools and decision instruments."
    )
    return head("Alex Rajcoomar · working file", desc, "", "index.html") + body + footer(data)


def map_block(data):
    roles = [("all", "All desks")] + [(r["id"], r["label"]) for r in data["lenses"]["roles"]]
    role_chips = "".join(
        f'<button class="chip" type="button" data-map-filter="role" data-value="{esc(val)}" aria-pressed="{"true" if val == "all" else "false"}">{esc(label)}</button>'
        for val, label in roles
    )
    kind_chips = "".join(
        f'<button class="chip" type="button" data-map-filter="kind" data-value="{esc(val)}" aria-pressed="{"true" if val == "all" else "false"}">{esc(label)}</button>'
        for val, label in [("all", "All kinds"), ("essay", "Essays"), ("tool", "Tools"), ("reference", "References")]
    )
    origin_chips = "".join(
        f'<button class="chip" type="button" data-map-filter="surface" data-value="{esc(val)}" aria-pressed="{"true" if val == "all" else "false"}">{esc(label)}</button>'
        for val, label in [("all", "All origins"), ("independent", "Independent"), ("course", "Coursework"), ("personal", "Personal")]
    )
    nodes = "".join(
        f'<button type="button" class="map-node" data-slug="{esc(p["slug"])}" aria-label="{esc(p["t"])}, {esc(p["k"])}, {esc(p["surface"])}">{esc(p["t"])}</button>'
        for p in data["pieces"]
    )
    return f"""<div class="map-filters" aria-label="Filter the map">
  <div class="filter-row">{role_chips}</div>
  <div class="filter-row">{kind_chips}</div>
  <div class="filter-row">{origin_chips}</div>
</div>
<div class="map-wrap">
  <div>
    <canvas id="wf-map" tabindex="0" role="application" aria-label="Map of every listed piece. Use arrow keys to move, Enter to inspect, Escape to clear."></canvas>
    <p class="map-legend"><span><i class="lg-ind"></i>Independent</span><span><i class="lg-crs"></i>Coursework</span><span><i class="lg-per"></i>Personal</span></p>
    <div class="map-nodes" id="wf-map-nodes">{nodes}</div>
    <noscript><p class="note">The map needs a browser that runs scripts. The reading room list does not.</p></noscript>
  </div>
  <aside class="map-card inspector" id="wf-map-card" aria-live="polite">
    <h3>Inspector</h3>
    <p>Each mark is one piece. A line is a link one document's prose makes to another. Tab to the map, then use the arrow keys.</p>
  </aside>
</div>
<details class="map-list">
  <summary>Every piece on the map, as a list</summary>
  <ol>
    {''.join(f'<li><a href="{esc(p["u"])}">{esc(p["t"])}</a></li>' for p in data["pieces"])}
  </ol>
</details>
<p class="small"><a href="atlas.html">Open the Atlas: every section, on one sphere</a></p>
"""


def card_html(p):
    bits = [p["k"], p["surface"]]
    if p["c"]:
        bits.append(p["c"])
    if p["mins"]:
        bits.append(f"{p['mins']} min")
    bits.append(f"{fmt(p['w'])} words")
    search = " ".join([p["t"], p["s"], p["k"], p["surface"], p["c"], " ".join(p["tags"])]).lower()
    roles = " ".join(p["roles"])
    return (
        f'<a class="card" href="{esc(p["u"])}" data-slug="{esc(p["slug"])}" data-kind="{esc(p["k"].lower())}" '
        f'data-surface="{esc(p["surface"])}" data-roles="{esc(roles)}" data-search="{esc(search)}">'
        f'<h3>{esc(p["t"])}</h3><p class="s">{esc(p["s"])}</p>'
        f'<p class="meta">{esc(" · ".join(bits))}</p></a>'
    )


def library_filters(data, role_preselect=""):
    kinds = [("all", "All kinds"), ("essay", "Essays"), ("tool", "Tools"), ("reference", "References")]
    surfaces = [("all", "All origins"), ("independent", "Independent"), ("course", "Coursework"), ("personal", "Personal")]
    roles = [("all", "All roles")] + [(r["id"], r["label"]) for r in data["lenses"]["roles"]]
    def chips(key, pairs, selected):
        out = []
        for val, label in pairs:
            pressed = "true" if val == selected else "false"
            out.append(
                f'<button class="chip" type="button" data-filter="{key}" data-value="{esc(val)}" aria-pressed="{pressed}">{esc(label)}</button>'
            )
        return "".join(out)
    return f"""<div class="filters">
  <label class="skip" for="lib-q">Search the reading room</label>
  <input id="lib-q" type="search" placeholder="Search titles, standfirsts, tags" autocomplete="off">
  <div class="filter-row">{chips("kind", kinds, "all")}</div>
  <div class="filter-row">{chips("surface", surfaces, "all")}</div>
  <div class="filter-row">{chips("role", roles, role_preselect or "all")}</div>
</div>
<p class="countline" id="lib-count">Showing {data['totals']['pieces']} of {data['totals']['pieces']} pieces</p>
"""


def trail_html(data, trail):
    items = []
    for slug in trail["pieces"]:
        p = data["by_slug"].get(slug)
        if not p:
            continue
        items.append(f'<li><a href="{esc(p["u"])}">{esc(p["t"])}</a></li>')
    return (
        f'<article class="trail"><h3>{esc(trail["title"])}</h3>'
        f'<p>{esc(trail["note"])}</p><ol>{"".join(items)}</ol></article>'
    )


def page_library(data):
    cards = "".join(card_html(p) for p in data["pieces"])
    body = f"""<main id="main">
<section class="threshold shell">
  <p class="kicker">Reading room</p>
  <h1 class="display">The stacks</h1>
  <p class="lede">All {data['totals']['pieces']} pieces, searchable by title, standfirst, tag, origin and hiring desk. The map is the same corpus drawn as documents and the links their prose actually makes.</p>
</section>
<section class="band" id="trails">
  <div class="shell">
    <p class="kicker">Reading trails</p>
    <h2>Four ways through an hour</h2>
    <div class="trails">{''.join(trail_html(data, trail) for trail in data['trails'])}</div>
  </div>
</section>
<section class="band" id="stacks">
  <div class="shell">
    {map_block(data)}
  </div>
</section>
<section class="band">
  <div class="shell">
    {library_filters(data)}
    <div class="cards">{cards}</div>
    <noscript>
      <ol>
        {''.join(f'<li><a href="{esc(p["u"])}">{esc(p["t"])}</a>: {esc(p["s"])}</li>' for p in data["pieces"])}
      </ol>
    </noscript>
  </div>
</section>
</main>
"""
    return head("Reading room · Alex Rajcoomar", "The full reading room: 78 pieces, filters, and a document-level connection map.", "library.html", "library.html") + body + footer(data)


def page_shelf(data, surface, title, lede, current):
    pieces = [p for p in data["pieces"] if p["surface"] == surface] if surface else [p for p in data["pieces"] if p["k"] == "Tool"]
    if current == "tools.html":
        pieces = [p for p in data["pieces"] if p["k"] == "Tool"]
    cards = "".join(card_html(p) for p in pieces)
    body = f"""<main id="main">
<section class="threshold shell">
  <p class="kicker">Reading room</p>
  <h1 class="display">{esc(title)}</h1>
  <p class="lede">{lede}</p>
  <p><a href="library.html">Back to the whole room</a></p>
</section>
<section class="band">
  <div class="shell">
    <div class="cards">{cards}</div>
  </div>
</section>
</main>
"""
    return head(f"{title} · Alex Rajcoomar", lede, current, "library.html") + body + footer(data)


def page_selected(data):
    roles = data["lenses"]["roles"]
    blocks = []
    for role in roles:
        blocks.append(f'<section class="band" id="{esc(role["id"])}"><div class="shell">')
        blocks.append(f'<p class="kicker">Hiring desk</p>')
        blocks.append(desk_panel(data, role, False))
        blocks.append("</div></section>")
    featured = "".join(card_html(p) for p in data["pieces"] if p["featured"])
    body = f"""<main id="main">
<section class="threshold shell">
  <p class="kicker">Hiring file</p>
  <h1 class="display">Thirty seconds,<br>then the work</h1>
  <p class="lede">Alex Rajcoomar, Waterloo AFM Analytics, available January to April 2027. First co-op term at Taxwide: 200+ T1 returns. Choose a desk, open the first piece, or read the resume.</p>
  <div class="actions">
    <a class="btn-go" href="resume.html">Resume</a>
    <a class="btn-line" href="mailto:leesharamrajcoomar@gmail.com">Email Alex</a>
    <a class="btn-line" href="Alex-Rajcoomar-Resume.pdf">PDF</a>
  </div>
</section>
{''.join(blocks)}
<section class="band">
  <div class="shell">
    <h2>Featured arguments</h2>
    <div class="cards">{featured}</div>
  </div>
</section>
</main>
"""
    return head("Hiring file · Alex Rajcoomar", "Hiring file for Winter 2027 co-op: audit, tax, FP&A, data and consulting desks.", "selected.html", "selected.html") + body + footer(data)


def page_resume(data):
    r = data["resume"]
    edu = r["education"][0]
    awards = ", ".join(edu.get("awards") or [])
    courses = []
    for block in edu.get("coursework") or []:
        courses.append(f"<p><b>{esc(block['label'])}</b> {esc(', '.join(block['items']))}</p>")
    activities = "; ".join(edu.get("activities") or [])
    exp_html = []
    for job in r["experience"]:
        lines = "".join(f"<li>{esc(line)}</li>" for line in job["lines"])
        exp_html.append(
            f'<div class="rrow"><p class="rwhen">{esc(job["from"])} to {esc(job["to"])}</p>'
            f'<div class="rwhat"><h3>{esc(job["title"])}</h3><p>{esc(job["employer"])}, {esc(job["place"])}</p>'
            f"<ul>{lines}</ul></div></div>"
        )
    proj_html = []
    for proj in r["projects"]:
        lines = "".join(f"<li>{esc(line)}</li>" for line in proj["lines"])
        proj_html.append(
            f'<div class="rrow"><p class="rwhen">{esc(proj["when"])}</p>'
            f'<div class="rwhat"><h3>{esc(proj["title"])}</h3><p>{esc(proj.get("note") or "")}</p>'
            f"<ul>{lines}</ul></div></div>"
        )
    skills = []
    for group in r["skills"]:
        skills.append(
            f'<div class="rrow"><p class="rwhen">{esc(group["group"])}</p>'
            f'<div class="rwhat"><p>{esc(", ".join(group["items"]))}</p></div></div>'
        )
    service = []
    for group in r.get("service") or []:
        service.append(
            f'<div class="rrow"><p class="rwhen">{esc(group["group"])}</p>'
            f'<div class="rwhat"><p>{esc(", ".join(group["items"]))}</p></div></div>'
        )
    t = data["totals"]
    body = f"""<main id="main">
<section class="threshold shell">
  <p class="kicker">Resume</p>
  <h1 class="display">Leesharam Alexander<br>Rajcoomar</h1>
  <p class="lede">Accounting and Financial Management, Analytics stream, University of Waterloo. Standing 2B. Available for co-op, January to April 2027.</p>
  <div class="actions">
    <a class="btn-go" href="Alex-Rajcoomar-Resume.pdf" download>Download PDF</a>
    <a class="btn-line" href="mailto:leesharamrajcoomar@gmail.com">leesharamrajcoomar@gmail.com</a>
  </div>
  {proof_taxwide()}
</section>
<section class="band"><div class="shell resume-block">
  <h2>Education</h2>
  <div class="rrow"><p class="rwhen">{esc(edu['from'])} to {esc(edu['to'])}</p>
  <div class="rwhat"><h3>{esc(edu['credential'])}</h3><p>{esc(edu['institution'])}</p>
  <p>Awards: {esc(awards)}</p>
  {''.join(courses)}
  <p>Activities: {esc(activities)}</p></div></div>
</div></section>
<section class="band"><div class="shell resume-block">
  <h2>Experience</h2>
  {''.join(exp_html)}
</div></section>
<section class="band"><div class="shell resume-block">
  <h2>Class projects and competitions</h2>
  {''.join(proj_html)}
</div></section>
<section class="band"><div class="shell resume-block">
  <h2>Tools and methods</h2>
  {''.join(skills)}
</div></section>
<section class="band"><div class="shell resume-block">
  <h2>Volunteering</h2>
  {''.join(service)}
</div></section>
<section class="band"><div class="shell resume-block">
  <h2>The site, measured</h2>
  <p>{t['pieces']} pieces, {fmt(t['words'])} words, {fmt(t['figures'])} figures, {fmt(t['tables'])} tables. Counted from the published files.</p>
  <p>This site is directed, checked and maintained with AI coding tools.</p>
</div></section>
</main>
"""
    return head("Resume · Alex Rajcoomar", "Resume of Leesharam Alexander Rajcoomar, Waterloo AFM Analytics, Winter 2027 co-op.", "resume.html", "resume.html") + body + footer(data)


def page_about(data):
    caps = data["caps"]["capabilities"]
    labels = {
        "evidence": "Evidence discipline",
        "reporting": "Financial reporting",
        "canadian": "Canadian tax and law",
        "building": "Building the thing",
    }
    cap_html = []
    for key, block in caps.items():
        names = []
        for slug in block["pieces"]:
            p = data["by_slug"].get(slug)
            if p:
                names.append(f'<a href="{esc(p["u"])}">{esc(p["t"])}</a>')
        gap = f'<p class="small">{esc(block["gap"])}</p>' if block.get("gap") else ""
        cap_html.append(
            f'<article class="cap"><h3>{esc(labels.get(key, key))}</h3>'
            f'<p>{len(block["pieces"])} pieces declared in the capability map.</p>'
            f'<p>{", ".join(names)}</p>{gap}</article>'
        )
    body = f"""<main id="main">
<section class="threshold shell">
  <p class="kicker">About</p>
  <h1 class="display">Leesharam Alexander<br>Rajcoomar</h1>
  <div class="about-grid">
    <div>
      <p class="lede">Alex, 2B, Accounting and Financial Management, Analytics stream, University of Waterloo. Honours co-op, CPA path, interested in forensic accounting.</p>
      <p>Most of what I publish starts as a problem I have: a course that will not stay in my head, a claim I do not believe, a process I keep repeating by hand. The output lives here, running, where anyone can use it.</p>
      <p>I direct, check and maintain this site with AI coding tools. The research, calculations and source files remain the record.</p>
      <p><a href="mailto:leesharamrajcoomar@gmail.com">leesharamrajcoomar@gmail.com</a></p>
    </div>
    {proof_taxwide()}
  </div>
</section>
<section class="band"><div class="shell">
  <h2>What the portfolio is for</h2>
  <p class="note">Winter 2027 co-op: audit, tax, FP&amp;A, data analytics and consulting. The hiring file opens on those desks.</p>
  <p>University of Waterloo CISA dashboard competition, team of four, using R, Tableau and Excel. Pet Valu Strategic Growth Case, team of four, 2025.</p>
</div></section>
<section class="band"><div class="shell">
  <h2>Four capabilities, and the pieces that evidence them</h2>
  <p class="note">Membership is a reading, declared in content/capabilities.json. A piece may sit in more than one set.</p>
  {''.join(cap_html)}
</div></section>
<section class="band"><div class="shell">
  <h2>A note on the material</h2>
  <p>These are my own artefacts, written for my own use. They are not course materials, not official solutions, and not a substitute for the standards themselves. Where a figure or a rule matters, check the primary source: the CPA Canada Handbook, the Income Tax Act, or the CRA.</p>
</div></section>
</main>
"""
    return head("About · Alex Rajcoomar", "About Alex Rajcoomar, Waterloo AFM Analytics, Winter 2027 co-op.", "about.html", "about.html") + body + footer(data)


def page_404(data):
    body = """<main id="main" class="lost shell">
  <p class="kicker">404</p>
  <h1 class="display">That page is not here.</h1>
  <p class="lede">The address may have a typo, or the piece may have been renamed. The reading room holds every listed piece.</p>
  <p>Following an old reader link? Open <a id="reader-target" href="/flagged-in-hindsight.html">Flagged in Hindsight</a>.</p>
  <script>
    if (location.pathname === "/reader.html") location.replace(document.getElementById("reader-target").href);
  </script>
  <div class="actions">
    <a class="btn-go" href="/library.html">Open the reading room</a>
    <a class="btn-line" href="/index.html">Home</a>
  </div>
</main>
"""
    return head("Not found · Alex Rajcoomar", "That page is not here.", "404.html", "") + body + footer(data)


def chrome_block():
    return (
        f"{CHROME_MARK}\n"
        '<link rel="stylesheet" href="working-file-chrome.css">\n'
        "<script>(function(){try{var t=localStorage.getItem('theme');"
        "if(t==='light'||t==='dark')document.documentElement.setAttribute('data-theme',t);"
        "}catch(e){}})();</script>\n"
        f"{CHROME_END}\n"
    )


def inject_chrome(path):
    full = os.path.join(ROOT, path)
    raw = open(full, encoding="utf-8").read()
    block = chrome_block()
    if CHROME_MARK in raw:
        new = re.sub(
            re.escape(CHROME_MARK) + r".*?" + re.escape(CHROME_END) + r"\n?",
            block,
            raw,
            count=1,
            flags=re.S,
        )
    elif "</head>" in raw:
        new = raw.replace("</head>", block + "</head>", 1)
    else:
        return False
    # Point return-bar labels at the new information architecture, without
    # touching the research body.
    new = new.replace(
        '<a href="research.html">Research</a><a href="atlas.html">Atlas</a><a href="library.html">All work</a>',
        '<a href="selected.html">Hire</a><a href="library.html">Work</a><a href="atlas.html">Atlas</a>',
    )
    if new == raw:
        return False
    with open(full, "w", encoding="utf-8") as fh:
        fh.write(new)
    return True


def main():
    data = corpus()
    changed = []
    pages = {
        "index.html": page_index(data),
        "library.html": page_library(data),
        "research.html": page_shelf(
            data,
            "independent",
            "Research and writing",
            f"{data['by_surface']['independent']['pieces']} pieces where the argument is the point. {fmt(data['by_surface']['independent']['words'])} words.",
            "research.html",
        ),
        "coursework.html": page_shelf(
            data,
            "course",
            "Coursework",
            f"{data['by_surface']['course']['pieces']} pieces built while taking a course. {fmt(data['by_surface']['course']['words'])} words.",
            "coursework.html",
        ),
        "tools.html": page_shelf(
            data,
            None,
            "Interactive tools",
            "Things you use rather than read. Each opens and runs in the browser.",
            "tools.html",
        ),
        "selected.html": page_selected(data),
        "resume.html": page_resume(data),
        "about.html": page_about(data),
        "404.html": page_404(data),
    }
    for name, text in pages.items():
        if write_if_changed(name, text):
            changed.append(name)

    for name in sorted(os.listdir(ROOT)):
        if not name.endswith(".html"):
            continue
        if name in SHELL or name in SKIP:
            continue
        if inject_chrome(name):
            changed.append(name)

    digest = hashlib.sha256(
        json.dumps({"totals": data["totals"], "links": len(data["links"])}, sort_keys=True).encode()
    ).hexdigest()[:12]
    if changed:
        print("rewrote:", ", ".join(changed))
    else:
        print("rewrote: nothing")
    print(
        f"corpus {data['totals']['pieces']} pieces, {data['totals']['words']} words, "
        f"{len(data['links'])} directed prose links, digest {digest}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
