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
    }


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
<script type="application/json" id="wf-corpus">{json.dumps({"pieces": data["pieces"], "links": data["links"]}, ensure_ascii=True, separators=(",", ":"))}</script>
<script src="working-file.js" defer></script>
</body>
</html>
"""


def search_dialog(data):
    return f"""<dialog class="wf-search" id="wf-search" aria-label="Search all work">
  <form method="dialog">
    <input id="wf-q" type="search" placeholder="Search {data['totals']['pieces']} pieces" autocomplete="off" spellcheck="false">
  </form>
  <ul id="wf-hits" role="listbox" aria-label="Results"></ul>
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
    {proof_taxwide()}
  </div>
  <dl class="facts">
    <div><dt>Pieces</dt><dd>{t['pieces']}</dd></div>
    <div><dt>Words</dt><dd>{fmt(t['words'])}</dd></div>
    <div><dt>Figures</dt><dd>{fmt(t['figures'])}</dd></div>
    <div><dt>Tables</dt><dd>{fmt(t['tables'])}</dd></div>
  </dl>
</section>

<section class="band">
  <div class="shell">
    <p class="kicker">The desks</p>
    <h2>I am hiring for</h2>
    <p class="note">Choose a desk. Each one names the practice that belongs to it, the skills the pieces show, and three pieces to open first.</p>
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
    return f"""<div class="map-wrap">
  <div>
    <canvas id="wf-map" role="img" aria-label="Map of every listed piece. Independent work is filled carbon, coursework is an open ring, personal work is pencil. Lines are recorded prose links."></canvas>
    <p class="map-legend"><span><i class="lg-ind"></i>Independent</span><span><i class="lg-crs"></i>Coursework</span><span><i class="lg-per"></i>Personal</span></p>
    <noscript><p class="note">The map needs a browser that runs scripts. The reading room list does not.</p></noscript>
  </div>
  <aside class="map-card" id="wf-map-card" aria-live="polite">
    <h3>The stacks</h3>
    <p>Each mark is one piece. A line is a link one document's prose makes to another.</p>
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


def page_library(data):
    cards = "".join(card_html(p) for p in data["pieces"])
    body = f"""<main id="main">
<section class="threshold shell">
  <p class="kicker">Reading room</p>
  <h1 class="display">The stacks</h1>
  <p class="lede">All {data['totals']['pieces']} pieces, searchable by title, standfirst, tag, origin and hiring desk. The map is the same corpus drawn as documents and the links their prose actually makes.</p>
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
