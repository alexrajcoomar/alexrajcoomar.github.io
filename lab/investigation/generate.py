#!/usr/bin/env python3
"""Seeded figures for The file, a fictional slip desk plus a reading of the
working paper already on this site.

Seed 20261215 is constructed and then checked unused. The slips and the
journal are closed forms. File 03 compares scores quoted from
flagged-in-hindsight.html with the two cut-offs that paper names. This
script does not recompute an M-score.

Run from anywhere:
    python3 lab/investigation/generate.py
A second run writes the same bytes.
"""

from __future__ import annotations

import csv
import json
import random
import re
from collections import Counter
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SEED = 20261215
DESK = "Vireo Slips"
FILE_NO = "VS-17"
SITE = "https://alexrajcoomar.net"

SLIPS = (
    ("X01", 45000),
    ("X02", 120000),
    ("X03", 45000),
    ("X04", 35000),
)
IMPORTS = (
    ("X01", 45000),
    ("X02", 120000),
    ("X01", 45000),
    ("X04", 35000),
)
JOURNAL_N = 600
BREAK_AT = 418
WAIVER_CENTS = 20000

# Printed scores. The glyphs are taken from the essay, so a changed
# character fails the assert below.
SCORE_DIGITS = (
    ("Sino-Forest FY2010", "1.93", "Threshold, plus mechanism", "misses"),
    ("Sino-Forest FY2009", "2.74", "Mechanism", "misses"),
    ("Nortel FY2002", "3.81", "Mechanism", "misses"),
)
UNSCORED = (
    ("Poseidon 2012", "No score", "Model inapplicable", "poseidon"),
    ("Livent FY1997", "No score", "Inputs not retrievable", "misses"),
    ("Philip Services FY1996", "No score", "Inputs not retrievable", "misses"),
)
CUT_DIGITS = ("1.78", "2.22")


def money(cents: int) -> str:
    sign = "−" if cents < 0 else ""
    cents = abs(int(cents))
    whole, part = divmod(cents, 100)
    return f"{sign}${whole:,}.{part:02d}"


def esc(text) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def essay_text() -> str:
    return (REPO / "flagged-in-hindsight.html").read_text(encoding="utf-8")


def essay_minus(essay: str) -> str:
    anchor = "1.78"
    at = essay.find(anchor)
    if at < 1:
        raise SystemExit("the essay no longer prints the standard cut-off")
    glyph = essay[at - 1]
    if glyph not in "-−":
        raise SystemExit(f"unexpected sign before 1.78: {glyph!r}")
    return glyph


def dec_of(printed: str, minus: str) -> Decimal:
    return Decimal(printed.replace(minus, "-"))


def analyse(payment: bool, void: bool) -> dict:
    slips = list(SLIPS)
    imps = list(IMPORTS)
    if void:
        slips = [row for row in slips if row[0] != "X03"]
    if payment:
        slips = slips + [("X01", 45000)]
    else:
        seen = False
        kept = []
        for row in imps:
            if row[0] == "X01":
                if seen:
                    continue
                seen = True
            kept.append(row)
        imps = kept
    slip_counts = Counter(sid for sid, _ in slips)
    import_counts = Counter(sid for sid, _ in imps)
    names_agree = Counter(slips) == Counter(imps)
    ids = sorted(set(slip_counts) | set(import_counts))
    open_ids = [sid for sid in ids if slip_counts[sid] != import_counts[sid]]
    return {
        "slip_cents": sum(amt for _, amt in slips),
        "import_cents": sum(amt for _, amt in imps),
        "names_agree": names_agree,
        "open_ids": open_ids,
        "slip_counts": dict(slip_counts),
        "import_counts": dict(import_counts),
    }


def journal_rows():
    ledger = []
    receipts = []
    for i in range(1, JOURNAL_N + 1):
        ref = f"J{i:04d}"
        amount = 10000 + i * 10
        booked = "supplies" if i == BREAK_AT else "equipment"
        ledger.append((ref, booked, amount, 0))
        ledger.append((ref, "bank", 0, amount))
        receipts.append((ref, "equipment", amount))
    return ledger, receipts


def account_totals(ledger):
    totals = {"equipment": 0, "supplies": 0, "bank": 0}
    for _ref, account, debit, credit in ledger:
        totals[account] += debit - credit
    return totals


def raw_alignment():
    slip_amt = {sid: amt for sid, amt in SLIPS}
    imported = Counter()
    imported_amt = Counter()
    for sid, amt in IMPORTS:
        imported[sid] += 1
        imported_amt[sid] += amt
    rows = []
    for sid, amt in SLIPS:
        diff = imported_amt[sid] - amt
        rows.append({
            "source": sid,
            "slip": amt,
            "times": imported[sid],
            "imported": imported_amt[sid],
            "diff": diff,
            "open": diff != 0,
        })
    return rows


def checks(essay: str, minus: str, ledger, totals) -> dict:
    rng = random.Random(SEED)
    state = rng.getstate()

    slip_sum = sum(amt for _, amt in SLIPS)
    import_sum = sum(amt for _, amt in IMPORTS)
    if slip_sum != import_sum:
        raise SystemExit("raw sums diverged")
    if sorted(amt for _, amt in SLIPS) != sorted(amt for _, amt in IMPORTS):
        raise SystemExit("amount multisets diverged")
    align = raw_alignment()
    if sum(row["diff"] for row in align) != 0:
        raise SystemExit("name differences do not cancel")
    open_sources = [row["source"] for row in align if row["open"]]
    if open_sources != ["X01", "X03"]:
        raise SystemExit(f"unexpected open sources: {open_sources}")
    if align[0]["diff"] != 45000 or align[2]["diff"] != -45000:
        raise SystemExit("the cancelling differences are no longer $450")

    documents = analyse(False, False)
    voided = analyse(False, True)
    payment = analyse(True, False)
    both = analyse(True, True)
    expect = {
        "documents": (245000, 200000, False, ["X03"]),
        "void": (200000, 200000, True, []),
        "payment": (290000, 245000, False, ["X03"]),
        "both": (245000, 245000, True, []),
    }
    got = {
        "documents": documents,
        "void": voided,
        "payment": payment,
        "both": both,
    }
    for name, (sc, ic, agree, open_ids) in expect.items():
        row = got[name]
        if (row["slip_cents"], row["import_cents"], row["names_agree"], row["open_ids"]) != (
            sc, ic, agree, open_ids
        ):
            raise SystemExit(f"{name} world drifted: {row}")

    balance = Counter()
    for ref, _account, debit, credit in ledger:
        balance[ref] += debit - credit
    if len(balance) != JOURNAL_N or any(value != 0 for value in balance.values()):
        raise SystemExit("a journal entry does not balance")
    booked = {ref: account for ref, account, debit, _credit in ledger if debit}
    breaks = [ref for ref, account in booked.items() if account != "equipment"]
    if breaks != ["J0418"]:
        raise SystemExit(f"classification breaks drifted: {breaks}")
    break_cents = 10000 + BREAK_AT * 10
    if break_cents != 14180:
        raise SystemExit("J0418 amount drifted")
    bank_credit = -totals["bank"]
    if bank_credit != 7803000:
        raise SystemExit(f"bank total drifted: {bank_credit}")
    if totals["supplies"] != break_cents:
        raise SystemExit("supplies is not the single break")
    if totals["equipment"] + totals["supplies"] + totals["bank"] != 0:
        raise SystemExit("trial balance is not zero")
    if not (break_cents < WAIVER_CENTS):
        raise SystemExit("the waiver no longer contains the break")

    scores = []
    for label, digits, kind, anchor in SCORE_DIGITS:
        printed = f"{minus}{digits}"
        needle = f"M = {printed}"
        if needle not in essay:
            raise SystemExit(f"essay is missing {needle}")
        scores.append((label, dec_of(printed, minus), printed, kind, anchor))
    cuts = []
    for digits in CUT_DIGITS:
        printed = f"{minus}{digits}"
        if printed not in essay:
            raise SystemExit(f"essay is missing cut-off {printed}")
        cuts.append((dec_of(printed, minus), printed))
    flagged = {}
    for cut, printed in cuts:
        flagged[printed] = [label for label, score, _p, _k, _a in scores if score > cut]
    if flagged[f"{minus}1.78"] != []:
        raise SystemExit("a printed score flags at the standard cut-off")
    if flagged[f"{minus}2.22"] != ["Sino-Forest FY2010"]:
        raise SystemExit(f"older cut-off flagged {flagged}")
    for anchor in (
        "misses",
        "poseidon",
        "checklist",
        "what-the-accrual-variable-did-and-why-it-matters",
        "a-checklist-built-only-from-patterns-that-repeat",
    ):
        if f'id="{anchor}"' not in essay:
            raise SystemExit(f"essay is missing #{anchor}")
    for rel in ("mscore.py", "inputs-as-filed.csv", "mscore-results.csv", "index.html", "atlas.html"):
        if not (REPO / rel).is_file():
            raise SystemExit(f"missing {rel}")

    if rng.getstate() != state:
        raise SystemExit("the seed was drawn from; figures would not be a closed form")

    return {
        "minus": minus,
        "slip_sum": slip_sum,
        "import_sum": import_sum,
        "align": align,
        "worlds": got,
        "scores": scores,
        "cuts": cuts,
        "flagged": flagged,
        "bank_credit": bank_credit,
        "break_cents": break_cents,
        "break_ref": "J0418",
    }


