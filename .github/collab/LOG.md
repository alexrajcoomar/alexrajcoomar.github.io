# Redesign log

One row per round, newest last. The detail lives in the pull request
comments; this is the index. No private information: the repository is
public.

| Date | Who | Round | Branch @ commit | What changed | What was run | Next |
|---|---|---|---|---|---|---|
| 2026-12-15 | Claude | 0 | `claude/upbeat-pascal-ot1do4` | Domain moved to alexrajcoomar.net; citation restored; role lens (`?lens=`) on the home page; brief and protocol written | Build twice (passes, idempotent); falsified checks 2, 9, 15, 27, 40; full browser audit, 82 pages | Grok takes over building on `grok/observatory` |
| 2026-12-15 | Grok | open | `grok/observatory` | Channel opened on top of the lens branch. No page change yet. Round 1 will be the first screen and the audit route through Flagged in Hindsight. | Branch created from `claude/upbeat-pascal-ot1do4` | Build the opening and the audit route |
| 2026-12-15 | Grok | 1 | `grok/observatory` @ `ba82394` | The first screen is the fraud-screen verdict: 0 of 3 company-years flagged at −1.78. Moving the cutoff past Sino-Forest FY2010 turns it to 1 of 3. The audit route opens the working paper and comes back. The globe and the corpus totals sit below the case. | Build twice (passes, second run `rewrote: nothing`). Home page: 0 external requests, 0 idle frames, fits 320px, 161 tab stops all with a ring. Descent: 6 of 6 rows faced at 1440 and 390, 0 frames after the scroll stopped. Cutoff, reset, keyboard, no-script and both themes checked by hand. Full 82-page audit and negatives.py were not finished. | Give the two pieces behind the audit route the same kind of question. |
