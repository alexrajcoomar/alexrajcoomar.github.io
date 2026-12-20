# Comparison and transfer plan

**Recommendation. Lead with an auditable decision and retain staging's direct hiring path.** A memorable first impression is valuable. A recruiter who can repeat a specific finding after one minute has a reason to call.

## What was compared

The [production homepage](https://alexrajcoomar.net/) matched the local homepage byte for byte during this study. Production and [staging 59f35ed](https://github.com/alexrajcoomar/alexrajcoomar.github.io/tree/59f35ed0b9a0ec9c6b4415c143a1d5f7d97e3ef9) were rendered at 1360 and 390 CSS pixels. The private staging URL returned 401, so staging used the exact public archive. The staging handoff and review take precedence over older counts and proposals in the creative brief and Atlas concepts. [Baseline captures](../previews/baselines/) show the Audit lens and Atlas comparison. Production opens its tour for the plan query. Staging opens the disc.

| Rank | Transfer | Existing strength | New result and cost | Decision |
|---|---|---|---|---|
| 1 | Threshold's wrong-line challenge | The essay already supports changing a screening cut-off. Staging adds a recorded claim. | A calculation error survives both flag tests. Visitors can expose it. Moderate. | Adopt the challenge and exact comparison. Test the dial as a separate route. |
| 2 | Meridian's ownership ledger | The current Atlas positions shared marks between owners. | All 54 shared headings reconcile to source contributions. Moderate. | Adopt the breakdown before any new projection. |
| 3 | Passage return links | Staging carries a role and remembers camera state. | A document and heading survive a trip between representations. Moderate. | Adopt stable anchor identity and Back behaviour. |
| 4 | Sphere inspection | The production globe is recognizable. Staging prioritizes role evidence. | Selected nodes gain depth, contours and links. More first-use CPU and lower role placement. High. | Adapt, preserving the existing hiring path. |
| 5 | Meridian relief | The staging disc cuts only at the antipode. | The flat view compares density by marks and words. It introduces a seam and a new asset. High. | Offer on demand after the list and globe. |
| 6 | Resonance | Search and links already help a deliberate visitor. | Paired excerpts reveal how a word changes context across seven works. Moderate. | Adopt silent comparison first. Keep opt-in sound experimental. |
| 7 | A universal animated shell | The static site supports direct entry, keyboard use and offline reading. | A full replacement would complicate history and generated pages. Very high. | Abandon for this hiring cycle. |

## File-level integration

Work on a fresh integration branch from the intended base. This review directory contains static demonstrations and should stay out of the Pages publish tree. The current workflow publishes a broad copy of the repository. Exclude the review directory before considering a merge, or port individual changes separately. Never run a full production build against the sole copy of a working tree.

1. **Data.** Extend `build/atlas.py` at harvest and place to retain per-owner slug, stable anchor, allocated weight and the canonical listed mark. Preserve original location and denominators. Use `content/pieces.json`, `content/metrics.json` and `content/resume.json` in their existing roles. Surface recalculated counts from the build. Keep `content/audit.json`, `negatives.json`, `invariants.json` and fingerprints as measured records.
2. **Home.** Work in `build/build_site.py` around `atlas_teaser_bits`, `atlas_home_links`, `lens_block`, `lens_beacons` and `lens_finding`. Keep generated HTML links available before scripts run. Retain the existing role allowlist, evidence links, callback registration and statement Re-perform check 66 on staging. Production and staging differ. Inspect the actual target revision before assigning check numbers.
3. **Views.** Extend the current renderer in `site.js` and the existing view state in `atlas.js`. Preserve the tour, globe, plan and list. Keep one URL writer, handle fragments before carry, and make `?plan=1`, invalid roles and same-document notes explicit regression cases. Preserve `sessionStorage` camera scope. Add an optional selected anchor. Avoid publishing ordinal-only bookmarks. Keep `site.css` tokens, the scoped figure rules in `figures.css` and measured contrast. Review `fonts/manifest.json` before adding font bytes.
4. **Evidence.** Generate Threshold from `build/flagged_figures.py`, `inputs-as-filed.csv` and `mscore-results.csv` with an independent `mscore.py` check. Keep hypothetical assumptions local. Publish the control as an optional companion to the finding. Leave research interiors intact. Retain the exact wording “Tax Associate (Co-op) at Taxwide Inc.: worked on 200+ client files.”
5. **Release.** Register checks in `build/claims.py` and the build, add deliberate failures to `build/negatives.py`, and exercise `build/audit.js` plus its falsifications. Recheck `sw.js`, generated offline manifest, file fingerprints, source links, contrast and no-script fallback. Follow the existing workflow's measurement, verification, and repeat-build sequence. Require a clean idempotent pass. The staging handoff explicitly reports stale negative-test and browser records. These prototypes do not refresh them.

## Performance decisions

Use the original HTML as the fast path. Limit the initial CPU work to positioning and hit tests. Precompute the contour field, reuse projected buffers, coalesce pointer events, cap backing pixels, pause audio when hidden, and drop fine detail only during gestures. Render the expensive layer once after settling. Keep the map, sound and excerpts off the initial route. Avoid a second always-on animation loop. Preserve the text fallback if Canvas, JavaScript, storage or audio is unavailable.

The gallery's shared fonts total about 374 KB of WOFF2. The home assets without fonts total about 37 KB gzipped. Meridian adds about 180 KB gzipped, Passage about 188 KB plus the 24 KB corpus, Threshold about 13 KB and Resonance about 37 KB. These are local estimates, excluding hosting overhead and shared shell where applicable. The first font saving is to reuse the existing production face and defer display italics. Set budgets after measuring the actual target phones.

Before launch, test a physical iPhone in Safari, including browser chrome resizing, a quick second pinch, edge scrolling, VoiceOver, larger text, the mute switch and backgrounding audio. Record cold loads, first input, p95 drag frame interval and dropped frames against staging on the same device. Require zero idle frames after settling and zero unsolicited off-origin requests. Reject any improvement that makes the role links harder to reach or causes a measurable regression in touch response.