def td(text, header, num=False, html=False) -> str:
    body = text if html else esc(text)
    cls = ' class="num"' if num else ""
    return f'<td{cls} data-h="{esc(header)}">{body}</td>'


def table(caption, headers, body_rows, stack=True, extra="") -> str:
    klass = " ".join(part for part in ("stack" if stack else "", extra) if part)
    head = "".join(f'<th scope="col"{ " class=\"num\"" if num else ""}>{esc(label)}</th>' for label, num in headers)
    return (
        f'<div class="tbl"><table class="{klass}">'
        f"<caption>{esc(caption)}</caption>"
        f"<thead><tr>{head}</tr></thead><tbody>{body_rows}</tbody></table></div>"
    )


def strip_svg() -> str:
    rects = []
    for i in range(1, JOURNAL_N + 1):
        x = i - 1
        if i == BREAK_AT:
            rects.append(f'<rect x="{x}" y="4" width="1.2" height="40" fill="currentColor"/>')
        else:
            rects.append(
                f'<rect x="{x}" y="18" width="0.7" height="14" fill="currentColor" opacity="0.38"/>'
            )
    label = (
        "600 journal entries in order. The taller tick is J0418, "
        "booked to supplies while its receipt names equipment. Every entry balances."
    )
    return (
        f'<svg class="strip" viewBox="0 0 600 48" role="img" aria-label="{esc(label)}">'
        + "".join(rects)
        + "</svg>"
    )


def keys_block(items) -> str:
    lis = "".join(f"<li>{item}</li>" for item in items)
    return f'<details id="keys"><summary>Keys</summary><ul>{lis}</ul></details>'


def chrome(slug, title, description, body, worlds, marks, key_html, foot, state_href="state.css") -> str:
    canonical = f"{SITE}/lab/investigation/{slug}"
    world_attr = " ".join(worlds)
    mark_attr = " ".join(marks)
    escape = "" if slug == "index.html" else ' data-escape href="index.html"'
    brand_href = 'href="index.html"' if slug != "index.html" else 'href="index.html" aria-current="page"'
    if slug != "index.html":
        brand = f'<a class="word" {brand_href.strip()} data-escape>The file</a>'
    else:
        brand = '<a class="word" href="index.html" aria-current="page">The file</a>'
    # data-escape lives on the brand for inner pages; the line above sets it.
    # Keep the unused name from confusing a later edit.
    del escape
    return f"""<!DOCTYPE html>
<html lang="en-CA">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<meta name="color-scheme" content="light dark">
<link rel="canonical" href="{canonical}">
<link rel="icon" href="../../apple-touch-icon.png">
<link rel="stylesheet" href="../../site.css">
<link rel="stylesheet" href="file.css">
<link rel="stylesheet" href="{state_href}">
<script>
/* Theme before first paint. Same rule as the rest of the site: no stored
   choice lands dark, and only the stored word light lands light. */
(function(){{var t=null;try{{t=localStorage.getItem("theme");}}catch(e){{}}
document.documentElement.setAttribute("data-theme",t==="light"?"light":"dark");}})();
</script>
<noscript><style>.themesel{{display:none !important}}</style></noscript>
</head>
<body class="lab" data-worlds="{esc(world_attr)}" data-marks="{esc(mark_attr)}">
<a class="skip" href="#main">Skip to content</a>
<div class="wrap">
<header class="filebar">
  {brand}
  <div class="barlinks">
    <a href="../../index.html">The archive</a>
    <div class="themesel" id="themesel" role="group" aria-label="Theme">
      <button type="button" class="tsel" data-pick="dark" aria-pressed="false"><i aria-hidden="true"></i>Obsidian</button>
      <button type="button" class="tsel" data-pick="light" aria-pressed="false"><i aria-hidden="true"></i>Archival light</button>
    </div>
  </div>
</header>
<main id="main">
{body}
</main>
{key_html}
<footer class="colophon">{foot}</footer>
</div>
<div id="live" class="live" aria-live="polite"></div>
<script src="file.js"></script>
</body>
</html>
"""


def mark_buttons(pairs) -> str:
    links = []
    for href, label, key in pairs:
        links.append(f'<a href="#{href}" data-mark-for="{key}">{esc(label)}</a>')
    return '<div class="marks">' + "".join(links) + "</div>"


def lever_links(items) -> str:
    links = []
    for i, (wid, label) in enumerate(items):
        default = ' class="is-default"' if i == 0 else ""
        links.append(
            f'<a{default} href="#world-{wid}" data-world="{wid}" data-label="{esc(label)}">{esc(label)}</a>'
        )
    return "<ol>" + "".join(f"<li>{link}</li>" for link in links) + "</ol>"


def exhibit_links(items) -> str:
    links = [f'<a href="#exhibit-{n}">{esc(label)}</a>' for n, label in items]
    return "<ol>" + "".join(f"<li>{link}</li>" for link in links) + "</ol>"


