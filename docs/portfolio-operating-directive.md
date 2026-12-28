# Portfolio operating directive

This is the standing brief for work on Alex Rajcoomar's portfolio. Later sessions inherit it. The repository is the authority when a sentence here and a record disagree: say so, and do not invent a replacement fact.

## Hard limits

- Work on a review branch. Do not push to `main`, merge into `main`, or deploy to production unless the owner asks for that merge in the same conversation.
- Do not edit `.github/workflows/`, `admin.html`, `googlec5e9495193e427b6.html`, or `atlas.js`.
- Facts about Alex come only from `resume.html` and the repository records. The paid line is exactly: `Tax Associate (Co-op) at Taxwide Inc.: worked on 200+ client files.` Do not restate that line as a count of returns prepared. Do not invent experience, metrics, clients, or credentials.
- On the front page and the islands page, the role order is Tax, Audit, FP&A, Data. Consulting stays under Selected and Library only.
- The default theme is dark.
- Visible copy, HTML, and docs use no em dash (U+2014).
- Edit source files. If `build/build_site.py` generates a page, do not hand-edit the generated output. `python3 build/build_site.py` must finish with zero errors. A second run should rewrite nothing.

## What a visitor must be able to do

A recruiter must quickly see the question, Alex's contribution, and why the result matters. A practitioner must be able to inspect the evidence, challenge an assumption, and see what would change the conclusion.

Before a substantial change, write the visitor benefit in this form: "After this change, a visitor can ___, which shows how the owner ___."

## Design with a job

- Forensic Noir: curiosity through a revealing detail, discrepancy, or sequence of evidence. The answer stays easy to reach.
- Swiss Modernism: typography, spacing, alignment, and clear units make priorities and comparisons immediately legible.
- Experimental Lab: the visitor can test a hypothesis, compare scenarios, and reset to a known baseline.

Keep the incumbent visual system. Tighten it. Do not replace it.

## Defensible analysis

- Distinguish Alex's contribution from supplied materials and from synthetic data.
- Label synthetic or fictional data where the visitor first meets it, not only in a later note.
- Show units, periods, sources, assumptions, and limitations beside the figure they qualify.
- For an interactive calculator or lab, changing an input must update every affected figure, chart, and interpretation. Test the boundary just below, at, and just above each threshold that changes a result.
- Keyboard users must be able to reach the same controls, see focus, and reset to the recorded baseline.

## Mobile first screen

On a phone, the first screen of Home and of the islands page should show identity, the Tax, Audit, FP&A, and Data path, and a direct way to the resume or email, without sideways overflow. Desktop composition stays as it is unless a defect requires a change.

## Source map

- Content records live in `content/`.
- Listing pages, Home, and the islands page are generated. Change `build/build_site.py`, `build/isles.py`, `build/desk.py`, and the other generators, then rebuild.
- `site.css` and `isles.css` are hand-maintained.
- Piece pages are held to `content/invariants.json`. A new sentence on a piece is declared in `build/ledger-notes.json`, then `content/ledger.json` is rewritten with `python3 build/ledger.py`.
