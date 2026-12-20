# Staging handoff: Phases 1 to 6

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

## Phase 3: dedicated Atlas and sphere

Phase 3 starts from `7410622` and lands in `b907e11`. The Atlas is now a free instrument as well as the production tour. A fresh visit with no query still opens the tour. A visit that carries a role, a face, or both opens the free view on that territory.

### Accepted, adapted, rejected

Claude Fable 5.2 (`bc-04246197`):

1. Re-perform totals: accepted. The statement totals open a provenance dialog with Re-perform. The browser sums the three origin subtotals, ticks each addend, and prints `78 from 3 addends agrees to the printed total.` or the matching words, figures, or tables line. Piece counts `33`, `38`, `7`, and `78` are counted `data.m` numbers. Build check 60 holds the markup, the footing sentence, and `data-roles` parity.
2. Geodesic wavefront and corpus echo: accepted. A lens change spreads the newly lit home marks from the first flagship in 480 ms, with a hairline ring. Reduced motion lights the role at once. `.corpusfig a.cf-row` carries `data-roles`, and one lens choice dims the rows that role does not name. The scale figure draws the pieces large enough for a 500-word square, so Audit lights 9 of its 12 documents there and all 12 on the sphere.
3. Tangent ellipses and far-side chords: accepted. Home and Atlas marks are foreshortened `ctx.ellipse` discs. Both spheres paint the far hemisphere first, then the near one. Far-side chords are dashed and quiet.
4. One camera model: adapted. Atlas pitch now uses the home clamp `Math.PI / 2 - 0.02`, so a polar document can be faced. Drag is scaled by radius and by `sqrt(cos^2(pitch) + 0.12)`. Release friction is `Math.exp(-4.2 * dt)` on both spheres. Flights keep the existing critically damped spring. A full great-circle slerp rewrite was left out: the current shortest-yaw spring already faces a carried centroid without a second camera.

Gemini 4 Neon (`bc-977f6491`):

1. Lambert azimuthal equal-area planisphere, shortcut `P`: accepted. Globe and Planisphere share the circular frame. The homotopy is `s_a(z') = (1 - a) + a / sqrt(2 * (1 + z'))`, driven by the same critically damped spring, and it is instant under reduced motion. The algebraic inverse hit-tests the unfolded disc. Rings sit at 30, 60, 90, 120, and 150 degrees, with 90 degrees at `R / sqrt(2)`. Chords break at `z' < -0.996`.
2. Horizon-aware paint: adapted. Far marks are hard-capped at alpha `0.15` in Obsidian and `0.19` in Archival Light while the view is still a globe. Shared stems and tool tethers keep a ground-foot dot. The rim carries 15 degree ticks, and Archival Light adds the outer hairline. The 256-bin counting sort was rejected: about 1,247 marks sort cheaply, and a second index would not change the picture.
3. Continuous LOD: adapted. Zoom runs in `[0.85, 4]`, not `[0.85, 6]`. Past the frame, a 44 px attitude reticle appears. From zoom `1.25`, quartile rings appear. From `2.2`, a focused or hovered document draws its reading-order hairline once the projected disc is at least 90 px. Deep zoom prints ordinal prefixes on the faced document's later headings. Zoom `6` made labels and hit testing fight the stage on a 1440 px canvas.
4. Labels, mobile names, Atlas role lens: adapted. Ladder placement uses pool-adjacent-violators isotonic regression, so names keep vertical order and do not overlap. On a 390 px canvas the free Atlas may name three orientation marks when a role or the planisphere is on. `#afree` has a keyboard radio group for the role lens, lit documents gain priority, role chords come only from harvested `FACTS.lk`, and the recorded finding with Trace the claim sits above the free bar. The pooled-DOM rewrite and the `+0.20` score hysteresis were rejected: the existing label nodes already cache measured widths, and a second pool would add motion without a clearer name.
5. Camera, pinch, survey, continuity: adapted. Pinch, `Ctrl`/`Cmd` wheel, `+`/`-`/`0`, and the stage `−` / `1×` / `+` buttons change zoom. Plain wheel still scrolls the page. Touch hit radius is 26 px. Survey no longer arms itself after 12 seconds of stillness. `lens`, `yaw`, `pitch`, `zoom`, and planisphere travel by URL and `sessionStorage`, and `pageshow` restores them from the back-forward cache. The `@view-transition` hint was rejected: it is not needed for continuity, and it risks a flash against the idle-frame contract.