def world_open(wid, title, live) -> str:
    return (
        f'<article class="world" id="world-{wid}" tabindex="-1" data-live="{esc(live)}">'
        f"<h2>{esc(title)}</h2>"
    )


def mark_head(wid, key, title, live) -> str:
    return (
        f'<h3 class="mark" id="{wid}-{key}" tabindex="-1" data-live="{esc(live)}">{esc(title)}</h3>'
    )


def sign_page(ctx) -> str:
    minus = ctx["minus"]
    del minus
    slip_m = money(ctx["slip_sum"])
    imp_m = money(ctx["import_sum"])
    gap = money(45000)
    align = ctx["align"]

    slip_rows = []
    for sid, amt in SLIPS:
        slip_rows.append(
            "<tr>"
            + td(sid, "Source")
            + td(money(amt), "Amount", num=True)
            + "</tr>"
        )
    slip_rows.append(
        '<tr class="total"><th scope="row" data-h="Source">Total</th>'
        + td(slip_m, "Amount", num=True)
        + "</tr>"
    )
    slip_table = table(
        "Source slips, one row per source",
        [("Source", False), ("Amount", True)],
        "".join(slip_rows),
    )

    imp_rows = []
    running = 0
    for n, (sid, amt) in enumerate(IMPORTS, start=1):
        running += amt
        imp_rows.append(
            "<tr>"
            + td(str(n), "Row", num=True)
            + td(sid, "Source")
            + td(money(amt), "Amount", num=True)
            + "</tr>"
        )
    imp_rows.append(
        '<tr class="total"><th scope="row" colspan="2" data-h="Row">Total</th>'
        + td(money(running), "Amount", num=True)
        + "</tr>"
    )
    imp_table = table(
        "Import register, in keying order",
        [("Row", True), ("Source", False), ("Amount", True)],
        "".join(imp_rows),
    )

    sum_body = (
        "<tr>" + td("Source slips", "Book") + td(slip_m, "Total", num=True) + "</tr>"
        "<tr>" + td("Import", "Book") + td(imp_m, "Total", num=True) + "</tr>"
        '<tr class="total">' + td("Difference", "Book") + td(money(0), "Total", num=True) + "</tr>"
    )
    sum_table = table("Sum test", [("Book", False), ("Total", True)], sum_body)

    amounts = sorted(amt for _, amt in SLIPS)
    amt_rows = []
    for amt in amounts:
        amt_rows.append(
            "<tr>"
            + td(money(amt), "Slip amount", num=True)
            + td("=", "Pair")
            + td(money(amt), "Import amount", num=True)
            + "</tr>"
        )
    amt_table = table(
        "Amount test, both books sorted",
        [("Slip amount", True), ("Pair", False), ("Import amount", True)],
        "".join(amt_rows),
        extra="tight",
    )

    name_rows = []
    for row in align:
        status = "Open" if row["open"] else "Matched"
        if row["diff"] > 0:
            diff = f"{money(row['diff'])} over"
        elif row["diff"] < 0:
            diff = f"{money(abs(row['diff']))} short"
        else:
            diff = money(0)
        klass = ' class="open"' if row["open"] else ""
        name_rows.append(
            f"<tr{klass}>"
            + td(row["source"], "Source")
            + td(money(row["slip"]), "Slip", num=True)
            + td(str(row["times"]), "Imported rows", num=True)
            + td(money(row["imported"]), "Imported amount", num=True)
            + td(diff, "Difference", num=True)
            + td(status, "Status")
            + "</tr>"
        )
    name_table = table(
        "Name test, aligned on source",
        [
            ("Source", False),
            ("Slip", True),
            ("Imported rows", True),
            ("Imported amount", True),
            ("Difference", True),
            ("Status", False),
        ],
        "".join(name_rows),
        extra="tight",
    )

    d = ctx["worlds"]["documents"]
    v = ctx["worlds"]["void"]
    p = ctx["worlds"]["payment"]
    b = ctx["worlds"]["both"]

    worlds_html = []

    def add_world(wid, title, live, paras, marks):
        parts = [world_open(wid, title, live)]
        for para in paras:
            parts.append(f"<p>{para}</p>")
        parts.append('<p class="acts">')
        for key, label in (("sign", "Sign"), ("withhold", "Withhold"), ("request", "Request the slip")):
            parts.append(f'<a href="#{wid}-{key}">{label}</a>')
        parts.append("</p>")
        for key, heading, sentence, detail in marks:
            parts.append(mark_head(wid, key, heading, sentence))
            parts.append(f"<p>{detail}</p>")
        parts.append("</article>")
        worlds_html.append("".join(parts))

    add_world(
        "documents",
        "Papers as filed",
        f"Papers as filed. Withhold the signature and request {align[2]['source']}.",
        [
            f"As filed, both books total {slip_m}.",
            f"Read the second {align[0]['source']} as a keying error and the believed import falls to {money(d['import_cents'])}. The slips stay at {money(d['slip_cents'])}. {align[2]['source']} is in the slips and absent from the import.",
            f"The raw totals agree because the extra {align[0]['source']} and the missing {align[2]['source']} are each {gap}.",
        ],
        [
            (
                "sign",
                "If you sign",
                f"Signing on the papers as filed pairs the extra {align[0]['source']} with the missing {align[2]['source']}.",
                f"A signature treats the extra {gap} of {align[0]['source']} as a stand-in for {align[2]['source']}. The source names are different.",
            ),
            (
                "withhold",
                "If you withhold",
                "Withholding leaves the two open names on the file.",
                f"The name test stays open on {align[0]['source']} and {align[2]['source']}. The sums stay at {slip_m}.",
            ),
            (
                "request",
                "If you request the slip",
                f"Request {align[2]['source']}, and a reason for the second keying of {align[0]['source']}.",
                f"The papers support this request. {align[2]['source']} is a slip with no import row.",
            ),
        ],
    )
    add_world(
        "void",
        f"{align[2]['source']} treated as void",
        f"Treating {align[2]['source']} as void clears the names only if a void notice is in the file. It is not.",
        [
            f"Drop {align[2]['source']} from the slips and drop the second {align[0]['source']} from the import. Believed slips {money(v['slip_cents'])}. Believed import {money(v['import_cents'])}. The names then agree.",
            f"The void notice for {align[2]['source']} is not in this file. The second {align[0]['source']} row is still in the import.",
        ],
        [
            (
                "sign",
                "If you sign",
                f"Signing here accepts a void of {align[2]['source']} that is not in the file.",
                f"The clean match appears after two edits: void {align[2]['source']}, and delete a keyed {align[0]['source']}. Neither edit is a paper in the file.",
            ),
            (
                "withhold",
                "If you withhold",
                "Withholding waits for the void notice.",
                "Until that notice is in the file, the slip is still a slip.",
            ),
            (
                "request",
                "If you request the slip",
                f"Request the void notice for {align[2]['source']}.",
                "The arithmetic clears only after that notice arrives.",
            ),
        ],
    )
    add_world(
        "payment",
        f"Second {align[0]['source']} treated as real",
        f"Calling the second {align[0]['source']} real moves the hole. The raw totals still match.",
        [
            f"Both {align[0]['source']} rows are read as real payments, so the slip book owes a second {align[0]['source']} slip. Believed slips {money(p['slip_cents'])}. The import stays at {money(p['import_cents'])}.",
            f"The gap is {money(p['slip_cents'] - p['import_cents'])}, the size of {align[2]['source']}. The raw books still total {slip_m} each, because the slip book is short one {align[0]['source']} and the import is short {align[2]['source']}.",
        ],
        [
            (
                "sign",
                "If you sign",
                "Signing the raw match pairs two different missing documents of the same amount.",
                f"One hole is a second {align[0]['source']} slip the book does not contain. The other is {align[2]['source']}, unimported.",
            ),
            (
                "withhold",
                "If you withhold",
                "Withholding keeps both holes open.",
                f"Changing the assumption did not make the {slip_m} match into evidence. It moved the missing {gap}.",
            ),
            (
                "request",
                "If you request the slip",
                f"Request the second {align[0]['source']} slip and {align[2]['source']}.",
                "Each of those papers would close one side of the match.",
            ),
        ],
    )
    add_world(
        "both",
        f"Void {align[2]['source']}, and a real second {align[0]['source']}",
        "Both levers together make the names agree. Both levers depend on papers this file does not contain.",
        [
            f"Void {align[2]['source']} and add a second {align[0]['source']} slip. Believed slips {money(b['slip_cents'])}. Import {money(b['import_cents'])}. The names agree: {align[0]['source']} twice, then {align[1]['source']} and {align[3]['source']}.",
            "The void notice is not in the file. The second slip is not in the file.",
        ],
        [
            (
                "sign",
                "If you sign",
                "Signing closes the file on two papers you do not have.",
                f"The totals are {money(b['slip_cents'])} on each believed book. The agreement is the product of the two assumptions.",
            ),
            (
                "withhold",
                "If you withhold",
                "Withholding declines to treat either assumption as a document.",
                "The raw books are unchanged by the levers.",
            ),
            (
                "request",
                "If you request the slip",
                f"Request the void notice for {align[2]['source']} and the second {align[0]['source']} slip.",
                "Those are the two papers this reading adds.",
            ),
        ],
    )

    exhibits = [
        (1, "Slips"),
        (2, "Import"),
        (3, "Three tests"),
        (4, "Readings"),
    ]
    rail = (
        '<nav class="rail" aria-label="Exhibits and readings">'
        '<p class="kicker">Exhibits</p>'
        + exhibit_links(exhibits)
        + '<p class="kicker levername">Readings</p>'
        + lever_links([
            ("documents", "Papers as filed"),
            ("void", f"{align[2]['source']} void"),
            ("payment", f"Second {align[0]['source']} real"),
            ("both", "Both"),
        ])
        + '<p class="kicker levername">Thread</p>'
        + '<a class="thread" href="entry.html">The journal that balances</a>'
        + "</nav>"
    )
    body = f"""
<p class="kicker">File 01 · Fictional · {esc(DESK)} · {esc(FILE_NO)}</p>
<h1>Would you sign?</h1>
<p class="fiction">{esc(DESK)} is fictional. The figures on this page are written by <a href="generate.py">generate.py</a>.</p>
<div class="pair" role="group" aria-label="The two totals">
  <p><span>Source slips</span><strong>{slip_m}</strong></p>
  <p><span>Import</span><strong>{imp_m}</strong></p>
</div>
<p class="preparer">The preparer compared the sums and recommends a signature.</p>
{mark_buttons([
    ("documents-sign", "Sign", "sign"),
    ("documents-withhold", "Withhold", "withhold"),
    ("documents-request", "Request the slip", "request"),
])}
<p id="markscope" class="markscope" data-base="These marks use the papers as filed.">These marks use the papers as filed.</p>
<div class="spread">
{rail}
<div class="document">
<section class="exhibit" id="exhibit-1" tabindex="-1">
  <p class="exnum">Exhibit 01</p>
  <h2>The slips</h2>
  <p>Four source slips. This is the book the import claims to have keyed.</p>
  {slip_table}
</section>
<section class="exhibit" id="exhibit-2" tabindex="-1">
  <p class="exnum">Exhibit 02</p>
  <h2>The import, in keying order</h2>
  <p>Four rows were keyed. Read them in the order they arrived, before any alignment.</p>
  {imp_table}
</section>
<section class="exhibit" id="exhibit-3" tabindex="-1">
  <p class="exnum">Exhibit 03</p>
  <h2>Three tests</h2>
  <p class="stamp">Sum test · passes</p>
  {sum_table}
  <p>Both books total {slip_m}. The difference is {money(0)}.</p>
  <p class="stamp">Amount test · passes</p>
  {amt_table}
  <p>Sort both books by amount and the pairs agree. The same four figures are on each side.</p>
  <p class="stamp">Name test · open</p>
  {name_table}
  <p>{esc(align[0]['source'])} is imported twice and {esc(align[2]['source'])} is imported not at all. Each difference is {gap}. The name test is open. A sum can pass, and a match on amount can pass, while the names stay open, because the two differences are the same size.</p>
</section>
<section class="exhibit" id="exhibit-4" tabindex="-1">
  <p class="exnum">Exhibit 04</p>
  <h2>Change one assumption</h2>
  <p>The name test calls the extra {esc(align[0]['source'])} an error, and it keeps {esc(align[2]['source'])} as a real slip. Either call can be changed. The raw books do not change with them.</p>
  {''.join(worlds_html)}
  <p class="threadline"><a class="thread" href="entry.html">Thread. The same fictional desk, the next morning: a journal in which every entry balances. The trial balance is a sum test for a daybook.</a></p>
</section>
</div>
</div>
"""
    foot = (
        "<p>Figures from <a href=\"generate.py\">generate.py</a>, seed 20261215, recorded and not drawn. "
        "Slips: <a href=\"data/slips.csv\">data/slips.csv</a>. "
        "Import: <a href=\"data/imports.csv\">data/imports.csv</a>. "
        "Answer key: <a href=\"data/expected.json\">data/expected.json</a>.</p>"
    )
    keys = keys_block([
        "<kbd>1</kbd> to <kbd>4</kbd> move through the exhibits",
        "<kbd>[</kbd> and <kbd>]</kbd> move the reading",
        "<kbd>S</kbd> sign, <kbd>W</kbd> withhold, <kbd>R</kbd> request, in the reading that is open",
        "<kbd>Esc</kbd> returns to the docket",
        "<kbd>?</kbd> opens this list",
    ])
    return chrome(
        "sign.html",
        "Would you sign? · The file",
        f"Two books total {slip_m}. The preparer recommends a signature. Vireo Slips is fictional.",
        body,
        ["documents", "void", "payment", "both"],
        ["sign", "withhold", "request"],
        keys,
        foot,
    )


