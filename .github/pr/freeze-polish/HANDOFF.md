> **Paused after merging main at 81a692c.** Start with [RESUME.md](RESUME.md) for the current status and commands. Earlier base and test instructions below are historical.

# Freeze polish: handoff

Branch `claude/freeze-polish`, cut from `codex/freeze-rehearsal` at `4b39bbc`.
Draft PR into `codex/freeze-rehearsal`, titled "Freeze polish (merge into 74)".
Work paused at the user's request. Everything below is the state of the branch
as pushed. The build passes, and a second run prints `rewrote: nothing`.

## Prompt for the next agent

> You are finishing the "freeze polish" pass on `alexrajcoomar/alexrajcoomar.github.io`,
> branch `claude/freeze-polish` (draft PR into `codex/freeze-rehearsal`). Read
> `.github/pr/freeze-polish/HANDOFF.md` first: it lists what is done, what is not and
> how to verify. Rules: no force-push, nothing to `main`, never edit `build/atlas.py`
> or the placement code in `atlas.js`, change no numbers or facts beyond the listed
> items, and never use he/she/him/his for Alex. Finish the open items in the order
> given, then run the full verification and put before/after screenshots under
> `.github/pr/freeze-polish/`. Report the commit you tested, what passed, and anything
> you could not fix, in the PR description under a `## CODEX REPORT` heading.

## Done (built and checked, not all re-shot)

| # | Item | Where |
|---|---|---|
| 1 | Five Shall Paragraphs: "The framing is half wrong", "available through a university library"; also neutral wording for "you must say so", "Everything you say", "If you build the piece" | `five-shall-paragraphs.html` (heading id kept) |
| 2 | IFRS 15 memo: the brief / the piece / by instruction / in Chrome / (University of Waterloo access) / neutral dating sentence | `ifrs15-verification-memo.html` |
| 3 | `HOME_ROWS = 7`; the comment is rewritten; home's counts follow | `build/build_site.py` |
| 4 | Vintage specimen on research.html: piece's mark classes carried over, mapped to site inks (legend spacing, outlined construction box, readable dark text) | `site.css` (`#spec-vintage …`) |
| 5 | Flagged variable table: `k+": "+LONG[k]` | `flagged-in-hindsight.html` |
| 6 | Price of Divergence: 3 `&mdash;` set as comma/colons | `price-of-divergence.html` |
| 7 | Whose Losses Count Panel A: artboard 740 → 772, label no longer clipped | `whose-losses-count.html` |
| 8 | Brittle Network: hypothesis joiners and mode strings set as colons | `brittle-network.html` |
| 9 | Vintage Fig. 3: `9.625%` up to y=221, bracket label to y=244 | `the-trillion-dollar-vintage.html` |
| 10 | Singular nouns via `cn()` helper on every "N words / figures / tables" line the build writes; checks 38 and 40 updated to expect the singular | `build/build_site.py` |
| 11 | He/his for Alex removed from Atlas key, Controls claim, Colophon notes, build comments and messages | `build/build_site.py`, `build/claims.py`, `build/ledger-notes.json` |
| 12 | Home word split now says it counts only pieces of 1,200 words or more, and why the statement runs higher | `build/build_site.py` |
| 13 | Controls note prints the live piece count; Colophon note says 69 | `build/claims.py`, `build/ledger-notes.json` |
| 14 | "résumé" → "resume" | `content/review.json` |
| 15 | Neutral address in AFM 291 ch1/2/3/4/6/9/10, afm291.html, Revenue Atlas, Journal Entries, Transformers guide, Daily Learning Cockpit; every changed held sentence declared as a phrase pair (or one strike + addition for the memo) in `build/ledger-notes.json` → `content/ledger.json` | those pages |
| 17 | Em dashes written by script or as entities converted by the `emdash.py` rule in: Study System (328), Gap Map (82), predictive-history-archive (70 + 4 by hand), ECON 102 (30), Law Arena (226 + 2 placeholders). Also done because a site-wide check needs it: Practice Arena (163), Skill Forge (155), Predictive History (20 + 4), Flagged (29), Cockpit (20 + 2), Brittle (4). Every converted script still parses (`node --check`) | `build/emdash.py` gained `js_literals`, `script_dashes`, `convert_scripts`, entity handling |
| 18 | Archive Fig. 3: notes moved under the last row, long note split. Fig. 12: note moved below pillar 5, artboard extended; pillar 5's own label was white-on-white and now uses `onbar2` | `predictive-history-archive.html` |
| 19 | Not Significant Fig. 8 and Fig. 10 source lines split over three lines each, artboards extended | `not-significant.html` |
| 22 | `reader.html` and `build/reader_build.py` removed; references cleaned from `build_site.py`, `measure.js`, `measure_plan.py` | |

