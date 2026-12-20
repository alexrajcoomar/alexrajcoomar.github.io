# Staging handoff: Phases 1 and 2

Branch: `grok/staging`. Production base: `origin/main` at `9361379`.
History on this branch was kept. The Long Room shell is gone. Production architecture is restored and then extended.

## Phase 1: production foundation

Restored from `origin/main` onto `grok/staging` without resetting the branch:

- `build/build_site.py`
- `site.css`, `site.js`, `atlas.js`, `figures.css`
- `SYSTEM_ARCHITECTURE_AND_CREATIVE_BRIEF.md`

Article, research, coursework, and instrument interiors were left as production wrote them. Rebuilds may refresh `site.css?v=` and `site.js?v=` cache keys only.

Baseline production captures, 1440px and 390px, Obsidian and Archival Light:

- `/opt/cursor/artifacts/before_prod_home_1440_dark.png`
- `/opt/cursor/artifacts/before_prod_home_1440_light.png`
- `/opt/cursor/artifacts/before_prod_home_390_dark.png`
- `/opt/cursor/artifacts/before_prod_home_390_light.png`
- `/opt/cursor/artifacts/before_prod_atlas_1440_dark.png`
- `/opt/cursor/artifacts/before_prod_atlas_1440_light.png`
- `/opt/cursor/artifacts/before_prod_atlas_390_dark.png`
- `/opt/cursor/artifacts/before_prod_atlas_390_light.png`

## Phase 2: homepage and connected sphere

A role lens now does four things on the home sphere:

1. Turns the sphere to the centroid of that role's lit documents.
2. Lights those marks and draws chords among the named documents.
3. Writes "Facing the {Role} territory" when no featured row is on the reading line.
4. Places a recorded finding beside the professional proof, with Trace the claim.

Findings, computed from the recorded files:

- Everything, Audit, Consulting: Sino-Forest FY2010 M-score `−1.95` from `mscore-results.csv`, opening `flagged-in-hindsight.html`.
- Tax: fictional T1 reconciliation `$2,450.00` from `content/sign-case.json`, opening `would-you-sign.html#mark`.
- FP&A and Data: Dollarama bridge gap `$62.46` from `content/valuation-output.json`, opening the Dollarama desk.

Taxwide wording, exact: `Tax Associate (Co-op) at Taxwide Inc.: worked on 200+ client files.`

The selected role and the sphere's yaw and pitch travel on `index.html`, `atlas.html`, `library.html`, `resume.html`, `about.html`, and `selected.html` as URL params, with session and local storage as the fallback. Arriving on the Atlas with a carried orientation opens the free view on that same face, lights the carried role, and does not start the tour or the free-view drift. A fresh Atlas visit, including a reload of `atlas.html` with no query, still opens the production tour.

On a phone, the Everything panel keeps the `200+` proof, then the Taxwide line, then the finding. Desktop keeps the proof in the hero slot so the headline and lenses stay on the first screen.

Salvaged from the Long Room, now inside the production files: Trace the claim. The command palette and reading trails were already in production `site.js` and `atlas.js`.

## Architecture notes

`build/build_site.py` owns the lens panels, the computed findings, the Taxwide line, the Atlas role note, and the known-number list used by check 13. Practice asides still carry `data-practice`; the phone copy of the Everything proof does not, so check 13 still sees one proof per cell.

`site.js` owns the home lens, the home sphere, orientation restore, and the carry of `lens`, `yaw`, and `pitch`. The carry block sits after the hire-brief block so check 59 still extracts only the lens handler. The home sphere writes `data-yaw` and `data-pitch` on first paint and whenever it settles. Motion runs only after pointer, focus, key, lens, or scroll, then stops.

`atlas.js` declares the `lns` channel, lights carried-role marks, recedes the rest, writes camera yaw and pitch on `#acanvas`, and restores a carried face after tour or free-mode setup would otherwise fly the camera.

## Verification

- `python3 build/build_site.py` twice: second run `rewrote: nothing, pages already current`
- `python3 build/emdash.py`: `0 files; em dashes 0 before, 0 after`
- Playwright against production `8777` and staging `8765`: 1440 and 390, dark and light, zero console errors, zero external requests, zero idle `requestAnimationFrame`
- Audit lens: 12 marks lit, 5 chords, finding `−1.95`, Atlas yaw/pitch `-0.171` / `0.908` held, return home restored the same face and the Audit radio

Side-by-side captures:

- `/opt/cursor/artifacts/compare_home_1440_dark.png`
- `/opt/cursor/artifacts/compare_home_1440_light.png`
- `/opt/cursor/artifacts/compare_home_390_dark.png`
- `/opt/cursor/artifacts/compare_home_390_light.png`
- `/opt/cursor/artifacts/compare_atlas_1440_dark.png`
- `/opt/cursor/artifacts/compare_atlas_1440_light.png`
- `/opt/cursor/artifacts/compare_atlas_390_dark.png`
- `/opt/cursor/artifacts/compare_atlas_390_light.png`

After captures of the Phase 2 states:

- `/opt/cursor/artifacts/after_stage_home_1440_dark.png`
- `/opt/cursor/artifacts/after_stage_home_audit_1440_dark.png`
- `/opt/cursor/artifacts/after_stage_home_audit_trace_1440_dark.png`
- `/opt/cursor/artifacts/after_stage_home_audit_1440_light.png`
- `/opt/cursor/artifacts/after_stage_home_390_dark.png`
- `/opt/cursor/artifacts/after_stage_atlas_audit_1440_dark.png`

## Known gaps

- Default Atlas, with no carried role, still matches the production tour. The dedicated Atlas redesign is Phase 3.
- On a 390px Everything view, the Taxwide line and the start of the finding sit where production showed the method sentence. The `200+` proof remains on the first screen.
- Library, About, and Resume carry the role and orientation in the URL. They do not yet redraw a sphere of their own.
- `STAGING_REVIEW.md` is leftover Long Room history. This file is the current handoff.

## Phase 3 brief: dedicated next-generation Atlas

Work only on `grok/staging`. Do not push `main`. Do not open a pull request. Do not touch `googlec5e9495193e427b6.html` or `admin.html`. Do not rewrite article, research, coursework, or instrument interiors.

Build the Atlas as the next full instrument, on top of the Phase 2 carry:

- Keep a fresh visit on the production tour unless the reader arrives with a carried role or orientation.
- When a role is carried, keep the restored face, the lit cluster, and the role note, and make the lit documents readable as a territory: names, chords, and a short recorded finding for the faced document.
- Give the free Atlas the same micro-detail as the home sphere: hairlines, crosshairs, tabular figures, selection states, pointer and focus response, WCAG AA in Obsidian and Archival Light.
- Persist any Atlas turn back to home through the same `yaw` and `pitch` params.
- Zero idle `requestAnimationFrame`, zero external requests, zero em dashes.
- Capture production versus staging at 1440 and 390, dark and light, and do not regress the default Atlas.
- Rebuild twice to `rewrote: nothing`, run `python3 build/emdash.py`, update this handoff, commit, and push only `origin grok/staging`.