def entry_page(ctx) -> str:
    ref = ctx["break_ref"]
    br = money(ctx["break_cents"])
    bank = money(ctx["bank_credit"])
    supplies = money(ctx["break_cents"])
    equipment = money(ctx["bank_credit"] - ctx["break_cents"])
    waiver = money(WAIVER_CENTS)
    zero = money(0)
    step = money(10)
    base = money(10000)

    samples = (1, 417, 418, 419, 600)
    sample_rows = []
    for i in samples:
        amount = 10000 + i * 10
        booked = "supplies" if i == BREAK_AT else "equipment"
        agree = "Break" if i == BREAK_AT else "Agrees"
        klass = ' class="open"' if i == BREAK_AT else ""
        sample_rows.append(
            f"<tr{klass}>"
            + td(f"J{i:04d}", "Entry")
            + td(booked, "Journal account")
            + td(money(amount), "Amount", num=True)
            + td("equipment", "Receipt")
            + td(agree, "Against the receipt")
            + "</tr>"
        )
    sample_table = table(
        "Five entries, including the break and its neighbours",
        [
            ("Entry", False),
            ("Journal account", False),
            ("Amount", True),
            ("Receipt", False),
            ("Against the receipt", False),
        ],
        "".join(sample_rows),
    )

    move_rows = []
    moves = [
        ("Supplies", ctx["break_cents"], 0, f"Down {br}"),
        ("Equipment", ctx["bank_credit"] - ctx["break_cents"], ctx["bank_credit"], f"Up {br}"),
        ("Bank", ctx["bank_credit"], ctx["bank_credit"], zero),
        ("Trial balance", 0, 0, zero),
    ]
    for name, before, after, change in moves:
        tag = "th" if False else "td"
        del tag
        klass = ' class="total"' if name == "Trial balance" else ""
        move_rows.append(
            f"<tr{klass}>"
            + td(name, "Account")
            + td(money(before), "As booked", num=True)
            + td(money(after), "Reclassified", num=True)
            + td(change, "Change")
            + "</tr>"
        )
    move_table = table(
        "Reclassifying J0418 from supplies to equipment",
        [("Account", False), ("As booked", True), ("Reclassified", True), ("Change", False)],
        "".join(move_rows),
    )

    strict = f"""
{world_open("strict", "No waiver", f"No waiver. {ref} at {br} is open. The receipt names equipment.")}
<p>Every entry balances. One entry, {esc(ref)}, debits supplies {br}. The receipt names equipment. The trial balance is {zero}.</p>
<p class="acts"><a href="#strict-pass">Pass</a><a href="#strict-hold">Hold</a><a href="#strict-reclass">Reclassify</a></p>
{mark_head("strict", "pass", "If you pass", f"Passing leaves {ref} in supplies against a receipt that names equipment.")}
<p>The trial balance is {zero} either way. A pass uses that zero as the whole test.</p>
{mark_head("strict", "hold", "If you hold", f"Holding keeps {ref} open. The daybook stays in balance while it is open.")}
<p>The supported reading, with no waiver, is to hold the file or to reclassify the entry. The bank total stays {bank}.</p>
{mark_head("strict", "reclass", "If you reclassify", f"Reclassifying {ref} moves {br} from supplies to equipment. Bank stays {bank}.")}
<p>Supplies becomes {zero}. Equipment becomes {bank}. The trial balance stays {zero}.</p>
</article>
"""
    waiver_html = f"""
{world_open("waiver", f"Waiver under {waiver}", f"Under a {waiver} waiver, {ref} at {br} falls inside the line. The receipt is unchanged.")}
<p>{esc(ref)} is {br}. The waiver line is {waiver}. The amount falls inside the line. The receipt still names equipment, and the bank total is still {bank}.</p>
<p class="acts"><a href="#waiver-pass">Pass</a><a href="#waiver-hold">Hold</a><a href="#waiver-reclass">Reclassify</a></p>
{mark_head("waiver", "pass", "If you pass", f"Passing under the waiver lets {br} through. The receipt still names equipment.")}
<p>The pass depends on the line you set, {waiver}, not on a change in the books.</p>
{mark_head("waiver", "hold", "If you hold", "Holding keeps a classification break your own waiver would let through.")}
<p>Say which rule you are applying: the waiver, or the receipt.</p>
{mark_head("waiver", "reclass", "If you reclassify", f"The waiver does not require the reclass. Bank stays {bank} either way.")}
<p>Supplies still falls by {br} and equipment still rises by {br}. The trial balance stays {zero}.</p>
</article>
"""
    rail = (
        '<nav class="rail" aria-label="Exhibits and readings">'
        '<p class="kicker">Exhibits</p>'
        + exhibit_links([(1, "The strip"), (2, "The break"), (3, "Reclassification"), (4, "Waiver")])
        + '<p class="kicker levername">Readings</p>'
        + lever_links([("strict", "No waiver"), ("waiver", f"Waiver under {waiver}")])
        + '<p class="kicker levername">Thread</p>'
        + '<a class="thread" href="screen.html">The screen on the real filings</a>'
        + "</nav>"
    )
    body = f"""
<p class="kicker">File 02 · Fictional · {esc(DESK)} · the next morning</p>
<h1>Would you pass the journal?</h1>
<p class="fiction">{esc(DESK)} is fictional. This daybook is the same generated desk as <a href="sign.html">the slip file</a>.</p>
<div class="pair" role="group" aria-label="The preparer's two figures">
  <p><span>Entries</span><strong>{JOURNAL_N}</strong></p>
  <p><span>Trial balance</span><strong>{zero}</strong></p>
</div>
<p class="preparer">Every debit equals its credit. The preparer recommends a pass.</p>
{mark_buttons([
    ("strict-pass", "Pass", "pass"),
    ("strict-hold", "Hold", "hold"),
    ("strict-reclass", "Reclassify", "reclass"),
])}
<p id="markscope" class="markscope" data-base="These marks use no waiver.">These marks use no waiver.</p>
<div class="spread">
{rail}
<div class="document">
<section class="exhibit" id="exhibit-1" tabindex="-1">
  <p class="exnum">Exhibit 01</p>
  <h2>Six hundred balanced entries</h2>
  <p>Entry i is booked at {base} plus {step} times i. The taller tick is still in balance. It is the one entry whose account disagrees with its receipt.</p>
  {strip_svg()}
  <p><a href="#exhibit-2">Go to the taller tick, {esc(ref)}.</a></p>
</section>
<section class="exhibit" id="exhibit-2" tabindex="-1">
  <p class="exnum">Exhibit 02</p>
  <h2>The entry that balances</h2>
  <p>{esc(ref)} debits supplies {br} and credits bank {br}. The receipt names equipment, for the same {br}. The other {JOURNAL_N - 1} receipts agree with the account that was booked.</p>
  {sample_table}
</section>
<section class="exhibit" id="exhibit-3" tabindex="-1">
  <p class="exnum">Exhibit 03</p>
  <h2>Reclassify it</h2>
  <p>Moving {esc(ref)} from supplies to equipment changes which account holds {br}. Bank stays {bank}. The trial balance stays {zero}.</p>
  {move_table}
</section>
<section class="exhibit" id="exhibit-4" tabindex="-1">
  <p class="exnum">Exhibit 04</p>
  <h2>A waiver you can set</h2>
  <p>The line below is yours. {esc(ref)} at {br} falls inside a waiver of {waiver}, and outside a rule that any broken account stays open.</p>
  {strict}
  {waiver_html}
  <p class="threadline"><a class="thread" href="screen.html">Thread. The working paper tests a quiet total on real filings. A score can sit under a line while the composition is the thing that matters. The scores there are the paper's. This analogy is the file's.</a></p>
</section>
</div>
</div>
"""
    foot = (
        "<p>Figures from <a href=\"generate.py\">generate.py</a>, seed 20261215, recorded and not drawn. "
        "Journal: <a href=\"data/journal.csv\">data/journal.csv</a>. "
        "Receipts: <a href=\"data/receipts.csv\">data/receipts.csv</a>. "
        "Answer key: <a href=\"data/expected.json\">data/expected.json</a>.</p>"
    )
    keys = keys_block([
        "<kbd>1</kbd> to <kbd>4</kbd> move through the exhibits",
        "<kbd>[</kbd> and <kbd>]</kbd> move the reading",
        "<kbd>P</kbd> pass, <kbd>H</kbd> hold, <kbd>C</kbd> reclassify, in the reading that is open",
        "<kbd>Esc</kbd> returns to the docket",
        "<kbd>?</kbd> opens this list",
    ])
    return chrome(
        "entry.html",
        "Would you pass the journal? · The file",
        f"{JOURNAL_N} entries, trial balance {zero}. One classification break. Vireo Slips is fictional.",
        body,
        ["strict", "waiver"],
        ["pass", "hold", "reclass"],
        keys,
        foot,
    )


