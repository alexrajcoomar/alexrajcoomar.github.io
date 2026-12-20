# Threshold

[Open the instrument](../dist/proof/index.html) · [Download the 19 source lines](../dist/proof/sino-forest-2010.csv)

**Adopt the control test and adapt the dial.** The revealing mistake is small enough to leave both screening decisions unchanged. A reviewer who checks only the flags would sign off on the wrong calculation. Let a visitor discover that in under a minute.

## What to try

1. With reading A selected, switch from −1.78 to −2.22. The pointer moves, the four observations stay put and A changes from no flag to flag. The strict rule is **M > cut-off**.
2. Return to −1.78. Select B and C. Including timber depletion in working-capital accruals moves the score by about 0.61 points. The reported accounts are identical.
3. Select A and set the slider to −1.95. The row says −1.95, yet the result flags. The dial reveals extra digits at a rounding collision. A score of −1.948229… exceeds −1.95.
4. Follow **Trace the calculation** and select **TATA**. The exact numerator uses income from continuing operations less cash from operations. Select another term for its arithmetic and the filed line items.
5. Under **Catch the wrong line**, choose net income. The score becomes −1.938836 in the isolated test. Both published decisions survive. Choose continuing income to restore agreement with the study. Neither trial changes the dial.

A recruiter can stop after the first switch. An interviewer can ask which treatment should have been specified before seeing the result. A curious reader can work through all eight terms, download the extract and open the study’s limitations.

## Why this belongs here

