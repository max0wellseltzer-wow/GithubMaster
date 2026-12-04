# 1000 ideas for GithubMaster (2026-11-28)

Max asked for exactly 1000 improvements, from small to huge, then said the first pass was weak. Every idea was then
checked against the real file at its line: what the code does now, what to do, and why. Ideas that did not hold were
cut and replaced.

| file | holds |
|---|---|
| `IDEAS_1000.md` | the 1000 ideas, grouped by area, with a contents table. Each line: `N. [S/M/L] path:LINE — Now / Do / Why [REAL: path]` |
| `RUBRIC.md` | the check every idea had to pass to stay in the list |

Built so far: 51 of them, on branch `claude/charming-pasteur-cn3ms5` (8 commits, one per area, receipts in each
commit message). Each was built with the `prove-then-fix` skill (`.claude/skills/prove-then-fix/`): the bug shown
first, the smallest change, a test that fails before and passes after, a receipt.

Next, by size: the 35 `[L]` ideas. Find them with `grep -n '\[L\]' IDEAS_1000.md`.