def screen_page(ctx) -> str:
    minus = ctx["minus"]
    score_by = {label: printed for label, _score, printed, _kind, _anchor in ctx["scores"]}
    sino = score_by["Sino-Forest FY2010"]
    sino09 = score_by["Sino-Forest FY2009"]
    nortel = score_by["Nortel FY2002"]
    cut_a = ctx["cuts"][0][1]
    cut_b = ctx["cuts"][1][1]

    def flag_cell(label, cut_printed):
        if label not in {row[0] for row in ctx["scores"]}:
            return "No score"
        return "Flagged" if label in ctx["flagged"][cut_printed] else "Not flagged"

    rows = []
    for label, _score, printed, kind, anchor in ctx["scores"]:
        link = f'<a href="../../flagged-in-hindsight.html#{anchor}">{esc(label)}</a>'
        rows.append(
            "<tr>"
            + td(link, "Case", html=True)
            + td(f"M = {printed}", "Printed result")
            + td(flag_cell(label, cut_a), f"At {cut_a}")
            + td(flag_cell(label, cut_b), f"At {cut_b}")
            + td(kind, "As the paper types it")
            + "</tr>"
        )
    for label, printed, kind, anchor in UNSCORED:
        link = f'<a href="../../flagged-in-hindsight.html#{anchor}">{esc(label)}</a>'
        rows.append(
            "<tr>"
            + td(link, "Case", html=True)
            + td(printed, "Printed result")
            + td("No score", f"At {cut_a}")
            + td("No score", f"At {cut_b}")
            + td(kind, "As the paper types it")
            + "</tr>"
        )
    score_table = table(
        "Scores as printed in Flagged in Hindsight. A flag means the printed score sits above the cut-off.",
        [
            ("Case", False),
            ("Printed result", False),
            (f"At {cut_a}", False),
            (f"At {cut_b}", False),
            ("As the paper types it", False),
        ],
        "".join(rows),
    )

    low = f"""
{world_open("cut178", f"Cut-off {cut_a}", f"At {cut_a}, Sino-Forest FY2010 is not flagged. The paper's count at this line is 0 of 3.")}
<p>Sino-Forest FY2010 is printed as M = {esc(sino)}. That score sits below {esc(cut_a)}, so the screen does not flag the year. {esc(sino09)} and {esc(nortel)} sit below the line as well. The paper's opening count is 0 of 3 test years at this cut-off.</p>
<p>The paper's account of the FY2010 miss: capitalising purchases into timber holdings put the cash outflow in investing, so accruals read conservative. <a href="../../flagged-in-hindsight.html#what-the-accrual-variable-did-and-why-it-matters">That clause is the paper's</a>.</p>
<p class="acts"><a href="#cut178-rely">Rely on the screen</a><a href="#cut178-doubt">Do not rely on it</a><a href="#cut178-ask">Ask for the counterparty</a></p>
{mark_head("cut178", "rely", "If you rely on the screen", f"Relying at {cut_a} treats Sino-Forest FY2010 as clear. The paper calls that result a miss.")}
<p>The other two computable years are clear at this line as well. Poseidon has no score in the paper, because the manipulated year never produced an annual filing.</p>
{mark_head("cut178", "doubt", "If you do not rely on it", "The paper types more than one kind of miss. One cut-off does not speak for the set.")}
<p>Threshold, mechanism, a model that had no year to score, and an archive that did not yield two of the filings. The paper keeps those apart.</p>
{mark_head("cut178", "ask", "If you ask for the counterparty", "The paper's checklist says to verify the counterparty, not the ratio.")}
<p>The examples it gives are an undisclosed side agreement and a secretly controlled supplier, found through documents and relationships. <a href="../../flagged-in-hindsight.html#a-checklist-built-only-from-patterns-that-repeat">The checklist is the paper's</a>. The cut-off does not change this mark.</p>
</article>
"""
    high = f"""
{world_open("cut222", f"Cut-off {cut_b}", f"At {cut_b}, only Sino-Forest FY2010 crosses. The other two printed scores stay below the line.")}
<p>At {esc(cut_b)} the printed score {esc(sino)} sits above the line, so this one year flags. {esc(sino09)} and {esc(nortel)} stay below it. Moving the line changes one cell.</p>
<p>The paper calls {esc(sino)} a miss at {esc(cut_a)} and a hit at {esc(cut_b)}, and says no other case in the set is near enough for the choice to matter. The mechanism named in the misses table does not move when the line does.</p>
<p class="acts"><a href="#cut222-rely">Rely on the screen</a><a href="#cut222-doubt">Do not rely on it</a><a href="#cut222-ask">Ask for the counterparty</a></p>
{mark_head("cut222", "rely", "If you rely on the screen", f"Relying at {cut_b} calls Sino-Forest FY2010 flagged and leaves the other two computable years unflagged.")}
<p>One crossing is the whole of what this lever adds. Poseidon still has no score.</p>
{mark_head("cut222", "doubt", "If you do not rely on it", "A single crossing leaves the paper's other limits in place.")}
<p>Mechanism on the years that stay below the line, a model that never saw Poseidon's year, and two filings the paper could not retrieve.</p>
{mark_head("cut222", "ask", "If you ask for the counterparty", "Asking for the counterparty does not depend on which line you use.")}
<p><a href="../../flagged-in-hindsight.html#checklist">The checklist</a> stands at either cut-off. A ratio that agrees is the screen's version of a sum that agrees.</p>
</article>
"""
    rail = (
        '<nav class="rail" aria-label="Exhibits and readings">'
        '<p class="kicker">Exhibits</p>'
        + exhibit_links([
            (1, "Scores"),
            (2, "Cut-off"),
            (3, "Limits"),
            (4, "Thread"),
        ])
        + '<p class="kicker levername">Readings</p>'
        + lever_links([
            ("cut178", f"Cut-off {cut_a}"),
            ("cut222", f"Cut-off {cut_b}"),
        ])
        + '<p class="kicker levername">Thread</p>'
        + '<a class="thread" href="sign.html">The slips, where a total also held</a>'
        + "</nav>"
    )
    body = f"""
<p class="kicker">File 03 · Flagged in Hindsight</p>
<h1>Would you call it flagged?</h1>
<p class="lede">This file reads <a href="../../flagged-in-hindsight.html">Flagged in Hindsight</a>, the working paper on this site. The scores below are quoted from that paper. The comparison is done in <a href="generate.py">generate.py</a>. This page does not recompute an M-score.</p>
<div class="pair" role="group" aria-label="The printed score and the standard cut-off">
  <p><span>Sino-Forest FY2010</span><strong>M = {esc(sino)}</strong></p>
  <p><span>Standard cut-off</span><strong>{esc(cut_a)}</strong></p>
</div>
<p class="preparer">The paper's opening count is 0 of 3 test years at {esc(cut_a)}.</p>
{mark_buttons([
    ("cut178-rely", "Rely on the screen", "rely"),
    ("cut178-doubt", "Do not rely on it", "doubt"),
    ("cut178-ask", "Ask for the counterparty", "ask"),
])}
<p id="markscope" class="markscope" data-base="These marks use the standard cut-off.">These marks use the standard cut-off.</p>
<div class="spread">
{rail}
<div class="document">
<section class="exhibit" id="exhibit-1" tabindex="-1">
  <p class="exnum">Exhibit 01</p>
  <h2>The scores as printed</h2>
  <p>Three test years have a score in the paper. Three cases do not. The right-hand columns are this file's comparison of those printed scores with the two cut-offs the paper names.</p>
  {score_table}
  <p>Sources in the paper: the misses table, and the computation that ships with it, <a href="../../mscore.py">mscore.py</a>, <a href="../../inputs-as-filed.csv">the inputs as filed</a>, <a href="../../mscore-results.csv">the results table</a>.</p>
</section>
<section class="exhibit" id="exhibit-2" tabindex="-1">
  <p class="exnum">Exhibit 02</p>
  <h2>Move the cut-off</h2>
  <p>The paper uses {esc(cut_a)} for the headline count, and it records {esc(cut_b)} as the older line. Only Sino-Forest FY2010 sits between them.</p>
  {low}
  {high}
</section>
<section class="exhibit" id="exhibit-3" tabindex="-1">
  <p class="exnum">Exhibit 03</p>
  <h2>What the screen could not see</h2>
  <ul>
    <li><a href="../../flagged-in-hindsight.html#misses">The misses, typed by cause.</a> Threshold, mechanism, a model that does not apply, an archive that did not yield the filings.</li>
    <li><a href="../../flagged-in-hindsight.html#what-the-accrual-variable-did-and-why-it-matters">The accrual term.</a> In both computable frauds the paper says it pointed the wrong way.</li>
    <li><a href="../../flagged-in-hindsight.html#poseidon">Poseidon.</a> No annual filing for the manipulated year, so no score. The paper's signal is in the interim receivables.</li>
    <li><a href="../../flagged-in-hindsight.html#a-checklist-built-only-from-patterns-that-repeat">The checklist.</a> Verify the counterparty, not the ratio.</li>
  </ul>
</section>
<section class="exhibit" id="exhibit-4" tabindex="-1">
  <p class="exnum">Exhibit 04</p>
  <h2>The thread back</h2>
  <p>The fictional slips ask you to sign a total. This file asks you to call a score. In both rooms a total, or a score, can sit quietly while the composition is the open question. That analogy belongs to this file. The scores, the cut-offs, and the kinds of miss belong to the paper.</p>
  <p class="threadline"><a class="thread" href="sign.html">Thread. Two books of {money(ctx['slip_sum'])}, a repeated source and a missing slip of the same amount. Vireo Slips is fictional.</a></p>
</section>
</div>
</div>
"""
    foot = (
        "<p>Printed scores and cut-offs are quoted from "
        "<a href=\"../../flagged-in-hindsight.html\">Flagged in Hindsight</a>. "
        "The comparison of those printed figures is in <a href=\"generate.py\">generate.py</a>. "
        "This page does not recompute an M-score.</p>"
    )
    keys = keys_block([
        "<kbd>1</kbd> to <kbd>4</kbd> move through the exhibits",
        "<kbd>[</kbd> and <kbd>]</kbd> move the cut-off",
        "<kbd>Y</kbd> rely on the screen, <kbd>N</kbd> do not, <kbd>A</kbd> ask for the counterparty",
        "<kbd>Esc</kbd> returns to the docket",
        "<kbd>?</kbd> opens this list",
    ])
    return chrome(
        "screen.html",
        "Would you call it flagged? · The file",
        f"Sino-Forest FY2010 is printed as M = {sino}. The paper's standard cut-off is {cut_a}.",
        body,
        ["cut178", "cut222"],
        ["rely", "doubt", "ask"],
        keys,
        foot,
    )