Metrics: `node build/measure.js` re-measured the changed pieces. Three pieces
nobody edited here also moved (Canadian DCF/CCA, Flagged in Hindsight, IFRS 15
Judgment Trainer): `content/metrics.json` was last written on main before the
exhibit PRs #63–#65, so the rehearsal head carried stale counts. Totals are now
514,544 words · 213 figures · 864 tables (were 511,988 · 206 · 856). This is
what CI would measure on merge.

## Not done

1. **Item 20, Hype Cycle "Beyond → Swamp → Cliff"** (`hype-cycle.html` ~line 345,
   `x="650" y="262"`, runs past the 720 viewBox). Suggested: `x="688" y="256"
   text-anchor="end"`, then check it clears the dashed line and "④ HANG ON TOO LONG".
2. **Item 21, dark-face chart text:**
   - Hype Cycle: text fills are hard-coded light hexes (`#475569`, `#64748b`,
     `#5b3fa8`, `#7c3aed`, `#0d9488`, `#dc2626`). The page's dark palette lives in
     the `@media (prefers-color-scheme:dark)` block (~line 47) and in the
     `:root[data-theme="dark"]` block (~line 81). Add text-fill overrides in
     both, for example `.dia svg text[fill="#475569"],.dia svg text[fill="#64748b"]{fill:#9da8b8}`,
     violet → `#a08ad6`, teal → `#b7d4d1`, red → `#e97575`. Exclude the boxed labels
     (`text-anchor="middle"` on light rects, ~lines 364–366).
   - AFM 291 Study System impairment diagram (`#c-ch10-floor`, drawn by script):
     `.v-lab` and `.v-num` (~line 2038) have no fill, so they fall back to black. Add
     `.v-lab:not([fill]),.v-num:not([fill]){fill:var(--ink)}` so explicit fills still win.
   - AFM 274 Capital Structure pie (`svg[aria-label="The pizza (MM I)"]`): the "E"
     and "=" labels.
   - Transformers guide block diagram: "REPEATS N TIMES" (`fill="#1f3a5f"`, ~line 599)
     and "residual".
3. **Check 23 extension and proof.** `emdash.script_dashes()` and the entity
   counting in `emdash.prose_dashes()` exist and are already used by the
   converter. `prose_dashes` now counts entities, so check 23 catches `&mdash;`
   today. Still to do in `build/build_site.py` check 23 (~line 6630): call
   `emdash.script_dashes(text)` per page and add a problem when it is non-empty.
   Add falsification cases to `build/negatives.py` next to the two existing `"23"`
   cases (~line 226): one planting `&mdash;` in a piece's prose, and one planting
   `<script>document.body.append("a — b")</script>`. Then run
   `python3 build/negatives.py` and show that both are caught. Also update the
   claim text in `build/claims.py` ~line 556 to say it covers entities and
   script-written text. `admin.html` is still skipped by check 23 (protected by
   check 33). Its four script dashes and its "first six featured pieces" line are
   left as they are; flag them to Alex.
4. **Verification not yet run:** `python3 build/emdash.py --dry`,
   `python3 build/negatives.py --jobs 3` (code changed, so it must re-run),
   `node build/audit.js && node build/audit.js --falsify`,
   `python3 build/claims.py --record-run 1`, build twice. `/usr/bin/chromium` does
   not exist in this container: use `PW_CHROMIUM=/opt/pw-browsers/chromium-1243/chrome-linux64/chrome`
   or leave it unset. Watch the home page's return-to-top frame count now that the
   band has 7 rows: the old comment recorded one frame over the bound at 7 rows.
5. **Screenshots:** before shots for items 4, 7, 9, 18, 19, 20 and 21 are in
   `before/` (taken from an untouched `4b39bbc`). After shots exist only for 4, 7,
   9 and 18; the Fig. 12 after shot predates the pillar-5 label fix. Re-shoot every
   item at 320, 390 and 1280, light and dark. Text items (1, 2, 5, 6, 8, 10–15) can
   be shown with a cropped shot of the changed line. Helper: `shot.js` here
   (`node shot.js jobs.json outdir`, serve the tree with
   `python3 -m http.server 8765`, `PORT=` picks another port).
6. **Item 16** (The Delayed Test he/his) skipped as instructed, waiting on Alex.

## Judgement calls to review

- Item 15 rewrites the lines where the assistant spoke to Alex about Alex's
  files, instructions, uploads, syllabus, course and schedule. Ordinary teaching
  "you" ("if you sold only this one asset…", "your intervals are too tight") is
  left alone, as is interactive UI text ("Check your answer", "your browser").
- Item 17 goes beyond the five listed pages because a site-wide check 23 would
  otherwise fail on Practice Arena, Skill Forge, Predictive History, Flagged,
  Cockpit and Brittle. The conversions use the existing rule (colon before a
  capital, comma otherwise), so some read stiffly ("value changes, no completed
  transaction yet"). A human read is worth it.
- SVG `<text>` is outside check 23's scope (svg is skipped). A few em dashes
  remain there, for example Not Significant Fig. 10 "— and therefore
  underprovides", plus tooltip `data-t` attributes in the archive.
