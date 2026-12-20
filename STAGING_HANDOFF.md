# Staging handoff: Step 1A foundation

Branch: `grok/staging`.
Starting staging head: `59f35ed0b9a0ec9c6b4415c143a1d5f7d97e3ef9`.
`origin/main` at the start of this pass: `a8121d5391cd0a3fabb9e0666ab7165daa3988a7`.
No commits had landed on staging after `59f35ed`, or on main after `a8121d5`.
This pass did not merge, reset, or rewrite history.

`.github/workflows/build.yml` still triggers only on `push` to `main` and on `workflow_dispatch`. A push to `grok/staging` cannot deploy. The publish rsync still excludes `STAGING_HANDOFF.md` and `STAGING_REVIEW.md`.

Taxwide wording, exact: `Tax Associate (Co-op) at Taxwide Inc.: worked on 200+ client files.`

## What this pass fixed

1. Re-perform is check 67. `origin/main` check 66 remains the hindsight cut-off in `build/claims.py` and `build/flagged_figures.py`. Staging no longer reuses 66. `build/claims.py` refuses two unrelated claims that share a numeric check id, and still allows several falsification fixtures for one control.
2. `OFFLINE_SKIP` and `offline_files()` omit `STAGING_HANDOFF.md` and `STAGING_REVIEW.md`. The generated `offline-manifest.json` lists 205 files, all present in the workflow packaging tree. A full offline save of that packaged tree held 205 of 205 files, and Home and Atlas reloaded offline.
3. At 320 px and 360 px the headline `I make arguments you can audit.` stays in the first viewport. The old `23rem` rule that sent `.display` to `order: 1` is gone. Footnote tap boxes are 24 px and no longer collide. Choosing Audit or Tax keeps the 200+ Taxwide proof fully on the first phone screen.
4. Atlas phone free and role views no longer run to about 22,000 px. Collapsed rows keep the document name and Show sections. The full 1,834-section index stays in the HTML for no-script readers, and Show sections opens from the keyboard. A drag that starts on a label turns the sphere. Pinch and pointer cancel stay on the page. Ordinary scrolling still moves the page. The role note now says how many documents are lit and that search covers 1,834 sections.

## Before and after, 390 px Atlas phone

| View | Height before | Height after | Rows | Mean compact row |
|---|---:|---:|---:|---:|
| Free, after Skip | 21,830 | 11,464 | 79 | 179.8 px to 48.6 px |
| Role, `?lens=audit` | 21,874 | 11,527 | 79 | 48.6 px |
| Fresh tour | 2,868 | 2,868 | 79, list hidden | n/a |

Home 390 Obsidian neutral cold load moved from 186 ms to 151 ms. p95 frame interval stayed about 16.7 ms. Atlas 390 Obsidian tour stayed 2,868 px.

## Instrument studies symbol map

The studies were read from `10cbc2569d6d4489fbbb6531f6713c524790a997` in a temporary directory. Nothing from `experiments/instrument-studies/` belongs in the deploy tree. Step 2 should port behaviour into the generators below.

Canonical staging sources:

- `build/atlas.py`: `harvest()`, `place()`. 79 documents, 1,834 marks, 527,300 words, 54 shared headings.
- `build/build_site.py`: `lens_block()`, `lens_beacons()`, `lens_finding()`, `atlas_teaser_bits()`, statement Re-perform, offline manifest.
- `build/flagged_figures.py`: Sino-Forest figures, `CUTS = (-1.78, -2.22)`, filed inputs.
- `site.js`: Home lens radios, statement order, `lens` carry, `sessionStorage`.
- `atlas.js`: `setView()`, `setCompact()`, `applyLens()`, tour, globe, Planisphere, list, pointer turn.
- `site.css`: tokens, phone breakpoints, Atlas compact rows, lens order.

| Study | Prototype symbols | Staging landing | Step 2 note |
|---|---|---|---|
| Sphere | `dist/sphere.js`: `project()`, `contours()`, `draw()`, role `lit`, gold document centres, brass dial, optional ring | `atlas.js` projection and tour; Home teaser from `atlas_teaser_bits()`; `site.js` lens | Adapt contours only after a grid comparison. Keep the hiring path, role links, and 200+ proof. Drop the tilted ring if it reads as a citation. |
| Meridian | `tools/meridian.py` harvest of shared owners; `dist/atlas/map.js` `project()`, Words/Marks, owner ledger. Opening case: 6,795 + 14,146 + 13,121 = 34,062 | `build/atlas.py` pooled mark weights; Atlas list `data-o` owners | Adopt the ownership breakdown before any new projection. Never add a pooled weight back into every owner. |
| Passage | `tools/corpus.py` `CORPUS`/`HEADINGS`; `dist/passage/passage.js` `read()`, `record()`, `select()`, `view()` | `site.js` lens carry; Atlas `?lens=`; piece URLs and heading ids | Carry a stable document slug and fragment. Keep Back, reduced motion, and the article URL. |
| Threshold | `tools/threshold.py` uses `flagged_figures.load()`, `indices()`, `CUTS`; `dist/proof/threshold.js` `compute()`, wrong-line trial | `build/flagged_figures.py`, `inputs-as-filed.csv`, `mscore-results.csv`, Home `lens_finding()` | Adopt the wrong-line challenge beside the recorded -1.95 finding. Full precision decides the flag. Leave the essay interior intact. |
| Resonance | `tools/resonance.py` concordance; `dist/echo/` optional score | Library and search, not the Home first screen | Keep as an opt-in later view. Pitch is identity, not a claim about meaning. |

Home compositions for Step 2 should compete on the same facts: programme, co-op window January to April 2027, Resume, role chooser, 200+ Taxwide proof, and the Sino-Forest finding. Sphere, Meridian, and Threshold are the instruments named for that step. Passage is the return path. Resonance stays off the first route.

Check numbers: staging Re-perform is 67. Main 66 is the cut-off. Do not reuse 66 on staging.

## Verification on this pass

- `python3 build/build_site.py` twice: second run `rewrote: nothing, pages already current`. Checks passed.
- `python3 build/emdash.py`: `0 files; em dashes 0 before, 0 after`.
- Playwright: check 67, offline save and reload against the unpatched packaging excludes, 320/360/368/390 footnotes and headlines, Audit and Tax 200+ proof, Atlas heights, keyboard Show sections, label drag, pinch, cancel, scroll, and no-script 2,119 Atlas links.
- `admin.html` and `googlec5e9495193e427b6.html` were not touched.
- Article, coursework, calculator, and research interiors changed only where the build rewrote `site.css?v=` and `atlas.js?v=` cache keys.

## Known limitations

- Fresh `atlas.html` still opens the tour. Free and role views show the compact index.
- Phone free view still hides sphere labels; role view names three marks.
- `content/negatives.json` and `content/audit.json` were not re-recorded on this pass.
- The statement total row can still crowd `527,300` against the figure count on a narrow phone. That crowding was already present before this pass.

## Local preview

```
python3 build/build_site.py
python3 build/build_site.py
python3 build/emdash.py
python3 -m http.server 8765
```

Open Home, Home with `?lens=audit`, Atlas, and Atlas with `?lens=audit`. Check 320, 360, 390, and 1440, both faces, Skip to the index, and Re-perform on a statement total.
