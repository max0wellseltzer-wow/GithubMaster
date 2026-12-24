---
name: borrow-skill
kind: do
does: Pick one skill and borrow it for this job only.
in: SHELF.json
out: LOAN.json
skill: skill-maestro, skill-dupe-check-quick
gate: works skill_loan lend
cost: 2
---
Goal: {goal}. The shelf: {dir}/SHELF.json.

Open the two best pages before choosing (`skill-maestro` when the pick is close). `skill-dupe-check-quick`: does one here already do it? Write
{dir}/LOAN.json: {"name", "why", "instead_of": "<what you would do without it>"}. If nothing beats that, say so and end the run here.
The gate copies it in, typed only, so no other session pays for it.
