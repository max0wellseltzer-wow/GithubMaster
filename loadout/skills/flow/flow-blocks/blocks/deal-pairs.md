---
name: deal-pairs
kind: think
does: Write the bet, the jobs and their hidden graders, and have the sides dealt by lot.
out: BET.json
skill: bet-first
gate: works referee deal
cost: 3
---
Question: {goal}. The workflow on trial: `{flow}`. The gate said: {last}.

Write {dir}/BET.json: {"flow": "{flow}", "says": "<who wins, and why>", "jobs": [{"id", "make": "<command that builds the job in {to}>", "ask": "<what the
owner would type>", "grade": "<command that prints SCORE: x for {to}>", "answer": "<command that solves it in {to}>"}]}. Real jobs of the kind the
workflow is for, the ask word for word the same on both sides, the grader outside the folder and not named in the ask. Six jobs or more can be past
luck; three only give an impression, and the verdict will say so.