def index_page(ctx) -> str:
    slip_m = money(ctx["slip_sum"])
    zero = money(0)
    sino = next(printed for label, _s, printed, _k, _a in ctx["scores"] if label == "Sino-Forest FY2010")
    cut = ctx["cuts"][0][1]
    body = f"""
<p class="kicker">The file · an investigation</p>
<h1>A total can agree while the things inside it do not.</h1>
<p class="lede">Three files. Each one asks you to mark a conclusion, move one assumption, and follow the thread into the next question.</p>
<p class="fiction">Files 01 and 02 are fictional. The desk is called {esc(DESK)}, and every figure in those files is written by <a href="generate.py">generate.py</a>. File 03 reads <a href="../../flagged-in-hindsight.html">Flagged in Hindsight</a>, the working paper on this site.</p>
<ol class="docket">
  <li class="folder">
    <span class="num">01</span>
    <div>
      <h2><a href="sign.html">Would you sign?</a></h2>
      <p>Source slips {slip_m}. Import {slip_m}. The preparer recommends a signature.</p>
      <p class="threadline"><a class="thread" href="entry.html">Thread. The same fictional desk, the next morning: a journal in which every entry balances.</a></p>
    </div>
  </li>
  <li class="folder">
    <span class="num">02</span>
    <div>
      <h2><a href="entry.html">Would you pass the journal?</a></h2>
      <p>{JOURNAL_N} entries. Trial balance {zero}. The preparer recommends a pass.</p>
      <p class="threadline"><a class="thread" href="screen.html">Thread. The working paper tests a quiet total on real filings. The scores there are the paper's.</a></p>
    </div>
  </li>
  <li class="folder">
    <span class="num">03</span>
    <div>
      <h2><a href="screen.html">Would you call it flagged?</a></h2>
      <p>Sino-Forest FY2010, printed as M = {esc(sino)}. The paper's standard cut-off is {esc(cut)}.</p>
      <p class="threadline"><a class="thread" href="sign.html">Thread. Back to the fictional slips, where two books of the same total ask for a signature.</a></p>
    </div>
  </li>
</ol>
<section class="map">
  <h2>How a visit moves</h2>
  <div>
    <ol>
      <li>The docket. The question is the front door.</li>
      <li>The preparer's conclusion, and your mark.</li>
      <li>The exhibits. The papers the conclusion was drawn from.</li>
      <li>The lever. One assumption changes, and the conclusion is read again.</li>
      <li>The thread. A named relationship, which is the way into the next file and, from the third file, into the working paper.</li>
    </ol>
    <p class="archive"><a href="../../index.html">The archive</a><a href="../../flagged-in-hindsight.html">The working paper</a><a href="../../mscore.py">The computation</a><a href="../../atlas.html">The atlas</a></p>
  </div>
</section>
"""
    foot = (
        "<p>Prototype of a different way through the site. The archive is unchanged. "
        "Fictional figures: <a href=\"generate.py\">generate.py</a>, seed 20261215. "
        "Answer key: <a href=\"data/expected.json\">data/expected.json</a>.</p>"
    )
    keys = keys_block([
        "Up and down arrows move between the three files, once one of their titles is focused",
        "<kbd>?</kbd> opens this list",
    ])
    return chrome(
        "index.html",
        "The file · Alex Rajcoomar",
        "Three questions. A total can agree while the things inside it do not.",
        body,
        [],
        [],
        keys,
        foot,
    )


