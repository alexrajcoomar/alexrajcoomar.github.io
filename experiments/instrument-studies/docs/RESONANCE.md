# Resonance

[Open the score](../dist/echo/index.html) · **Adapt** as an optional instrument in the library. Keep the concordance and paired reading available without sound.

## The experiment

Numbers recur in statements. Words recur in arguments. This experiment listens for one word in seven works and lets the reader interrupt the score to check what a repetition actually means.

On the existing sphere and Atlas, proximity has a geometric history. A link between works comes from the prose or a specific rule for shared headings. Here the relation is deliberately thinner. A word appears in both texts. Anyone can examine that relationship and decide that it means very little. That opportunity to disagree suits a portfolio built around verification.

### Try it

1. Leave **evidence** selected. Press **Play score**. The AI capital voice starts almost immediately. Auditing enters just past halfway. Each work spans 24 seconds regardless of length.
2. Tap the far left of the AI capital row. Its first match dates the study edition. Tap the first crest on Auditing. The meaning has changed to audit evidence in a discussion of non-sampling risk. The tracks compress very different kinds of material.
3. Choose **Compare passages**. The score pins the current excerpt and finds the closest relative occurrence of the same word in another work. The choice is mechanical. The reader judges whether it is interesting. Browse other words with the first passage held in place.
4. Choose **Return to passage** to restore the pinned word and position. Try **risk**, then **cost**. The densest line shifts from Auditing to Tax base. Check the wording before inferring why.
5. Tap a title for the live work at the nearest preceding anchored heading, or its beginning when no such heading precedes the match. The score and passage excerpts work offline. Live originals require internet access.

The page is silent until Play. Selecting a peak pauses playback and seeks there. Left and right keys on a focused row step within that work. The inspector’s previous and next controls make even overlapping points individually accessible. Use the progress slider to seek freely and the return-to-start control for a complete reading. The selected text stays still during playback.

## A score with a denominator

The generator uses snapshot `59f35ed0b9a0ec9c6b4415c143a1d5f7d97e3ef9`. These seven selections cover finance, auditing, history, ethics and learning. Their independence from any automatic popularity ranking is a design choice. Each voice has a fixed pitch in D major pentatonic, descending by row. The assignment has no evaluative meaning.

| Work | Pitch | evidence | claim | model | risk | cost | test |
|---|---|---:|---:|---:|---:|---:|---:|
| The Delayed Test | B4 | 5 | 8 | 3 | 0 | 0 | 10 |
| The Brittle Network | A4 | 14 | 11 | 21 | 4 | 2 | 8 |
| Predictive History | F♯4 | 20 | 33 | 2 | 0 | 0 | 14 |
| The Trillion-Dollar Vintage | E4 | 64 | 8 | 9 | 11 | 25 | 1 |
| The Five Shall Paragraphs | D4 | 10 | 4 | 0 | 45 | 2 | 6 |
| The tax base nobody discloses | B3 | 2 | 5 | 23 | 4 | 29 | 4 |
| Whose Losses Count | A3 | 9 | 2 | 0 | 0 | 14 | 1 |
| **Sample total** | | **124** | **71** | **58** | **64** | **72** | **44** |

The 433 matches cover 298,517 Unicode characters across the seven extracted streams. `tools/resonance.py` calls `build/atlas.py`’s existing `_readable` filter, parses static HTML with lxml, excludes paragraph descendants of SVG, template, button and noscript elements, and keeps paragraphs with at least ten whitespace-separated tokens. It normalizes whitespace and joins retained paragraphs with single spaces. A case-insensitive whole-word search finds each occurrence. Hyphens delimit words. Plurals and other inflections can be absent.

A title in a paragraph can count. A heading or table entry outside a paragraph cannot. Quoted sources, edition details and long labels may remain. Script-generated text can be absent. Inline equations and superscripts can lose formatting. The source work takes precedence. Frequency reflects writing length, style, quotations and technical usage. Comparing the counts as a measure of intellectual emphasis would be misleading.

## Mechanics

