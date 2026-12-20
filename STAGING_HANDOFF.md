# Staging handoff: Phases 1 to 3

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

## Architecture notes

`build/build_site.py` owns the lens panels, the computed findings, the Taxwide line, the Atlas role note, the planisphere and zoom controls, the counted statement subtotals, the provenance Re-perform control, and `data-roles` on the corpus figure. Check 60 reads those facts back.

`site.js` owns the home lens, the home sphere, the corpus echo, Re-perform, orientation restore, and the carry of `lens`, `yaw`, `pitch`, and Atlas `zoom`. The carry block sits after the hire-brief block so check 59 still extracts only the lens handler. The home sphere writes `data-yaw` and `data-pitch` on first paint and whenever it settles. Motion runs only after pointer, focus, key, lens, or scroll, then stops.

`atlas.js` owns the free camera, the planisphere homotopy, zoom, the role lens, PAVA labels, and the recorded chords. A carried role opens the free view on that territory and does not start the tour or the free-view drift.

## Known gaps

- On a 390px Everything view, the Taxwide line and the start of the finding sit where production showed the method sentence. The `200+` proof remains on the first screen.
- Library, About, and Resume carry the role and orientation in the URL. They do not yet redraw a sphere of their own.
- The corpus scale figure omits pieces too short for a 500-word square, so a role can light fewer rows there than on the sphere.
- `STAGING_REVIEW.md` is leftover Long Room history. This file is the current handoff.

## Phase 4 to 6 brief: Claude Opus 5.5, Creative Director and Editorial Designer

Work only on `grok/staging`. Do not push `main`. Do not open a pull request. Do not touch `googlec5e9495193e427b6.html` or `admin.html`. Do not rewrite article, research, coursework, or instrument interiors.

Phase 3 finished the instrument. Phases 4 to 6 are editorial, not another sphere rewrite. Keep the Atlas, the home sphere, the role carry, the recorded findings, the Taxwide line, Obsidian as the default, Archival Light contrast floors, zero em dashes, zero external requests, and zero idle `requestAnimationFrame` after settle.

Phase 4, Navigation and Homepage editorial craft:

- Make the first screen read as a hiring argument before it reads as a catalogue. The headline, the role lenses, the `200+` proof, and the Taxwide line should stay on the first desktop screen, and the phone Everything panel should keep that same order.
- Tighten the header, the thumb index, and the path from Home to Work, Atlas, Hire, About, and Resume so a recruiter never has to decode the instrument to find the work.
- Keep the sphere as evidence beside the argument. Do not add a second homepage metaphor.

Phase 5, Work, Library, Hire, About, Resume:

- Give Work and Library a reading order a recruiter can finish: featured independent work first, then the rest, with the same role lens already carried in the URL.
- Hire should open on the role already chosen, with the recorded finding and Trace the claim, then the pieces that prove it.
- About and Resume should carry the same Taxwide wording and the same role, without inventing a new biography.
- Library, About, and Resume may show the carried role in type. They do not need their own sphere unless the page would otherwise lose the argument.

Phase 6, Mobile:

- At 390 px, keep the proof, the Taxwide line, the finding, and the first featured piece reachable without hunting.
- Atlas free controls, the role radios, Planisphere, and zoom must remain usable with a thumb, and the three orientation labels must stay readable.
- Check both themes. Text stays at or above 4.5:1, non-text at or above 3.0:1.

Rebuild twice to `rewrote: nothing`, run `python3 build/emdash.py`, capture production versus staging at 1440 and 390 in both themes, update this handoff, commit, and push only `origin grok/staging`.