def state_css() -> str:
    groups = [
        ("documents", ["sign", "withhold", "request"]),
        ("void", ["sign", "withhold", "request"]),
        ("payment", ["sign", "withhold", "request"]),
        ("both", ["sign", "withhold", "request"]),
        ("strict", ["pass", "hold", "reclass"]),
        ("waiver", ["pass", "hold", "reclass"]),
        ("cut178", ["rely", "doubt", "ask"]),
        ("cut222", ["rely", "doubt", "ask"]),
    ]
    lines = [
        "/* Generated by generate.py. Highlights the reading and the mark",
        "   when a link is followed with scripts off. */",
        "",
    ]
    for wid, marks in groups:
        selectors = [f"html:has(#world-{wid}:target) .rail a[data-world=\"{wid}\"]"]
        for mark in marks:
            selectors.append(f"html:has(#{wid}-{mark}:target) .rail a[data-world=\"{wid}\"]")
        lines.append(",\n".join(selectors) + " {\n  color: var(--ink);\n  font-weight: 640;\n}")
        for mark in marks:
            lines.append(
                f'html:has(#{wid}-{mark}:target) a[href="#{wid}-{mark}"] {{\n'
                "  background: var(--ink);\n  color: var(--paper);\n  border-color: var(--ink);\n}"
            )
    lines.append(
        "@media (min-width: 60rem) {\n"
        + "\n".join(
            f'  html:has(#world-{wid}:target) .rail a[data-world="{wid}"],\n'
            + ",\n".join(
                f'  html:has(#{wid}-{mark}:target) .rail a[data-world="{wid}"]' for mark in marks
            )
            + " { border-left-color: var(--ink); }"
            for wid, marks in groups
        )
        + "\n}"
    )
    return "\n".join(lines) + "\n"


