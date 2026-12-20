# What ran

All five studies were implemented. [The combined test](../tools/smoke.cjs) loaded browser assets directly from the static folder via intercepted HTTPS requests in headless Chromium. Its [log](smoke.log) records the five studies and one deeper selection at 1440 × 900 and 390 × 844 CSS pixels in both themes. Each phone run used touch emulation, 2× pixels and reduced motion. The desktop runs allowed camera animation. All 24 states passed the viewport-width and one-second idle animation-frame checks. The gallery opened, theme switching worked and no unsolicited external request or script error was observed.

The suite cycled the five role lists, inspected the sphere with the keyboard, followed Audit into Flagged in Hindsight, checked Back, reached the eleventh mark, carried it into Meridian and returned to the same excerpt. It also exercised search, density switching, zoom, threshold selection, play, pause and passage pairing. Separate experiment notes document more extensive checks, including 121 cut-offs × four specifications, pinch testing and concordance reconstruction.

A short instrumented Chromium diagnostic timed 40 direct redraw submissions per size. Median CPU time was 2.6 ms in the smaller layout and 4.2 ms in the larger. Synchronous contour setup was roughly 221 and 132 ms respectively. This excludes GPU presentation and browser compositing. It cannot establish a frame rate on a handset.

Production was loaded over HTTPS. Staging was rendered from the downloaded archive through intercepted static requests after the private preview required authentication. Both were inspected with the Audit lens and the Atlas plan query. An attempted exact-text Tax click in the baseline harness timed out. No baseline timing or role-switching claim rests on it. The managed Sites browser relay failed to start. The independent offline browser suite passed, and the private hosting service separately confirmed successful publication. No signed-in handset or physical speaker verification was performed. Full repository CI, production accessibility conformance and the staging falsification suite are outside the test record.

## Reproduce

The generated assets ship with the package. To refresh them, use a disposable extracted copy of the trusted snapshot, with Python 3.10+, numpy, contourpy and lxml available. Threshold and Meridian run parts of the snapshot's Python code. Keep the experiments and snapshot separate.

```sh
python3 tools/corpus.py /path/to/snapshot
python3 tools/meridian.py /path/to/snapshot
python3 tools/threshold.py /path/to/snapshot
python3 tools/resonance.py /path/to/snapshot
python3 docs/research/plates.py
node tools/smoke.cjs
```

The final command needs Node, Playwright and Chromium at /usr/bin/chromium or a CHROMIUM environment variable. Add --capture to refresh the 24 gallery PNGs. The standalone HTML notebook embeds its illustrations. Refresh its embedded copies separately if changing the study. The baseline filenames use pr for production, st for staging, i for the homepage and a for Atlas. Their numbers are CSS widths.
