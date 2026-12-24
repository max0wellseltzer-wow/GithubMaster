---
name: clean-findings
kind: do
does: Fix each finding, read the diff once as a stranger, and simplify what is left.
in: FINDINGS.json, last
skill: silent-failure-hunter, comment-analyzer, deslop, code-review, code-simplifier
cost: 3
---
Round {round}. The scan said: {last}. All of it: {dir}/FINDINGS.json.

1. Fix each finding at its cause. A swallowed error gets a reason or a real answer (`silent-failure-hunter`); a comment that repeats
   its line goes (`comment-analyzer`, `deslop`); a weakened test gets its checks back.
2. Read the whole diff once with `code-review`, then `code-simplifier` on what you changed: same behaviour, fewer parts.
3. One you will not fix: {dir}/WAIVED.json as {"<id>": "<why>"}. A secret cannot be waived: take it out, and tell the owner the
   key must be replaced if it was ever pushed.