`figures.css` stayed generated and unedited. `build/atlas.py` placement coordinates stayed put, so check 28 still holds. Check 50 now allows two `drawChord` calls: the attended document's `lk`, and the active role's `lk`. Both lists are harvested only from `FACTS.lk`.

### Verification

- `python3 build/build_site.py` twice: second run `rewrote: nothing, pages already current`
- `python3 build/emdash.py`: `0 files; em dashes 0 before, 0 after`
- Playwright against production `8777` and staging `8765`: 1440 and 390, Obsidian and Archival Light, zero console errors, zero off-origin requests, zero idle `requestAnimationFrame` after settle
- Fresh Atlas still opens the tour
- Audit on home: 12 marks lit, 5 chords, corpus rows echoed, idle 0
- Re-perform pieces: `78 from 3 addends agrees to the printed total.`, 3 addends ticked
- Atlas `?lens=audit`: free view, yaw/pitch `-0.171` / `0.908`, 12 documents lit, finding `−1.95`, idle 0
- Planisphere: unfold `0.999`, idle 0, on 1440 and 390, dark and light
- Zoom: stage `+` three times reached `1.855`, reticle and quartile rings visible, idle 0
- FP&A on the Atlas: 11 documents lit, finding `$62.46`, idle 0

Side-by-side captures:

- `/opt/cursor/artifacts/compare_home_1440_dark.png`
- `/opt/cursor/artifacts/compare_home_1440_light.png`
- `/opt/cursor/artifacts/compare_home_390_dark.png`
- `/opt/cursor/artifacts/compare_home_390_light.png`
- `/opt/cursor/artifacts/compare_atlas_1440_dark.png`
- `/opt/cursor/artifacts/compare_atlas_1440_light.png`
- `/opt/cursor/artifacts/compare_atlas_390_dark.png`
- `/opt/cursor/artifacts/compare_atlas_390_light.png`

Phase 3 state captures:

- `/opt/cursor/artifacts/after_stage_home_1440_dark.png`
- `/opt/cursor/artifacts/after_stage_home_audit_1440_dark.png`
- `/opt/cursor/artifacts/after_stage_home_reperform_1440_dark.png`
- `/opt/cursor/artifacts/after_stage_home_reperform_ticks_1440_dark.png`
- `/opt/cursor/artifacts/after_stage_home_audit_390_dark.png`
- `/opt/cursor/artifacts/after_stage_atlas_1440_dark.png`
- `/opt/cursor/artifacts/after_stage_atlas_audit_1440_dark.png`
- `/opt/cursor/artifacts/after_stage_atlas_planisphere_1440_dark.png`
- `/opt/cursor/artifacts/after_stage_atlas_planisphere_1440_light.png`
- `/opt/cursor/artifacts/after_stage_atlas_zoom_1440_dark.png`
- `/opt/cursor/artifacts/after_stage_atlas_fpa_1440_dark.png`
- `/opt/cursor/artifacts/after_stage_atlas_audit_390_dark.png`
- `/opt/cursor/artifacts/after_stage_atlas_planisphere_390_dark.png`
- `/opt/cursor/artifacts/phase3_verify.json`
- `/opt/cursor/artifacts/phase3_verify_states.json`

## Phases 4 to 6: one route, editorial craft, 390 px

Phases 4 to 6 start from `ee27628`. They are editorial and navigational. The sphere, the planisphere homotopy, the camera, and the recorded findings were not rewritten.

### Atlas fixes

- Tour: the recorded finding and the role chips are hidden while `body` lacks `atlas-free`, so Plate 01 reads in full above Back and Next. Free and Role modes show both.
- Role names come from `lenses.roles[].label` through a new `#lens-labels` JSON block, so the chip and the status print `FP&A`, not `Fpa`. The status reads `Role: Audit · 12 documents lit.`
- Labels: document names stand on a `--paper` plate at 88 percent with an inset hairline on the side the leader arrives from. Region captions use an 84 percent plate with a top hairline. Ladder gap is 25 px, or 16 px with a focused document. The clash margin is 4 px. Region clearance is 12 px by 10 px, measured from the caption's own height. Labels are no longer depth-faded once the planisphere is more than 45 percent unfolded.
- A role chosen on the Atlas now rewrites `?lens=` with `history.replaceState` and dispatches `lenschange`. Before this, the shell read the stale address first and carried the previous role onward.
- Role chips are a 3 by 2 grid on desktop, so `Consulting` no longer wraps alone.

### Connected navigation

