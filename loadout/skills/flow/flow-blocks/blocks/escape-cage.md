---
name: escape-cage
kind: think
does: Answer inside the cage: none of the three, and still true.
in: RIVER.json, last
out: ANSWER.md, EYE.md
skill: triangulate, improve-codebase-architecture
gate: works cage_match holds
cost: 3
---
Question: {goal}. Round {round}. The judge said: {last}. The burned answers: {dir}/RIVER.json.

Write {dir}/ANSWER.md: one answer that is none of the three and not one of them in new words. When stuck, take `triangulate`'s directions:
the opposite of the thing, what stands beside it, what it would be to a child or to an enemy. It must hold: the anchor is run on it.
Round 2 or later: change one restriction, not all (say which on the first line), and never the anchor.
