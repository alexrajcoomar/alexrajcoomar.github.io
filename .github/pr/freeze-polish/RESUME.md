# Resume PR 76 after the main merge

## Latest progress (read before the rest)

- On 81a692c, `negatives.py --all --jobs 3` caught 113 of 114. The miss was
  `38-review-card-prints-another-piece-s-count`: its anchor still named the
  pre-d946158 `measures` line in `priority_card`, so the falsification was
  never applied ([log](runs/81a692c-negatives.log)). The em dash dry run
  found 0 files.
- Commit 7227a7d updates only that anchor in build/negatives.py, keeping the
  same falsification. On 7227a7d the single case was caught (check 38).
- **Superseded by [the final report](#final-report-full-suite-passed) at the end of this file.**
  Earlier note: the exact commit to test became `7227a7d`, not 81a692c, because
  negatives.py is part of the build code digest. Use the commands below
  with `sha=$(git rev-parse 7227a7d)`. Later commits under
  .github/pr/ do not change the site.
- Results of the fresh suite on 7227a7d are added under `runs/` as each
  stage finishes.
- Stage 1 done: on 7227a7d `negatives.py --all --jobs 3` caught **114 of 114**
  ([log](runs/7227a7d-negatives.log), [record](runs/7227a7d-negatives-build.json)).
  A resumed session can restore that record into content/negatives.json of a
  clean 7227a7d checkout instead of rerunning, after confirming `--stale` says
  `"stale": false`. Next: native audit, theme audits, runtime falsifications.
- Stage 2 done: native `audit.js --all` on 7227a7d measured 85 of 85 pages;
  page_ok held on all 393 applicable records, offline_ok held (192/192, refreshed,
  editor not stored), descent 7/7 faced with framesAfter 0 and framesAtTop 0 at
  both sizes ([log](runs/7227a7d-native.log), [record](runs/7227a7d-audit-native.json)).
  The browser here was Chromium 158.0.8127.88 (Playwright's headless shell).
  The theme audits ran in parallel with it; the machine was idle otherwise
  (load average under 1, since the audit waits on timers).

This is the current handoff. [PROGRESS.md](PROGRESS.md) is the historical log.
[HANDOFF.md](HANDOFF.md) describes the original task. The earlier rehearsal
base and instructions to merge into PR 74 are obsolete.

## Where to resume

- Keep [PR 76](https://github.com/alexrajcoomar/alexrajcoomar.github.io/pull/76)
  open as a draft from `claude/freeze-polish` into `main`. Its title is now
  “Freeze polish after #74”. Only push normally to the draft branch.
  No rebase, force push, direct main push, PR merge or deployment.
- The exact merge for the requested tests is
  **`81a692c3c60b9b1ca5736f89f91288d16010aa76`**. Its first parent is
  `d0a683f102d8e44170e8d71e0238ddcdbe0bcbd6`. Its second parent is
  `56abccbe5750a5159408790e9b24ffa641ec4628`, the latest origin/main at
  the checkpoint. Later handoff files do not change the site.
- Alex requested a pause at this checkpoint. There are no live tests to wait
  for. The merged commit still needs a fresh full suite. The browser launch
  on the merge was stopped at the requested pause, before saving a result.
  Do not treat existing content/audit.json or content/negatives.json as a new run.
- Preserve facts and numbers, use Alex's name or neutral wording, and leave
  item 16 (The Delayed Test) for Alex. Check 33 protects admin.html, including
  its old “first six” wording and four script dashes. Do not edit build/atlas.py
  or the placement code in atlas.js. SVG text and tooltip attributes are
  outside the prose check. Ordinary teaching language is intentional.

## Passed on 81a692c

Two consecutive UTC runs of `python3 build/build_site.py` both exited
successfully and printed `rewrote: nothing, pages already current`.
Both passed invariance 72/72. Their logs were byte-identical, and
`git diff --exit-code` confirmed the clean tree. The em dash dry run
found zero conversions. See [the checkpoint output](MERGE-CHECKS.txt).
These results cover the builds and dry run only. The full verification
below remains pending.

## What changed

The original draft at d946158 covered the wording, singular counts, seven
featured items, figure labels and removed reader. The updated rehearsal was
merged at a2c470a. Commit 361972e repositioned the Hype Cycle label, fixed
dark chart text in Hype Cycle, Study System, the AFM 274 pie and Transformers,
and extended check 23 with entity and script test cases. The capture tools
were added by 4448574. A full audit there showed four late frames at the top
on both phone and desktop. Commit 9a176de adjusted the home globe in site.js,
using elapsed time for the exact spring and retaining the drag cap. It kept
the seven rows and the 700 ms test. The audit checked in at d0a683f measured
85 pages, 7/7 matches and no extra frames, no external requests, idle frames,
page errors or overflow, and 192/192 offline files before and after.

[176 screenshot pairs](COMPARISONS.md) cover both themes at 320, 390 and
1280. The baseline is 4b39bbc. After captures are from 4448574 with the
home and additional views from 9a176de. The before and after sets were
pushed at 1b69fbb and a4231b1. Each PNG was decoded, dimension checked and
checked for nonblank content. The two narrow Not Significant charts include
right-edge crops. The capture browser showed fallback boxes for the circled
Hype Cycle digits in both versions. The corrected tail label fits.

PR 74 was squash-merged as 6152fbc. Its Git tree is identical to 75df4a1,
already included in the draft. CI commit 56abccb changed generated files.
The merge had 51 conflicted paths. Kept the polished sources, ledger and
reader deletion, carried over main's new audit-history entry, verified the
three revised exhibit metrics match main and rebuilt. The measurement run
opened 25 of 72 documents and changed fingerprints only. Listed totals
remain 69 pieces, 514,544 words, 213 figures and 864 tables. No links to
reader.html remain in HTML or build Python. Historical ledger notes remain.

The globe fix and both merge comparisons have identical Git blobs for
**all** of atlas.js (`bbc1309307150418cbaf926b198d8edbe564f48f`) and
build/atlas.py (`f88f733643c6da2837bd0bdf54b80421939501db`). Recheck with
`git diff --exit-code 4448574 9a176de -- build/atlas.py atlas.js` and
`git diff --exit-code 56abccb 81a692c -- build/atlas.py atlas.js`.

## What the earlier runs do and do not prove

On the superseded pre-merge tree 66 build cases had printed “caught”,
including both new check 23 cases. Ten runtime mutations had logged before
the old runs were stopped. Neither completed. The older dark run finished
all 85 phone visits, but its raw records failed the first-visit theme
check on atlas.html and controls.html (zero pressed buttons, no initial
pulse). The earlier native run passed. Recheck on the merge, preferably
without other CPU-heavy jobs. An audit exit code alone is insufficient.
No full light run was completed. No claims run has been appended for
this work. Do not combine the old partial outputs with new records.

## Fresh verification on the exact merge

Use a clean checkout of the draft and work from the repository root. Use
the installed Chromium path on the current machine. Here Chromium was
156.0.8078.79, Node was 24.22.3 and Playwright was available. Use a fresh
directory outside the repository. The suite copies the tree for each case.

```bash
set -euo pipefail
export TZ=UTC PW_CHROMIUM=/usr/bin/chromium
git fetch origin refs/heads/claude/freeze-polish:refs/remotes/origin/claude/freeze-polish refs/heads/main:refs/remotes/origin/main
sha=81a692c3c60b9b1ca5736f89f91288d16010aa76
git merge-base --is-ancestor "$sha" origin/claude/freeze-polish
git diff --stat "$sha" origin/claude/freeze-polish
D=.github/pr/freeze-polish
W=$(mktemp -d /workspace/work-pr76.XXXXXX)
git worktree add --detach "$W/test" "$sha"
for theme in light dark; do git worktree add --detach "$W/$theme" "$sha"; done
cd "$W/test"
python3 build/emdash.py --dry
python3 -u build/negatives.py --all --jobs 3 | tee "$W/neg.log"
node build/audit.js --all | tee "$W/native.log"
node build/audit.js --falsify | tee "$W/falsify.log"
for theme in light dark; do
  (cd "$W/$theme" && AUDIT_THEME="$theme" PW_MODULE="$PWD/$D/theme-browser.js" \
    node build/audit.js --all | tee "$W/$theme.log")
done
```

The three browser runs are separate. The adapter adds 390px to the native
320 and 1280 checks and supplies the theme. Inspect all 85 unique phone
records per theme for HTTP 200, correct theme where set, no errors and no
overflow. Grade each audit's page records with build/claims.py page_ok
on the applicable runtime_pages, plus offline_ok. Inspect the theme
selector, focus, animation and home descent, including framesAfter and
framesAtTop. Check for all 114 build and 25 runtime cases, current and
caught, using claims.negatives_state(). Never run negatives.py and the
runtime falsifications concurrently in one checkout. Both write the
same JSON file. A fresh --all is necessary even if --stale reports zero.

After all checks pass, in the test worktree, run the following once.

```bash
python3 build/claims.py --record-run 1
python3 build/build_site.py | tee "$W/final-1.log"
python3 build/build_site.py | tee "$W/final-2.log"
grep -q 'rewrote: nothing' "$W/final-2.log"
python3 build/negatives.py --stale
python3 build/claims.py --stale
git diff --check
git status --short
```

Check for a current register with no missed tests. Recapture i13-controls
after the final register. Serve the test root on loopback port 8765, filter
jobs.json to i13-controls, and pass that jobs file to shot.js with the
after directory as output. The other screenshots need refreshing only if
their content changes. Review the diff, transfer the verified results
and screenshots onto the latest draft without dropping the handoff, then
commit, push normally and update the existing PR body under
`## CODEX REPORT`. Preserve the original handoff in the collapsed section.
Report the tested SHA separately from the evidence commit. Keep PR 76 a draft.

## Ideas for later

1. On this two-CPU machine each negative rebuild takes roughly a minute
   of CPU time. For interruption recovery, use the built-in --only option
   with non-overlapping batches in one dedicated worktree, saving each
   batch's record. If choosing that approach instead of --all, verify
   every one of the 114 IDs ran on this SHA and no earlier cases carried
   forward. A future improvement could save partial results atomically
   after each test and invalidate them when inputs change.
2. Compare measure_plan.py and measure.js. The Python estimate included
   48 files while the browser actually opened 25. They skip different
   generated blocks. A shared fingerprint specification would prevent drift.
3. If first-visit failures repeat, inspect when the deferred script attaches
   relative to the audit's first read. Reproduce on an idle machine before
   changing code. Keep the original thresholds and retain failing evidence.
4. Review the circled numerals with a system font that covers them and
   read through the mechanical punctuation conversions. These are review
   suggestions, not new edits authorized by the pause.

## Final report: full suite passed

**Tested commit: the commit that adds this section, which is the PR 76 head.**
A commit cannot contain its own hash, so its full SHA is in the PR description
under `## CODEX REPORT`. Before it was pushed, that exact commit was checked
out in a fresh worktree and verified (see "Head verification" below).

The long-running suite ran on `7227a7d` (2026-12-18, UTC, TZ=UTC). The only
code change after the 81a692c merge is the case 38 anchor in build/negatives.py.
The commit that adds this section differs from `7227a7d` only in the outputs that
suite and the claims run wrote (content/audit.json, content/negatives.json,
controls.html, colophon.html, resume.html, offline-manifest.json, sw.js) and in
files under .github/pr/freeze-polish/. Browser: Chromium 158.0.8127.88
(Playwright headless shell); Node 22.23.5; Python 3.13.18; 4 CPUs.

| Check | Count | Result |
|---|---|---|
| Em dash dry run (`emdash.py --dry`) | 0 files, 0 em dashes | pass |
| Build falsifications (`negatives.py --all --jobs 3`) | 114 of 114 caught, all current (code `02b974ef7a41`) | pass ([log](runs/7227a7d-negatives.log)) |
| Native audit (`audit.js --all`, 320 and 1280) | 85 of 85 pages; 393 of 393 applicable page records hold under `claims.page_ok`; offline 192/192, refreshed, editor not cached | pass ([log](runs/7227a7d-native.log), [record](runs/7227a7d-audit-native.json)) |
| Light audit (theme adapter, 320, 390 and 1280) | 85 of 85 pages, 393 of 393 records hold, offline holds; 85 of 85 phone records at 390: HTTP 200, no errors, no overflow, light theme on the 82 pages that set one | pass ([log](runs/7227a7d-light.log), [record](runs/7227a7d-audit-light.json)) |
| Dark audit (theme adapter, 320, 390 and 1280) | Same counts as light, dark theme on the 82 pages that set one | pass ([log](runs/7227a7d-dark.log), [record](runs/7227a7d-audit-dark.json)) |
| Home descent and theme selector (all three audits) | 7/7 rows faced at 1440 and 390; framesAfter 0, framesAtTop 0; theme: 2 options, 1 pressed, pulse ran and ended, no repeat, switch with 0 frames after, focus ring | pass |
| Runtime falsifications (`audit.js --falsify`) | 25 of 25 caught under `negatives_state()`, all current (code `3a3e52eff7f0`) | pass ([log](runs/7227a7d-falsify.log)) |
| Claims run (`claims.py --record-run 1`) | "audit ran, 40 runs on record" | pass |
| Register after the run | 54 claims: 54 held, 0 untested, 0 failed, 0 asserted | pass |
| Rebuild 1 (`build_site.py`) | exit 0; invariance 72 of 72; rewrote controls.html, colophon.html, resume.html, offline-manifest.json, sw.js | pass ([log](runs/final-build-1.log)) |
| Rebuild 2 | exit 0; invariance 72 of 72; printed `rewrote: nothing, pages already current` | pass ([log](runs/final-build-2.log)) |
| `negatives.py --stale` / `claims.py --stale` | `"stale": false`, nothing missing / 0 stale pages, offline and falsify current | pass |
| `git diff --check` | clean | pass |

**Earlier dark-theme failures on Atlas and Controls.** They did not recur. In
both the light and the dark run, atlas.html and controls.html recorded 2
options, 1 pressed, the first-visit pulse and its end, no repeat, a switch with
0 frames after, and a focus ring. The earlier failures happened while
falsification rebuilds were loading the CPU; no code was changed for them, and
the thresholds are unchanged.

**Fixed, and why.** Negative case `38-review-card-prints-another-piece-s-count`
reported MISSED on 81a692c (113 of 114, [log](runs/81a692c-negatives.log))
because its anchor still named the `measures` line that d946158 rewrote for
singular counts, so the falsification was never applied. Commit 7227a7d points
it at the current line with the same edit (the card prints the first piece's
word count instead of its own). Check 38 catches it. Nothing else was changed.

**Screenshots.** The six i13-controls after captures (320, 390, 1280, light and
dark) were retaken from the final tree and show the check 37 row as HELD. No
other screenshot content changed, so the other 170 after captures were not retaken.

**Atlas.** `build/atlas.py` (blob `f88f733643c6da2837bd0bdf54b80421939501db`)
and all of `atlas.js` (blob `bbc1309307150418cbaf926b198d8edbe564f48f`) are
byte-identical on 56abccb (main), 4448574, 7227a7d and the head:
`git diff --exit-code 56abccb HEAD -- build/atlas.py atlas.js` is empty, so the
placement code is unchanged.

**Skipped or unsure.**
- The two theme audits ran at the same time as the native audit and the runtime
  falsifications, in separate worktrees with their own ports. The load average
  stayed below 1 because the audits wait on timers; no rebuilds ran alongside them.
- The browser was Chromium 158 here, not the 156 recorded earlier.
- Three of the 85 pages do not set `data-theme`, so the phone theme check does
  not apply to them; they still passed status, errors and width.
- Item 16 (The Delayed Test) is left for Alex. The review suggestions in
  "Ideas for later" are not started.
- PR 76 stays a draft. Nothing was merged, pushed to main or deployed.

### Head verification

On a fresh worktree of the commit that adds this section, before pushing:
`git diff --exit-code 7227a7d HEAD -- . ':!.github' ':!content/audit.json'
':!content/negatives.json' ':!controls.html' ':!colophon.html' ':!resume.html'
':!offline-manifest.json' ':!sw.js'`, two consecutive builds (the second
printing `rewrote: nothing`), `negatives.py --stale`, `claims.py --stale`, the
same grading of content/audit.json and `negatives_state()`, and the Atlas diff
above. The results are in the PR description.

