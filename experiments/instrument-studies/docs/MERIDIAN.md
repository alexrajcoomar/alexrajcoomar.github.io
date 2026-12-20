# Meridian

[Open the map](../dist/atlas/index.html) · [Land on Flagged in Hindsight](../dist/atlas/index.html?doc=flagged-in-hindsight) · [See how the seam was chosen](RESEARCH.md#meridian--the-seam-is-a-decision)

**Adopt the shared-heading breakdown. Adapt the projection as an optional Atlas view.** The best moment is the apparent contradiction a visitor can resolve with one tap. A single mark weighs 34,062 words. The document that the old Atlas uses to link to it contains only 18,739 words. Both numbers hold.

## Try the discrepancy

1. At full extent, look for the warm ridge in the north. Compare **Words** with **Marks**. The location stays fixed while the ridge changes. One switch separates where Alex used many headings from where the Atlas places a great deal of text.
2. The opening selection, **What each agent conceded**, accounts for 6.46% of total word weight. Three gold lines lead to its owners. Focus or hover over a contribution to distinguish one line.
3. Select **Crucible 0**. Its document panel shows 18,739 measured words. Select the shared heading at the top of its ranked marks to see how three document contributions make the larger total. **Read** opens each matching source heading.
4. Use **Find** to look up “retrieval practice” and repeat with eight owners. Zoom out by pressing the magnification reading. The corner control also restores the opening selection.

| Recorded owner | Weight apportioned to this heading |
|---|---:|
| [Crucible Run 0](https://alexrajcoomar.net/crucible-run-0.html#what-each-agent-conceded) | 6,795 |
| [Crucible Run B](https://alexrajcoomar.net/crucible-run-b.html#what-each-agent-conceded) | 14,146 |
| [Crucible Run C](https://alexrajcoomar.net/crucible-run-c.html#what-each-agent-conceded) | 13,121 |
| **One merged Atlas mark** | **34,062** |

The totals are an allocation. The staging build apportions each measured document word count using the relative amounts of static text under its kept headings. It uses largest remainders for integer weights. The placement routine combines identical headings across documents. A direct word count of the visible passage can differ substantially. A pooled mark must never be added back into every owner's total. For the same reason, grouping point weights by the document whose list first displays the mark will give incorrect origin totals.

## What changes from the two baselines

The existing Atlas teaches its geometry through a guided sphere. Staging at `59f35ed` also unfolds it into a Lambert azimuthal equal-area disc. Both preserve the underlying points. Meridian keeps those directions and trades the disc's radial distortion for an explicit cut and stretching near the poles. The whole field is visible at once. The new numerical question is how density changes when every heading counts once versus when each carries its apportioned words.

The prototype starts on one checkable reading instead of replaying the guided sequence. The chart, locator, search results and owner ledger all operate on the same selection. A recruiter can check the arithmetic immediately. An interviewer can follow each contribution and question the allocation method. The full mark index rewards a longer exploration. Preserve the existing tour, list and role filters in production. This stand-alone experiment supplies a complementary reading and does not implement those systems.

## Geometry and rendering

- **Source.** The frozen `atlas.html` yields 78 documents, the author and 1,834 marks. These include 54 shared headings. The Python generator imports the snapshot’s `build/atlas.py` and runs its harvest on temporary copies. It recovers 1,981 original heading and tool records. The author adds one zero-weight position. Every pooled weight reconciles with its parts, and measured document weights and global mark weights both sum to 527,300.
- **Cut.** With longitude defined as `atan2(x,z)`, centring the projection at +51° puts 13 marks across the cut from their listed document centre. Centring it at zero splits 75. The generator tests every integer central meridian by wrapping both longitudes into the chart interval, then counting absolute differences above 180°. This choice minimizes crossings for the listed owners on this snapshot. Some documents still span the seam.
- **Relief.** The two layers use a spherical von Mises–Fisher kernel. For unit direction **u**, sum `aᵢ exp(κ(u·pᵢ − 1)) × 2κ / (1 − exp(−2κ))` over normalized positions **pᵢ**. Use `κ = 1 / radians(5)²`. For Words, `aᵢ` is the mark’s fraction of all apportioned words. For Marks it is 1/1,834. Each continuous field has mean one across the sphere. The calculator samples a one-degree grid, extracts superlevel contours and projects the resulting paths using [Equal Earth](https://proj.org/en/stable/operations/projections/eqearth.html). Sampling precedes projection so the smoothing reaches across the seam. The legend is qualitative with variable contour intervals and compressed colour at high values. The measured numbers belong to the ledger.
- **Drawing.** The generator simplifies each projected ring with a 1.15-unit tolerance on a map roughly 10,826 units wide and writes relative SVG path commands. The browser parses them into Canvas Path2D objects. A temporary raster holds the field during gestures. The renderer redraws contours at the settled zoom and keeps points and labels in screen coordinates. Gold curves indicate ownership of the selected shared heading. Their length and curvature carry no quantitative meaning.
- **Scale.** Zoom spans 1× through 14×. A moving camera interpolates log magnification. As space becomes available, section labels take the place of document labels. The selection and its owners receive priority. Each name has eight candidate placements subject to collision checks. Dense clusters still hide labels. The complete search and linked index entries are the precision controls.
- **Touch and keys.** Pinch and wheel preserve the point under the gesture while possible within camera bounds. Releasing one pointer resets the surviving pointer’s origin. An inset shows the viewport and accepts taps. With the chart focused, Enter opens Find, arrows pan, + and − change zoom, and 0 resets. Reduced motion snaps to targets. All map data is local. Only deliberate source links need internet access.

## Production path

| Decision | Difficulty | Action |
|---|---|---|
| Adopt owner arithmetic | Medium | In `build/atlas.py`, preserve each owner’s weight and URL before merging. Render the breakdown inside the existing static Atlas list, then reuse it for the active mark in `atlas.js`. |
| Adapt the map | High | Add an explicit view to the staging globe, plan and list state machine in `atlas.js`. Keep current yaw, pitch, role and list focus intact. Store the flat camera separately. Reuse the per-page `.areg` data and expose a density key in `build/build_site.py`. |
| Keep the seam test | Low | Recompute the minimizing meridian in the build and emit it alongside the contours. Choose stable tie handling and record the observed count. |
| Leave duplicate runtime data behind | Low | The gallery ships a self-contained data script. Production already renders the linked source index. Read that index, retain its no-script behaviour and load contour geometry only when requested. |

Add a check in the existing Atlas validation path that every contribution has an anchor and each pool sums correctly. In `build/negatives.py`, remove one contribution and change another owner’s slug without changing its weight. Both edits should fail. Register any additional channels with the key checks. Recheck colours against `site.css` in both faces, including compositing and control edges. Wire any new asset into the build’s fingerprinting and offline manifest. Run the normal repeat-build and runtime audit before rollout. These production changes are recommendations only.

## Reproduction and verification

The packaged files under `dist/atlas/` work without Python. To regenerate the data from a trusted copy of the supplied snapshot, run the following from the package root. The generator executes the snapshot’s Atlas module. Tested with Python 3.12.14, NumPy 2.3.5 and ContourPy 1.3.3.

```sh
OPENBLAS_NUM_THREADS=1 python tools/meridian.py /path/to/59f35ed
```

Two local runs produced identical data files. The generator intentionally checks this snapshot’s totals and central meridian. Short map labels are editorial abbreviations indexed to this ordering. Use a slug-keyed dictionary and generated totals before applying the design to a changing corpus.

- Rechecked all 1,982 distinct mark and owner destinations against the extracted snapshot. The public site can change after this review.
- Rendered dark and light views in Chromium at widths 320, 390, 1,024 and 1,440 CSS pixels. The gallery was served to the test browser by local request interception. No new public server or external asset request was necessary.
- Scripted checks at 390 × 844 with touch emulation, double pixel density and reduced motion, and at 1,440 × 900 with normal motion, covered search, no results, layer changes, keyboard zoom, owner navigation, theme, the key and deep linking. A two-pointer gesture was also exercised on the phone viewport. Both checks recorded zero requested animation frames in the one-second settled window and no browser errors. These are Chromium results. Physical iPhone, Safari, VoiceOver and sustained frame pacing remain unverified.
- Local files total roughly 552 KB, or 179 KB when individually compressed with gzip, excluding shared gallery fonts and navigation. Simplified relative contours took the relief payload from about 285 KB to 77 KB compressed. Even that should load on demand in production. At 2× the visible canvas still costs four times the device-independent pixel area. Measure memory on a real phone before raising the density cap.

The visually tempting interpretation is that nearby headings share an idea. The placement rules mostly encode origin, document size, reading order and repeated headings. The map can show the effect of those rules. It cannot establish intellectual similarity, quality or importance.
