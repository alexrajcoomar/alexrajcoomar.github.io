> **Paused after merging main at 81a692c.** Start with [RESUME.md](RESUME.md) for the current status and commands. Earlier base and test instructions below are historical.

# PR 76 recovery log

Start in the existing alexrajcoomar.github.io checkout on `claude/freeze-polish`.
Read HANDOFF.md for the original request. This file supersedes its status.
Only push normally to this draft branch. No force push, main writes, deployment,
merge of the PR, changes to build/atlas.py or atlas.js placement, new factual
or numeric edits, or gendered pronouns for Alex. Leave item 16 pending Alex.
Leave admin.html protected by check 33 (old six-piece wording and four script dashes).

## Implementation checkpoint

- Original before state 4b39bbc. Claude's handoff d946158. Merged the updated
  PR base codex/freeze-rehearsal at 75df4a1 into this branch as a2c470a.
  Resolved generated-file conflicts by regenerating, retaining the base's
  research shelf and hiring checks. Merged build passed, including 72/72 records.
- 361972e is the code to test. Item 20 moves the end of the tail label to
  (688,256). Chromium measured its right edge at 688.18 and top at 249.13,
  below the previous annotation's bottom at 233.72 in a 720-wide viewBox.
  Item 21 uses page theme inks for the Hype Cycle, MM I pie and Transformers
  labels. The Study System floor loop already had white text. The black text
  was in the interactive bars below it. Added fallback fills for labels and
  amounts without explicit colors. shot.js accepts PW_CHROMIUM.
- Check 23 checks inline script prose with emdash.script_dashes and has new
  dash-entity-in-piece and dash-in-script-text cases. Updated the claims register.
  Dry run found 0 conversions. Only admin had script hits. Build passed 72/72.
- Remeasured with node build/measure.js. Only the randomized Study System
  word count fluctuated (14,137 and 14,145 on two runs). Kept the previous
  14,072 measurement for unchanged words, retaining the CSS fingerprint.
  Listed totals remain 514,544 words, 213 figures and 864 tables.

## Resume verification

Python 3, Node, Playwright and /usr/bin/chromium are installed on this machine.
Set `export PW_CHROMIUM=/usr/bin/chromium`. Run from the repo root.
Check git status and current processes first to avoid concurrent record writes.
Cloud scratch logs under /workspace may disappear in another session.

1. Started `python3 -u build/negatives.py --jobs 3` (114 cases, code 6239f100a392,
   /workspace/neg.log). It writes content/negatives.json only at the end.
   If interrupted, check `python3 build/negatives.py --stale` and rerun if needed.
2. Started `node build/audit.js --all` (/workspace/audit.log). Check all pages,
   offline caching, seven rows and zero framesAfter and framesAtTop on index.
   Run supplemental light/dark checks at 320, 390 and 1280. Capture both
   screenshot sets in this directory. Baseline served from git archive 4b39bbc
   at /workspace/before-site on port 8766. Current tree on port 8765.
3. Run `node build/audit.js --falsify` after negatives.py finishes, since both
   write the same file. Run `python3 build/claims.py --record-run 1` once.
   Build twice with `python3 build/build_site.py`. Confirm rewrote: nothing,
   current claims and no missed cases. Commit records and evidence. Push to
   claude/freeze-polish and update the existing PR description with a
   ## CODEX REPORT section. No publication. Save cloud setup instructions.

## Browser and cloud checkpoint

- Pushed 428bfd0 with the initial log. Cloud onboarding draft saved start_skill
  only, with local startup, Chromium and checks. No new installation, secrets,
  network changes or publication. For the environment to persist, review and
  save in settings and publish. This is independent of merging PR 76.
- Screen capture jobs in jobs.json cover 28 crops per theme and width,
  including both Study System charts. The seed in shot.js only makes the drill
  amounts comparable for those screenshots. Run from the repo root, with
  PW_CHROMIUM exported. Serve a fresh git archive of 4b39bbc at 8766 and
  the tested site at 8765, using python3 -m http.server PORT --bind 127.0.0.1
  in each directory. The archive is a disposable file export, no Git worktree.
  Capture with these commands. On the first run output is being staged under
  /workspace/shots/{before,after} before copying back. Inspect for FAIL lines,
  empty or hidden targets and missing pairs. Scratch scripts jobs.py and
  probe.js were used to choose selectors. The committed jobs are authoritative.

      D=.github/pr/freeze-polish
      PORT=8766 node "$D/shot.js" "$D/jobs.json" "$D/before"
      PORT=8765 node "$D/shot.js" "$D/jobs.json" "$D/after"

- Supplemental theme runs use an unmodified git archive of 361972e in
  /workspace/theme-site. Set PW_MODULE to the absolute path of theme-browser.js
  here. Run AUDIT_THEME=light node build/audit.js --all and repeat with dark
  in that export. Save content/audit.json separately after each. The adapter
  supplies Chromium color preference and the site's theme choice, plus a fresh
  390-wide phone visit on each 320 check. Native 1280 and 320 checks remain.
  Scratch output /workspace/audit-{light,dark}.{log,json}, themes.status.
  Use the normal Playwright module for the canonical repo audit and falsification.
- /workspace/{merge,merged-build,measure,dash,build,preflight}.log are local
  setup/build logs. site.log and before.log are loopback server logs. pr.md
  holds the original PR text. No tests have been marked passed from a PID.

