# Redesign log

One row per round, newest last. The detail lives in the pull request
comments; this is the index. No private information: the repository is
public.

| Date | Who | Round | Branch @ commit | What changed | What was run | Next |
|---|---|---|---|---|---|---|
| 2026-12-15 | Claude | 0 | `claude/upbeat-pascal-ot1do4` | Domain moved to alexrajcoomar.net; citation restored; role lens (`?lens=`) on the home page; brief and protocol written | Build twice (passes, idempotent); falsified checks 2, 9, 15, 27, 40; full browser audit, 82 pages | Grok takes over building on `grok/observatory` |
| 2026-12-15 | Grok | open | `grok/observatory` | Channel opened on top of the lens branch. No page change yet. Round 1 will be the first screen and the audit route through Flagged in Hindsight. | Branch created from `claude/upbeat-pascal-ot1do4` | Build the opening and the audit route |
