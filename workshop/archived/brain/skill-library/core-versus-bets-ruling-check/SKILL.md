---
name: core-versus-bets-ruling-check
description: Checks that the newest rulings in DECISIONS.md appear in the loaded core files, and that the experiments stay in brain/ideas. Use this whenever you want to know which rulings a fresh session would not see.
---

# core-versus-bets-ruling-check

1. Take the highest 5 D-numbers: `grep -o "^| *D[0-9]*" C:/Autotrade/DECISIONS.md | tail -5` (adjust if the table format differs).
2. For each, `grep -l "D<n>" C:/Autotrade/CLAUDE.md C:/Autotrade/brain/CLAUDE.md C:/Autotrade/brain/CONTEXT.md C:/Autotrade/brain/_decisions.md`.
3. Report rulings that reach no loaded file. Those exist only in the large file, which sessions read by search.
4. Do not add rows; this checks only.

Born from: empty-regions. Lens: pilot. Parents: question-not-ruling, access-check.

Status: Method judged by two blind Sonnet judges (useful 2, 3; fascinating 1, 2). Not yet run on real work.
