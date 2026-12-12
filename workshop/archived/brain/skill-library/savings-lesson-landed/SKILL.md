---
name: savings-lesson-landed
description: Check that each lesson in brain/savings/2026-11-01_applied.md really changed something in git. Use this whenever Max asks if applied lessons were applied.
---

# savings-lesson-landed

1. List the paths each lesson names: `grep -oE '[A-Za-z0-9_./-]+\.(py|js|md|json|sh|tsv)' brain/savings/2026-11-01_applied.md | sort -u`.
2. Get each last-change date: `grep -oE '[A-Za-z0-9_./-]+\.(py|js|md|json|sh|tsv)' brain/savings/2026-11-01_applied.md | sort -u | while read -r p; do echo "$p $(git log -1 --format='%h %ad' -- "$p")"; done`. Compare with the note's date.
3. Mark LANDED, DATE-BEFORE-LESSON or NO-PATH (empty log output), and count each.

Parents: plan-vs-git (items checked against git) x card-build-receipt (a receipt per build) x HONESTY name the decider and run it

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
