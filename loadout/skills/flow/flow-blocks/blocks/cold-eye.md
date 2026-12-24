---
name: cold-eye
kind: check
does: A stranger says whether the answer is one of the three old ideas in other words.
in: EYE.md
out: EYE.json
gate: works cage_match eye
cost: 1
---
Give this step to a helper started clean (the Agent tool, or a new session): it gets the lines below and nothing you know.

> Read {dir}/EYE.md and nothing else. For P and for Q: is it, whatever words it uses, one of the three ideas? Judge the idea and not the words or
> the detail: two texts that would have you do the same thing are one idea. Write {dir}/EYE.json: {"P": 1, 2, 3 or 0 for none, "Q": the same, "why": "one line each", "by": "helper"}.

No helper to be had? Write "by": "self", and the card says so: your own eye on your own answer is worth little.
