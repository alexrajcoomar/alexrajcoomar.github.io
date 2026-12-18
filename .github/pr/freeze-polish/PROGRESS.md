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