def write_csv(path: Path, header, rows) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def expected_payload(ctx) -> dict:
    worlds = {}
    for name, row in ctx["worlds"].items():
        worlds[name] = {
            "import_cents": row["import_cents"],
            "names_agree": row["names_agree"],
            "open_ids": row["open_ids"],
            "slip_cents": row["slip_cents"],
        }
    return {
        "bank_credit_cents": ctx["bank_credit"],
        "break_cents": ctx["break_cents"],
        "break_ref": ctx["break_ref"],
        "desk": DESK,
        "fictional": True,
        "flagged_at_printed_cutoff": {key: value for key, value in ctx["flagged"].items()},
        "import_cents": ctx["import_sum"],
        "journal_entries": JOURNAL_N,
        "open_sources_as_filed": [row["source"] for row in ctx["align"] if row["open"]],
        "score_source": "flagged-in-hindsight.html, scores as printed",
        "seed": SEED,
        "seed_drawn": False,
        "slip_cents": ctx["slip_sum"],
        "waiver_cents": WAIVER_CENTS,
        "worlds": worlds,
    }


def write_text(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8", newline="\n")


def audit_html(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    if "\u2014" in text or "\u2013" in text:
        raise SystemExit(f"{path.name} contains a dash the house style does not use")
    ids = re.findall(r'\sid="([^"]+)"', text)
    if len(ids) != len(set(ids)):
        dupes = sorted({i for i in ids if ids.count(i) > 1})
        raise SystemExit(f"{path.name} has duplicate ids: {dupes}")
    idset = set(ids)
    for href in re.findall(r'(?:href|src)="([^"]+)"', text):
        if href.startswith(SITE + "/"):
            continue
        if href.startswith(("http://", "https://", "mailto:", "data:")):
            raise SystemExit(f"{path.name} loads {href}")
        base, _, frag = href.partition("#")
        if not base:
            if frag not in idset:
                raise SystemExit(f"{path.name} points at missing #{frag}")
            continue
        target = (path.parent / base).resolve()
        if not target.is_file():
            raise SystemExit(f"{path.name} links to missing {href}")
        if frag and target.suffix == ".html":
            other = target.read_text(encoding="utf-8")
            if f'id="{frag}"' not in other:
                raise SystemExit(f"{path.name} links to {href}, and that id is missing")


def main() -> None:
    essay = essay_text()
    minus = essay_minus(essay)
    ledger, receipts = journal_rows()
    totals = account_totals(ledger)
    ctx = checks(essay, minus, ledger, totals)

    data = HERE / "data"
    data.mkdir(exist_ok=True)
    write_csv(data / "slips.csv", ["source", "amount_cents"], list(SLIPS))
    write_csv(data / "imports.csv", ["source", "amount_cents"], list(IMPORTS))
    write_csv(data / "journal.csv", ["entry", "account", "debit_cents", "credit_cents"], ledger)
    write_csv(data / "receipts.csv", ["entry", "approved_account", "amount_cents"], receipts)
    payload = expected_payload(ctx)
    write_text(data / "expected.json", json.dumps(payload, indent=2, sort_keys=True) + "\n")
    write_text(HERE / "state.css", state_css())

    pages = {
        "index.html": index_page(ctx),
        "sign.html": sign_page(ctx),
        "entry.html": entry_page(ctx),
        "screen.html": screen_page(ctx),
    }
    for name, html in pages.items():
        if "\u2014" in html or "\u2013" in html:
            raise SystemExit(f"{name} contains a dash the house style does not use")
        write_text(HERE / name, html)
    for name in pages:
        audit_html(HERE / name)

    flagged = ", ".join(
        f"{cut}={'none' if not labels else '+'.join(labels)}"
        for cut, labels in ctx["flagged"].items()
    )
    print(
        f"wrote index, sign, entry, screen, state.css, data/\n"
        f"slips {ctx['slip_sum']} imports {ctx['import_sum']} "
        f"open {'+'.join(row['source'] for row in ctx['align'] if row['open'])}\n"
        f"journal {JOURNAL_N} break {ctx['break_ref']} {ctx['break_cents']} "
        f"bank {ctx['bank_credit']}\n"
        f"screen {flagged}"
    )


if __name__ == "__main__":
    main()