The [study’s fifth section](https://alexrajcoomar.net/flagged-in-hindsight.html#the-specification-used-and-its-one-weakness) already contains an interactive case bench, a static specification comparison and detailed source notes. Staging brings the main score and both flags up to the role panel. Threshold gives that evidence a new use. It lets a visitor separate three things that are easy to confuse in a conversation about screening.

| The visitor changes | What remains fixed | What this demonstrates |
|---|---|---|
| The cut-off | All four scores | The policy determines the flag. |
| The accounting treatment | The FY2010 release and its comparative column | A defensible choice of definition can change the result. |
| One input line in a separate control test | The recorded model and reference score | A plausible error can pass a weaker check. |

The semicircle borrows a precision comparator’s fixed scale and moving index. The hatched region shows which values flag. The blue mark identifies a selected observation. The gold hand is the reader’s choice. Letters and written outcomes duplicate the geometry, including on a monochrome display. The list is better for close numerical comparisons. Keep it visible next to the dial.

## Calculation record

Sino-Forest, FY2010 versus FY2009. Canadian GAAP, US$ thousands, as reproduced in the study from the results release dated 15 March 2011. These are historical statements as filed. The calculations below reproduce the study and do not independently validate the original filings.

| Reading | Accruals / assets | Asset quality index | M-score | Above −1.78 | Above −2.22 |
|---|---:|---:|---:|---|---|
| A · Cash-flow accruals | −0.079623 | 1.064003 | −1.948229 | No | Yes |
| B · Working capital, depletion excluded | 0.013148 | 1.064003 | −1.514156 | Yes | Yes |
| C · Working capital, depletion included | −0.117149 | 1.064003 | −2.123814 | No | Yes |
| D · Timber treated as a hard asset | −0.079623 | 2.464001 | −1.382630 | Yes | Yes |

The intercept is −4.84. Each of the eight rows adds the raw weighted ratio. The bars show signed contributions relative to zero. The original article also contains a separate chart of movements relative to a neutral company. Its baseline differs, so readers should expect different bars.

For A and D the accruals term uses (383,924 − 840,085) ÷ 5,729,033. For B and C it uses changes in current assets, cash and current liabilities adjusted for current debt and taxes payable, less depreciation, divided by total assets. C also deducts 746,474 of timber depletion. This is separate from changing the depreciation-rate index in the auxiliary run of `mscore.py`. D alone counts timber alongside capital assets in the asset quality index. Current assets already include short-term deposits.

The paper’s coefficients come from three agreeing secondary reproductions. The study did not obtain the 1999 original. A flag warrants investigation. No single result establishes fraud, and four treatments of one filing supply no sample for estimating accuracy or probability. All cut-offs except the two presets are hypothetical. The control test intentionally uses a wrong input and remains separate from all recorded readings.

## Engineering and evidence

- [Data generator](../tools/threshold.py) reads the [snapshot’s figure code](https://github.com/alexrajcoomar/alexrajcoomar.github.io/blob/59f35ed0b9a0ec9c6b4415c143a1d5f7d97e3ef9/build/flagged_figures.py), the FY2010 subset of `inputs-as-filed.csv` and the [recorded results](https://github.com/alexrajcoomar/alexrajcoomar.github.io/blob/59f35ed0b9a0ec9c6b4415c143a1d5f7d97e3ef9/mscore-results.csv). It checks the source keys, six-decimal baseline, flags, four-decimal study scores and the deliberately weak two-flag check. Run `python3 tools/threshold.py /path/to/extracted-snapshot` from the package root using the trusted, unmodified snapshot. Generated files are already included.
- [Browser model](../dist/proof/threshold.js) recomputes all four sets of eight ratios and totals from [the generated extract](../dist/proof/filing.js). A difference of at least 10⁻¹⁰ from the Python reference suppresses the instrument and exposes an error. This catches implementation drift. Both implementations share inputs and weights, so an upstream mistake common to both can survive.
- The SVG maps M linearly through angle θ = π(M + 1.20) / 1.20. The domain −2.40 to −1.20 brackets all readings and both cut-offs. It only applies to this case. Dragging inverts the angle with atan2 and quantizes the cut-off to 0.01. A native range control duplicates the gesture. Only user input redraws the hand and classification. No animation loop, runtime network data or GPU context is needed.
- The local experiment weighs about 38 KB uncompressed including the downloadable CSV, excluding shared navigation and fonts. Most dial ticks share a few path nodes. Pointer capture caches the geometry for a drag and skips repeated values. Narrow layouts move focus to the selected term’s arithmetic and include a return link. No-script readers get the four readings and source links.

## Verification and revisions

Chromium ran against locally intercepted static files. At 390 × 844 the first layout cut off the last comparison row. Tightening the introduction and control spacing brought all four readings into view. An early pointer crossed scale text. It now breaks at the numbered ring. The original two-decimal readout hid a genuine rounding edge, so the dial now reveals precision when the values appear to coincide.

- Rendered both themes at widths 320, 390, 415, 768, 992, 1280 and 1440. A separate width sweep from 320 to 1920 checked horizontal overflow in 14 layouts.
- Exercised all 121 slider values for each selected treatment. Checked all four displayed classifications at each step and opened all 32 term views. Tested touch selection, pointer drag, keyboard arrows, Home and End, source focus and both control-test answers.
- Replaced the continuing-income value with net income in an intercepted copy. The consistency check hid the affected results and displayed the warning. Regeneration produced byte-identical data and CSV.
- No off-origin runtime requests or page errors in the interaction test. Zero animation frames requested during a settled second. Physical iPhone Safari, assistive technology, production performance budgets and the portfolio’s full CI suite remain unverified.

## Integration path

**Moderate effort.** Keep the study intact. First add a small optional link next to the relevant `lens_finding()` in `build/build_site.py`. Preserve its `sino_forest_row()` source, existing claim trace and the allowlist in `lens_finding_numbers()`. A separate static instrument can host the control test and dial without loading either on the homepage. Give the route a return link to the originating lens.

Use `build/flagged_figures.py` as the one specification source. Emit the four readings, ratios, coefficients and source labels during the existing deterministic build. Keep `mscore.py` and `mscore-results.csv` as the baseline cross-check. Add a server-rendered comparison table before enhancing it. Register the new visual scope in `figures.css`, map both themes to production tokens and check contrast. Keep assumptions out of the recorded evidence, session carry and audit records.

Before adoption, add a named check to `build/claims.py` and the existing build checks. Falsify it in `build/negatives.py` by substituting net income, rounding before classification or accidentally adding short-term deposits twice. Confirm that the build refuses each wrong result. Run the established audit, runtime falsifications and repeated-build test. If mobile testing shows the dial obstructs scrolling, retain the slider and replace the SVG with the research notebook’s linear comparison. The wrong-line exercise should survive either choice.