## Resumed from 4448574

Used /usr/bin/chromium with Playwright. The old process records did not
survive the move. At 4448574, --stale reported 6239f100a392 and both new
check 23 cases missing. Restarted all 114 cases in the original checkout
(log /workspace/work/neg.log). The emdash dry run was clean. A full native
audit measured all 85 pages, zero external requests, idle frames, errors
or 320px overflow. Offline held 192 files before and after. The seven rows
all faced correctly, but both widths recorded four frames at the top.
This failed the descent claim. The original audit is in the scratch file
/workspace/work/audit-initial.json. Discard the earlier partial runtime
falsification because site.js changed.

The fix is confined to the home globe in site.js. Its exact spring now
uses elapsed time across dropped frames. Drag inertia retains its cap.
The damping rate allows the longest turn to finish before the unchanged
700ms check. No change to the atlas, the seven rows or the audit bounds.
Use a separate worktree for the revised site while the build cases finish.
Only site.js and generated assets change, so the build case digest stays
the same. Repeat the native audit, both theme audits and runtime falsification
on the rebuilt checkpoint. Merge only the build section of negatives.json
from the original suite after its successful completion. Then run the claims
record and both builds as above. The old screenshots are being replaced
using the 28 committed jobs per viewport and theme.

The rebuild passed, including all 72 invariance records. Export TZ=UTC
for builds to match the CI date. The only HTML changes from the timing
fix were 37 site.js cache keys. Start from this commit for the browser
checks. Local logs under /workspace/work use native-final, dark-final,
light-final and falsify-final with .log and .status extensions.

## Screenshot checkpoint on 9a176de

The timing fix was pushed as 9a176de. 4448574 and 9a176de have identical
build checks and page prose. Native browser checks and both theme passes
are running on 9a176de. The original suite is still running on 4448574.
The prior runtime falsification on the old animation was stopped. Run
`node build/audit.js --falsify` on 9a176de for its replacement. If resuming
from GitHub, check both --stale commands and repeat unrecorded tests.

The 168 after crops captured on 4448574 were checked for missing images.
Recaptured the home views on 9a176de. The original 1280 crop for the
Brittle Network mode missed the text, so jobs.json now targets the lab
heading directly. Added end views for both Not Significant charts on both
phone widths. Both changes apply to baseline and after. Each side now
has 176 images. The final Controls screenshots need refreshing after the
register is rebuilt. Use the same commands with the revised jobs.json.
No reader.html or build/reader_build.py remains, and git grep found no
reader references in HTML or build Python. Historical ledger notes remain.

## Paired baseline and check 23

1b69fbb pushed the after set. The baseline export at 4b39bbc completed
all 176 captures too. [Comparisons](COMPARISONS.md) links all 352 PNGs.
Each image decoded and passed dimension and nonblank checks. Spot checks
included the phone scroll positions, desktop mode label, heading and memo,
Hype Cycle, dark chart labels and source lines. This Chromium setup draws
the circled digits in the Hype Cycle as fallback boxes in both versions.
The tail text fits and clears the annotation above it.

Observed all four check 23 cases caught, including these new diagnostic
lines from the build suite on 4448574. The suite writes its record only
after all 114 builds.
- 23-dash-entity-in-piece flagged one prose dash in positive-vs-normative.html.
- 23-dash-in-script-text flagged one script text segment in the same test file.

## Native audit checkpoint

The full native audit at 9a176de passed on the repaired home animation.
85 of 85 pages measured, zero page errors, external requests, idle frames
and 320px overflow. Seven rows aimed and faced on both wide and phone,
with framesAfter and framesAtTop both zero. All 192 files cached before
and after, changed page refreshed, editor fresh and never stored.
The audit record is saved in content/audit.json. No --record-run yet.
Before starting a fresh run from GitHub, check both --stale commands.
Complete the 114 build cases, theme audits and runtime cases before
recording the run once and generating the final register. Run the build
twice and recapture i13-controls in both themes at all widths.

## Base changed to main after PR 74 merged

This supersedes the earlier base and test instructions. Alex requested
a normal merge of the latest origin/main, retargeting PR 76 to main and
a complete new test run. Do not push to main or merge PR 76. The site
tree at the squash of PR 74 (6152fbc) is byte-identical to 75df4a1.
The subsequent CI commit 56abccb only touched generated results. Its
three updated exhibit measurements match the draft exactly. Kept the
polished sources and reader removal, incorporated the new audit history
entry and regenerated outputs. Both build/atlas.py and the entire atlas.js
are unchanged in the timing patch (4448574 to 9a176de) and against main.
The earlier in-progress tests were superseded. Only results from the new
merge count for final verification. Use TZ=UTC and PW_CHROMIUM=/usr/bin/chromium.
Run both builds, the emdash dry run, negatives.py --all --jobs 3, the full
native audit, both theme audits and the runtime cases on the merge. Record
the run once, rebuild twice and refresh the Controls screenshots. Keep the
original screenshot baseline at 4b39bbc. Local logs are in /workspace/work/merged.

The conflict-resolution build passed 72/72. node build/measure.js opened
25 of 72 documents, updated only content/fingerprints.json and left the
metrics unchanged. The measure_plan.py estimate was 48 because its list
of ignored generated blocks differs from the one in measure.js. The
listed totals remain 514,544 words, 213 figures and 864 tables.
