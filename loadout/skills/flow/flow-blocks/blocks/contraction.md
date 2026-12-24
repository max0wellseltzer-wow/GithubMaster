---
name: contraction
kind: decide
does: Measure how far this round moved the page: closing in, going round, or running away.
in: REVISION.json
out: ORBIT.json
exits: fixed, moving, cycling, growing
run: works fixed_point contract
cost: 0
---
The runner does this one. Exit fixed: nothing left that matters. Exit moving: another round. Exit cycling: it is an earlier version again, so two
rounds disagree and the owner picks. Exit growing: every round makes it worse; go back to {dir}/versions/0.txt.