- **Position.** For a word starting at character offset `c` in a stream of length `N`, the dot’s horizontal fraction is `c / N`. Its note begins at `24 × c / N` seconds. The selected row is gold. Other visible marks are blue-green. The comparison minimizes the absolute difference in horizontal fraction across other rows.
- **Contours.** Canvas 2D combines two Gaussian kernels at each observed position. The narrow width is the larger of 0.6% of the plot width and 2.2 CSS pixels, with a second width larger by √10. The crest uses smooth saturation of their weighted sum. Interior curves give the envelope texture. Only dots and printed counts represent individual occurrences. Narrow screens merge close peaks more readily.
- **Sound.** Web Audio synthesizes seven 1.5-second mono bell samples on the first user request, using a fundamental, two near-harmonic partials and an exponential decay. A 150 ms scheduling window follows the audio clock. The score goes quiet when the page is hidden. On browsers without usable audio the visual score and text still work.
- **Rendering.** Canvas resolution is capped at twice CSS dimensions. Selection, theme and resize redraw the static engraving. The playhead and strike lights use DOM elements. Playback ends the frame loop on pause or completion. Reduced motion removes the sweeping line and flashes, with the visible timer and slider updating in whole seconds.
- **Storage.** The four local files in `dist/echo/` total approximately 113 kB before compression, including 82 kB of generated concordance data. The shared header and fonts are additional. No audio files, servers or paid services are required. The first audio request creates roughly 2 MB of PCM samples at 48 kHz. The comparison lives only in memory.

## Integration and risks

**Moderate difficulty** for seven works. **High** for unconstrained full-text queries across the portfolio. Start with the visual concordance and paired excerpts. Make listening an explicit secondary action. A recruiter can use the existing co-op route unchanged. For a curious reader, the instrument offers a short route between two choices of language.

1. Generate after the piece wrappers and Atlas heading IDs have settled in `build/build_site.py`. Read `content/pieces.json` for titles and paths. The supplied script needs Python 3, lxml and the trusted staging source tree. From the package root, run `python tools/resonance.py /path/to/unpacked/snapshot`. That operation replaces only the package’s `dist/echo/words.js`. The downloadable page already contains its data.
2. For production, either declare and pin lxml in CI or implement a matching extractor with existing tooling and compare every emitted occurrence. Reuse the Atlas cleanup rules. Do not refresh recorded metrics or article interiors to fit the demo. A source edit may move the introductory excerpt, currently the thirteenth “evidence” match in the fourth work. Locate that example by verified text or choose the first available match before production.
3. Register the library link in the generator. Reuse the production theme switch, session conventions and accessible header. Scope the two mark colors in `site.css`, add a colophon key and measure both contrast modes. Preserve the seven non-script links. Generate a static passage list for full non-script parity.
4. Add a deterministic content check against exact source offsets, matched text, anchor existence, source URL and per-row totals. Falsify it by shifting one offset and deleting one anchor in independent test copies. Add audio lifecycle cases to `build/audit.js` for pause, tab hide, delayed resume, reduced motion and idle frames. Review offline manifest cost before caching the concordance.
5. Keep this data off the homepage. A larger release should partition by word and use a positional index plus shared text fragments. Keep the played set small enough for pitches to remain distinguishable. Test with listeners before extending the pitch vocabulary.

## Verification boundary

Chromium via Playwright loaded the static files through an intercepted local test origin without a server. The viewport sweep covered widths of 320, 390, 768, 930, 1024 and 1440 CSS pixels with no horizontal page overflow. Both themes were inspected. Small screens can scroll vertically. An emulated 390-pixel touch viewport exercised comparison, changing words and restoring the pinned match. Tests also covered keyboard stepping, the guide, play, pause, reset and a hidden playhead with reduced motion.

The script visited all 433 occurrences through the row and next controls and compared the display text and source URLs with the emitted data. The generator independently checked whole-stream totals against paragraph-level extraction. A second extraction reproduced the same bytes. All nonempty source anchors were present in both local snapshots. A complete “evidence” playback scheduled 124 Web Audio notes, ended on the audio clock and requested zero animation frames over the next measured idle second. Playback verification measured scheduled events. It did not evaluate sound quality, iOS hardware, screen-reader behavior or live URL availability. These are prototype tests. Production build checks and the suggested falsifications remain future work.
