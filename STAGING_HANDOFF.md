# Staging handoff: Phase 7 integration

Branch: `grok/staging`.
Defect-fix commit: `67fd56b`.
Production base: `origin/main` at `793bcf4` (audit round 3, after PR 104).
History on this branch was kept. `origin/main` was merged twice: first `e99f853` in `df8c594`, then `793bcf4` in `22cb9ca`. No reset.

This file replaces the Phase 1 to 6 handoff. The Long Room review in `STAGING_REVIEW.md` is historical. `.github/workflows/build.yml` excludes both staging notes from the publish rsync.

## What this branch adds to origin/main

- Home role panel: Open first and Skills sit above the recorded finding. On a 390 px phone the role line sits under those two lists.
- Statement Re-perform: the provenance dialog sums the three origin addends, prints the arithmetic, ticks the addends and the printed total, and announces the result in `#prov-re`.
- Atlas free view: Planisphere, zoom, a role radiogroup, and a recorded finding with Trace the claim.
- Role carry: `lens` travels on the core pages. Yaw and pitch travel to `atlas.html` only, and otherwise stay in `sessionStorage`.
- Check 66 holds the counted origin numbers, the Re-perform control, the polite live region, and `data-roles` on the corpus figure. Main's check 62 is kept.

Taxwide wording, exact: `Tax Associate (Co-op) at Taxwide Inc.: worked on 200+ client files.`

## Phase 7 audit and this pass

Claude Fable 5.2 (`bc-159c9438`) audited `grok/staging` at `3137bda` and listed 7 High defects and 12 Medium defects. This pass is Grok 4.7. Earlier staging phases used other models; those notes remain in git history.

### High

1. Merged latest `origin/main` by `git merge`, keeping main's `carryArrival` behaviour for piece links and staging's core-page carry. The two systems are one carry path. `carryArrival` does not run beside `carryAll`.
2. In-page `#` links return before any rewrite, so Skip to content and statement notes stay on the page.
3. Atlas view is an explicit `globe` / `plan` / `list` state. Planisphere survives reload, a 844 to 780 height resize, `?plan=1`, and List to Planisphere.
4. Planisphere radius is `(1-a)*rhoCam + a*sqrt((1-z)/2)` along the camera-plane direction. The antipode lands on the rim. Marks scale with local map size. After unfold 0.45 the marks share one alpha. A region caption stands down when a leader already names that document.
5. `.lens-cols` uses `order: -1`, so Open first and Skills sit above the fold at 1440 and 390.
6. After a pinch, the remaining pointer rebases `lastX` / `lastY` and the release velocity is zero.
7. Re-perform is check 66, registered in `build/claims.py` and falsified in `build/negatives.py`. The check reads rendered statement, dialog, and corpus markup.

### Medium and polish

- Re-perform prints the sum, ticks the total, shows a tickmark legend, and reserves space for the footing line.
- PAVA clamps each label. Wheel zoom uses `Math.exp(-deltaY * k)`. The reticle names front or back. Quartile rings, dead survey arming, and `.areticle` are gone.
- `?lens=` is accepted only with `Object.prototype.hasOwnProperty.call`. `?lens=constructor` falls back to Everything. Role and camera memory use `sessionStorage` only.
- The 390 px role strip is one line: five role chips and Clear role. Header already carries Home and Atlas.
- The duplicate Taxwide sentence under the 200+ card is gone. The card keeps the exact wording on its accessible name.
- Recorded findings print the Sino-Forest M-score `−1.95` with Beneish flags at `−1.78` and `−2.22`. Unit type is 11 px. Selected has no empty grid cell.
- Atlas roles are a radiogroup with arrow keys and one tab stop. `#atlas-lens` is `aria-live="polite"`. `P`, `+`, `-`, and `0` follow the single-key switch and are named on the keysheet.
- `.cf-dim` uses a muted fill and the `ink-3` text token.

## Verification on this pass

- `python3 build/build_site.py` twice: second run `rewrote: nothing, pages already current`. Checks passed.
- `python3 build/emdash.py`: `0 files; em dashes 0 before, 0 after`.
- Playwright against staging `8765` and `origin/main` `8777`, 1440 and 390, Obsidian and Archival Light:
  - Skip to content stayed on `#main`. Note 2 stayed on `#n2`.
  - Staging `?plan=1` at 390: Planisphere pressed, stage width 350. Reload, 844 to 780 resize, and List to Planisphere kept that view. Main has no Planisphere.
  - Staging antipode mark at camera z `-0.9987` sat 0.9 px from the rim position, radius 194.8 of 194.9.
  - Home Audit: Open first and Skills headings at y 697 on 1440, and y 462 / 711 on 390. All four Audit skills were fully on the 390 screen.
  - Staging zoom `3.000` and button zoom `2.660` both kept section labels (7 or more).
  - `?lens=constructor` on Home, Selected, and Atlas: no `[native code]`, lens Everything, 0 errors.
  - Re-perform: `279,616 + 225,579 + 22,105 = 527,300. Footed: the printed total agrees.` Total ticked. Main has no Re-perform.
  - Hygiene on Home, Atlas, and Selected, both themes, 1440 / 390 / 360: 0 console errors, 0 off-origin requests, 0 overflow, 0 idle `requestAnimationFrame` frames after settle.

Comparison captures, origin/main on the left and staging on the right:

- `/opt/cursor/artifacts/compare_home_1440_dark.png`
- `/opt/cursor/artifacts/compare_atlas_planisphere_1440_dark.png`
- `/opt/cursor/artifacts/compare_atlas_planisphere_390_dark.png`
- `/opt/cursor/artifacts/compare_home_atlas_1440_light.png`

## Known limitations

- A fresh `atlas.html` on main opens the tour. Staging `?plan=1` opens Planisphere. A fresh staging Atlas with no query still opens the tour.
- The controls register prints claims untested while `content/negatives.json` still records code `2062b7b15158` from `b1db54ca`. This pass rebuilt and browser-checked the site. It did not re-record the full falsification suite.
- Browser measurements in `content/audit.json` were recorded on main at `e99f853`. Pages whose inputs moved print not yet measured.
- On a 390 px role strip, Home sphere and Atlas are omitted because the header already has those links. Clear role stays on the strip.
- Article, research, coursework, and instrument interiors were not rewritten, except `site.css?v=`, `site.js?v=`, and `atlas.js?v=` cache keys from the build.
- `admin.html` and `googlec5e9495193e427b6.html` were not touched.

## Local preview

```
python3 build/build_site.py
python3 build/build_site.py
python3 build/emdash.py
python3 -m http.server 8765
```

Open:

- http://127.0.0.1:8765/index.html
- http://127.0.0.1:8765/index.html?lens=audit
- http://127.0.0.1:8765/atlas.html?plan=1
- http://127.0.0.1:8765/selected.html?lens=audit
- http://127.0.0.1:8765/index.html?theme=light&lens=audit

Check both faces, a phone width, Skip to content, Re-perform on a statement total, Planisphere reload, and `?lens=constructor`.
