# Where to cut the world

*Visual research for Alex Rajcoomar’s experimental portfolio*

A cartographer deciding where to split a globe has the same problem as an accountant choosing a cut-off. The records stay put. The rule changes what the reader sees. We tried 360 ways to unfold Alex’s Atlas. A small change to the map’s centre kept **62 more marks** on the same side of the cut as their home positions. That change made it into Meridian.

This notebook follows five design decisions back to their sources. Its four plates are original studies drawn from [snapshot 59f35ed](https://github.com/alexrajcoomar/alexrajcoomar.github.io/tree/59f35ed0b9a0ec9c6b4415c143a1d5f7d97e3ef9). They show ways to reason about the designs. For the actual interfaces see the gallery and its captures.

## Sphere · What stays fixed?

In the Met’s photographs of [‘Umar ibn Yusuf’s astrolabe, 1291](https://www.metmuseum.org/art/collection/search/444408), follow the perimeter with your eye. Fine engraved divisions survive around the outside of a heavier openwork layer. Turn to the reverse view and an unmistakable straight edge rises over a field of curves. Three quite different jobs are legible in one material because each has its own weight.

The [International Slide Rule Museum’s circular gallery](https://www.sliderulemuseum.com/Circular.shtml) has a stranger example. Look for the Amphenol RF slide rule, especially the [detached transparent cursor](https://www.sliderulemuseum.com/Circular/Amphenol_CircularSlideRule_RF_SmithChartCursor.jpg). The cursor carries its own scales. A reader can change the question without changing what lies beneath it.

![Three orthographic studies of the catalogue, the twelve Audit selections and the twenty-two marks listed under Flagged in Hindsight.](research/register.svg)

*The first two views use identical coordinates, centred on Flagged in Hindsight. Hollow circles are on the far side. The last enlarges one cluster. The ring identifies “The specification used, and its one weakness”.*

**Transfer.** Treat the hiring role like that movable cursor. On entering Audit, give the 12 selected works a second visual weight and preserve the other positions as a reference. Keep a plain-language route to the journal case, which Alex’s role list puts first. A recruiter should never have to rotate a sphere to find it. This plate deliberately centres a different Audit piece so its evidence can be followed through the next studies.

[Bartosz Ciechanowski’s GPS](https://ciechanow.ski/gps/) illustration makes a second point. A few strong nodes register against much finer orbital lines. His [Gears](https://ciechanow.ski/gears/) essay explicitly offers both local and global pause. For Alex, go further and let the object settle. A moving reticle implies fresh information. A stable portfolio has nothing new to report while the reader is away.

## Meridian · The seam is a decision

[Jason Davies’ Waterman butterfly map](https://www.jasondavies.com/maps/waterman-butterfly/) uses a 20°W central meridian to reduce interruptions through land. In his [projection collection](https://www.jasondavies.com/maps/), compare that almost winged silhouette with the paired Mollweide hemispheres. An ocean, a land mass, or a reading path can be the thing worth keeping whole. The mapmaker gets to choose.

For Meridian we kept a continuous outline. [Equal Earth](https://proj.org/en/stable/operations/projections/eqearth.html), designed by Bojan Šavrič, Tom Patterson and Bernhard Jenny, preserves area and allows a change in central longitude. Staging’s Lambert disc concentrates the projection problem at the antipode. Equal Earth moves it to an edge. This creates a tractable design question. Where should that edge go?

![Equal Earth projections at zero and 51 degrees. Gold points cross the cut relative to their listed group. The line below counts crossings by central meridian.](research/seam.svg)

*Gold identifies cut crossings. The horizontal axis below is the map centre in degrees, with the seam half a turn away. The vertical axis counts affected marks. Each of the 360 samples uses the same 1,834 positions.*

For each candidate centre from −180° to +179°, calculate each longitude as atan2(x, z). Subtract the candidate and wrap the result to [−180°, 180°). Count a crossing when a mark differs by more than 180° from the centre of its listed Atlas group. In that case the shorter longitudinal path passes through the cut. This measures one source of separation. It cannot tell us how much easier readers will find the page.

| What gets counted | Centre 0° | Centre +51° |
|:---|---:|---:|
| Marks against their listed group | 75 | 13 |
| Single-owner marks only | 64 | 10 |
| Every mark and owner pair | 96 | 26 |
| Apportioned words on affected marks | 16,326 | 4,738 |
| Groups with at least one crossing | 10 | 7 |

**A decision worth challenging.** There are 54 shared marks. Counting every owner separately gives 1,982 pairs. All three mark-based counts reach their unique integer minimum at +51°. Minimise apportioned words instead and −123° wins with 3,691. Minimise the number of groups affected and four centres tie at four groups. We chose the first objective because a reader navigating headings needs to find each one, including a heading with no apportioned words. The angles are coordinates in Alex’s model, unrelated to terrestrial longitude.

**One guard against a misleading map.** Shared headings pool word weights into one position. Summing plotted weights under the independent groups gives 279,331, while summing their original document totals gives 279,616. Both methods foot to 527,300 across all origins. Use document totals for Alex’s statement, and mark weights for the surface. A page can agree to the last word and still misstate the composition.

**Next iteration.** Keep this centre fixed across visits. Recompute the sweep at build time and report changes for review before moving a familiar landmark. For text, [Mapbox’s placement guide](https://docs.mapbox.com/help/dive-deeper/optimize-map-label-placement/) offers an inexpensive discipline. Try the last successful label position first on zoom, then a short ordered set of alternatives. Reserve the selected title’s space first. Count how often labels jump during one slow pinch.

## Passage · What survives a journey?

The [Eames Office stills for Powers of Ten](https://www.eamesoffice.com/the-work/powers-of-ten/) show a hand framed at one metre and the Chicago shoreline at ten thousand metres. The quantity is written twice, in ordinary units and as a power. A small square indicates a scale inside the current one. The viewer can recover the relationship after looking away.

The [New York Public Library’s public-domain visualisation](https://github.com/nypl-publicdomain/pd-visualization) by Brian Foo offers a production lesson. Its [magnified mosaic](https://raw.githubusercontent.com/nypl-publicdomain/pd-visualization/master/img/pd_banner_magnified.png) keeps a thumbnail in context as it becomes recognizable. The archived project’s build scripts prepare image sheets, metadata, labels and coordinates. That division of labour fits Alex’s static build. Prepare identity and positions once. Spend the interaction budget on movement and selection.

**Transfer.** The useful continuity test for Passage is the return journey. Select *Flagged in Hindsight*, locate its fourteenth listed mark, open the [source section](https://alexrajcoomar.net/flagged-in-hindsight.html#the-specification-used-and-its-one-weakness), then return. Can the reader still identify the essay, the chosen heading and its neighbours? Repeat with motion disabled. If the transition carried the only clue, the design failed.

For a future integration, use the slug and fragment as identity. “14 of 22” is an orientation aid for this snapshot. A new heading can change the ordinal. On a phone keep the current title above the thumb and let a lower control move the selection. Avoid storing screen coordinates across rotation.

## Threshold · A useful disagreement

In [Bret Victor’s Explorable Explanations](https://worrydream.com/ExplorableExplanations/), the park-funding example puts changeable quantities in the argument. A reader can ask a question without rebuilding the author’s spreadsheet. The filter example sets a schematic beside a response, letting the eye connect a cause to its consequence. The important step for Alex is deciding which quantity a visitor has permission to change.

![Sino-Forest scores for four treatments on a shared number line. Two are between the cut-offs, two are above both.](research/decision.svg)

*Each row uses a common linear scale. A score strictly to the right of a gold line flags at that cut-off. The middle rows use working-capital accruals, first excluding then including timber depletion. Figures are rounded for display.*

Hold cash-flow accruals fixed. The recorded −1.948229… sits between −2.22 and −1.78, so changing the cut-off reverses the classification. Now keep −1.78 fixed and change how the figures enter the calculation. Two of the four readings flag. This is a sensitivity exercise on a single case. The fraction of readings that flag has no interpretation as a probability of fraud.

**A particularly good interview question.** Set the cut-off to −1.95. Why can a displayed −1.95 raise a flag? The underlying score is slightly higher. Offer the precise score and the strict inequality within reach of the dial. Premature rounding would reverse this answer.

[PCAOB AS 1215, paragraphs .06A and .08](https://pcaobus.org/oversight/standards/auditing-standards/details/AS1215) describes documentation for an experienced reviewer and the handling of inconsistent evidence. Borrow that review habit as a design analogy. Preserve the recorded result, show the visitor’s assumption separately, and keep a route back to the filed inputs and the [study’s limitations](https://alexrajcoomar.net/flagged-in-hindsight.html#the-specification-used-and-its-one-weakness). This US standard supplies an analogy for reviewability, with no claim of professional compliance or authority over the Canadian case.

## Resonance · What counts as hearing a word?

[NASA’s Hubble sonification notes](https://science.nasa.gov/mission/hubble/multimedia/sonifications/) explain why M87 scans across three wavelength bands while RS Puppis uses a shrinking circle. The geometry sets the reading order. [Dear Data](https://www.dear-data.com/theproject), by Giorgia Lupi and Stefanie Posavec, supplies a complementary idea. The postcard fronts hold abundance. Their handwritten reverse sides teach the recipient how to decode it.

For a paragraph, reading order is already available. Give each document a voice, keep the mapping visible, and let the visitor stop on the original phrase. In silence, spacing should convey the same clustering.

![Evidence in seven extracts. The first of ten matches in the auditing piece appears over halfway through the retained paragraph text.](research/evidence.svg)

*One stroke per whole-word match, case-insensitive. Positions are character offsets within each work’s retained paragraphs divided by its extracted length. Overlapping strokes can coincide. Counts at right include them all.*

**Listen for the late entry.** In *The Five Shall Paragraphs* the first of ten matches for “evidence” occurs about 54% of the way through the extraction. In *The Trillion-Dollar Vintage* a match occurs almost immediately. The first uses the phrase “audit evidence” in a discussion of sampling. The second dates an edition. The same word is doing different work. The reward is the difference you can read after hearing a pattern.

[Matt Daniels’ vocabulary study for The Pudding](https://pudding.cool/2017/02/vocabulary/) restricts its main comparison to 35,000 lyrics per artist and changes the denominator for a smaller group. This is an important restraint for Resonance. Seven unequal text extracts can support a concordance. A ranking by raw mentions would confound length, wording and format. The extraction keeps paragraphs of at least ten whitespace-separated words after filtering page furniture. Headings, tables and shorter paragraphs can contain additional matches.

## Directions left on the drawing board

**The folded Atlas.** Print a Waterman-style net on one sheet for interviews, with a single route across its folds. A delightful physical object, but too many seams for a first mobile screen. Revisit only if Alex wants a handout.

**Portraits of absence.** In [Nadieh Bremer’s Olympic Feathers](https://www.visualcinnamon.com/portfolio/olympic-feathers/), gaps between coloured sectors give each discipline a recognizable silhouette. Try a small diagram for one analytical claim where an absent source and an unrun check have different shapes. A blank sector alone could too easily imply a failure. Require a visible status label and a working link to the record.

**The entire web of references.** [Chris Harrison and Christoph Römhild’s arc diagram](https://www.chrisharrison.net/index.php/Visualizations/BibleViz) lets thousands of links merge into a striking field above a fine bar chart. In Alex’s portfolio, one citation needs to be traceable in both directions. Keep the field for an optional overview. Show a selected work’s actual links separately and distinguish a prose link from a shared heading or repeated word.

**A cinematic preface.** The [Art of the Title contact sheet for The Andromeda Strain](https://www.artofthetitle.com/title/the-andromeda-strain/) cuts between oversized letters, maps and small procedural text. Borrow the change of typographic scale for the instant a check opens. Skip the timed preface. A recruiter’s first 30 seconds should include a decision they can make.

## Field notes and reproduction

Research used the linked collection records, published stills, diagrams, illustrated pages, specifications and source documentation. The NASA mapping observations come from its written descriptions. The NYPL project is archived. These are visual and technical readings, with no claim to have operated every reference, tested its performance or observed visitors.

The internal anchors were the snapshot’s *System Architecture and Creative Brief*, *Staging Handoff*, *Staging Review*, *Atlas Concepts*, the rendered Atlas data and the source calculations. Historical figures in earlier briefs describe different revisions. All counts here refer to the supplied experimental snapshot or the stated extracts from it.

Run `python3 docs/research/plates.py` from the unzipped package to repeat the sweep and regenerate the four SVG plates from its bundled datasets. The script uses only the Python standard library. No reference artwork, audio or remote font is embedded in these plates.