- `role_context(page)` in `build/build_site.py` writes a context strip under the header on Work, Selected, Resume, and About. It stays hidden until a role is carried.
- The strip shows `Reading as {Role}`, one focus sentence per page from `CTX_FOCUS` (counts are `len(lens_pieces(role))` and `len(P)`), and an `Open first` link. Selected omits `Open first` because its hire brief already names that piece.
- The strip switches role in place, without a reload, and offers `Clear role`, `← Home sphere`, and `Atlas →`. Switching rewrites the address, updates storage, and dispatches `lenschange`. `carryAll` skips `data-ctx` links so a switch keeps its own role.
- Work rows for the role carry a 2 px accent rule and an accent number: Audit 12, Tax 6, FP&A 11.
- The hire brief and the resume links re-apply on `lenschange`, so the brief and the resume pieces follow a switch without a reload.
- Header: the `/` search key reads as a key cap. Focus rings were added to the nav, Resume, and icon buttons.

### Editorial

- Resume and Selected open on the same ruled kick as Work and About, not the boxed eyebrow. Resume: `Resume / Co-op, January to April 2027`. Selected: `Selected work / 7 files, one shape`.
- The Selected hire brief now carries the role's recorded finding, with Trace the claim, under the Taxwide proof: `−1.95` for Everything, Audit, and Consulting; `$2,450.00` for Tax; `$62.46` for FP&A and Data.
- The home sphere key is left-aligned with `text-wrap: pretty`, so the six-line centred paragraph under the sphere is gone.

### 390 px

- Header: two rows, 93 px, down from 120 px on production. Row 1 holds the brand, a 44 px Resume button, and 44 by 44 icon buttons for search and theme. Row 2 spreads the five nav links across the width at 44 px tall, up from 37 px. At 320 px the header falls back to three aligned rows.
- The thumb index tabs (30 by 32 px) are hidden under 44rem, which returns 20 px of measure. A 44 px `To top` button sits bottom-right.
- Atlas free view: the stage comes first, then the controls, then the roles. `Planisphere` sits 5 px under the stage, not about 600 px below it. Chips are 44 px tall, zoom buttons 44 px wide, and roles are a 3 by 2 grid.
- Targets: stacked controls are at least 44 px. Links inside running text take extra height as line-neutral padding, and table links use an invisible `::after` hit area so the dotted rules do not move. Permalink anchors are hidden when the device cannot hover. Everything audited is at least 36 px tall, above the 24 px WCAG 2.2 AA floor. The home chart bars (8 px SVG marks) were left alone because their rows are also listed as links.
- The context strip fits all five roles in one row at 320 px, with `Clear role` beside the Home and Atlas links.

### Verification

- `python3 build/build_site.py` twice: second run `rewrote: nothing, pages already current`
- `python3 build/emdash.py`: `0 files; em dashes 0 before, 0 after`
- Interior HTML changes are `site.css?v=`, `site.js?v=`, and `atlas.js?v=` cache keys only.
- Playwright against production `8777` and staging `8765`: 1440 and 390, Obsidian and Archival Light, eight page states each (Home, Atlas, Work, Selected, Resume, About, Home with Audit, Work with Audit). Each side ran 32 times: 0 console errors, 0 off-origin requests, 0 overflow, and 0 idle `requestAnimationFrame` frames in the second after a 4.5 second settle.
- Overflow is 0 at 320, 360, and 390 on every core page, with and without a role.
- Walkthrough: Home Audit, then Work (`lens=audit`, strip reads Audit), then switch to Tax (6 rows marked), then Atlas (Tax checked), then Planisphere, then FP&A (`Role: FP&A · 11 documents lit.`, address `lens=fpa`), then Resume (strip reads FP&A), then `/` search, Esc, `Clear role` (strip hidden, address drops `lens`), then Home (Everything).

Captures, production on the left and staging on the right:

- `/opt/cursor/artifacts/compare_home_1440_dark.png`
- `/opt/cursor/artifacts/compare_home_1440_light.png`
- `/opt/cursor/artifacts/compare_home_390_dark.png`
- `/opt/cursor/artifacts/compare_home_390_light.png`
- `/opt/cursor/artifacts/compare_atlas_tour_plate01_1440_dark.png`
- `/opt/cursor/artifacts/compare_atlas_tour_plate01_1440_light.png`
- `/opt/cursor/artifacts/compare_atlas_planisphere_1440_dark.png` (production has no planisphere, so it shows its free view)
- `/opt/cursor/artifacts/compare_atlas_zoom_1440_light.png` (production has no zoom)
- `/opt/cursor/artifacts/compare_atlas_planisphere_390_dark.png`
- `/opt/cursor/artifacts/compare_work_1440_dark.png`
- `/opt/cursor/artifacts/compare_work_1440_light.png`
- `/opt/cursor/artifacts/compare_work_390_light.png`
- `/opt/cursor/artifacts/compare_selected_1440_light.png`
- `/opt/cursor/artifacts/compare_selected_390_dark.png`
- `/opt/cursor/artifacts/compare_resume_1440_dark.png`
- `/opt/cursor/artifacts/compare_resume_390_light.png`
- `/opt/cursor/artifacts/compare_about_1440_dark.png`
- `/opt/cursor/artifacts/compare_about_390_light.png`
- `/opt/cursor/artifacts/connected_navigation_role_carry_1280.webm`

