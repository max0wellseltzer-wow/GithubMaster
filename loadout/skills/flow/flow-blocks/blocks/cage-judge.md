---
name: cage-judge
kind: decide
does: Say whether the answer got out: the anchor holds, and a stranger knows it for none of the three.
in: EYE.json
out: CARD.json
exits: severe, practice
run: works cage_match judge
cost: 0
---
The runner does this one. Exit severe: it holds, and a reader who knew nothing of this says it is none of the three. Exit practice: it is one
of the three in new clothes, however far its words are.
