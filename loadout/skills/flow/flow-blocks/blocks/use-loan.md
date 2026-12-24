---
name: use-loan
kind: do
does: Open the borrowed skill and do the job the way it says.
in: LOAN.json
out: USED.md
cost: 4
---
Goal: {goal}. {last}.

Open the skill's page (`{dir}/LENT.json` names it) and do the job with it. Then {dir}/USED.md: which of its steps you used, what they gave that you would not
have had, and two lines: `helped: yes` or `helped: no` (no sends it home), and `shown: <command> | says: <text>` that proves the result.