## Architecture notes

`build/build_site.py` owns the lens panels, the computed findings, the Taxwide line, the Atlas role note, the planisphere and zoom controls, the counted statement subtotals, the provenance Re-perform control, and `data-roles` on the corpus figure. Check 60 reads those facts back.

`site.js` owns the home lens, the home sphere, the corpus echo, Re-perform, orientation restore, the hire brief, the context strip, and the carry of `lens`, `yaw`, `pitch`, and Atlas `zoom`. The carry block and the strip sit after the hire-brief block so check 59 still extracts only the lens handler, which ends at `})();` followed by `/* The hire brief`. `lenschange` is the one role channel: the home lens, the strip, and the Atlas dispatch it, and the brief, the resume links, the corpus echo, and the carry listen. The home sphere writes `data-yaw` and `data-pitch` on first paint and whenever it settles. Motion runs only after pointer, focus, key, lens, or scroll, then stops.

`atlas.js` owns the free camera, the planisphere homotopy, zoom, the role lens, PAVA labels, and the recorded chords. A carried role opens the free view on that territory and does not start the tour or the free-view drift.

## Known gaps

- On a 390px Everything view, the Taxwide line and the start of the finding sit where production showed the method sentence. The `200+` proof remains on the first screen.
- Work, Selected, Resume, and About show the carried role in a strip. They do not redraw a sphere of their own.
- About is visually unchanged from production apart from the header and the strip.
- Clearing the role removes the strip at once, so the page rises by the strip's height (about 75 px on desktop).
- Page-to-page navigation uses production's cross-document view-transition fade, so in a recording both pages briefly show together. This is unchanged from production.
- At 320 px the header uses three rows.
- The corpus scale figure omits pieces too short for a 500-word square, so a role can light fewer rows there than on the sphere.
- `STAGING_REVIEW.md` is leftover Long Room history. This file is the current handoff.

## Phase 7 brief: independent multi-model criticism and final verification

Work only on `grok/staging`. Do not push `main`. Do not open a pull request or issue. Do not touch `googlec5e9495193e427b6.html` or `admin.html`. Do not rewrite article, research, coursework, or instrument interiors. Keep zero em dashes, zero external requests, zero idle `requestAnimationFrame` after settle, Obsidian as the default, the Archival Light contrast floors (check 36), and the exact Taxwide line.

Phase 7 is criticism, then the smallest fixes it justifies. It is not a redesign.

1. Independent critics. Give at least two models from different families only the comparison captures, the walkthrough video, and a 390 px and 1440 px session on staging. Do not show them this handoff first. Ask each, separately: where would a recruiter stop reading, what reads as decoration rather than evidence, and which control fails on a thumb.
2. Triage. List every finding as accepted, adapted, or rejected, with one reason, in the format Phase 3 used. Reject anything that needs a new metaphor, a new hue, or a second sphere.
3. Targeted checks a critic may miss:
   - Keyboard only: Tab from the skip link through the header, the strip switch, and `Clear role`. Focus should land on `main h1` after Clear. Check `/` and `?` on every core page.
   - Screen reader: the strip is an `aside` labelled `Reading as`, and the switch is a `nav` labelled `Switch role` with `aria-current` on the active role. Confirm the announcement after a switch is not silent.
   - Back and forward: Work, then switch to Tax, then Atlas, then Back. Work should restore Tax from the back-forward cache.
   - Reduced motion, forced colours, and 200 percent zoom at 1440.
   - Print: Resume and Selected print without the strip, the header controls, or the To top button.
4. Final verification. Rebuild twice to `rewrote: nothing` and run `python3 build/emdash.py`. Run Playwright against production and staging at 1440 and 390 in both themes, on every core page with and without a role, plus the Atlas tour, planisphere, and zoom. Report console errors, off-origin requests, overflow, and idle frames as counts. Re-shoot the comparison set and save it with the same filenames.
5. Write the final handoff as a release note: what changed from production, what was verified, and what remains. Then commit and push only `origin grok/staging`.
