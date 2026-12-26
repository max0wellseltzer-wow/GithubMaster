---
name: play-pairs
kind: do
does: Each side of each job is played by a helper started clean, one with the workflow and one without.
in: BET.json
out: PLAYED.json
gate: works referee played
cost: 6
---
For every job, two helpers started clean (the Agent tool), one given the text of {dir}/arena/<id>/A.md and one that of B.md, and nothing else. The same kind
of helper on both sides. Then {dir}/PLAYED.json: {"<id>": {"A": {"tokens": n, "seconds": n}, "B": {...}}}, as the harness counted them.
Playing with `claude -p` costs money: the owner's yes comes first. Do not open {dir}/sealed/ or help either side.
