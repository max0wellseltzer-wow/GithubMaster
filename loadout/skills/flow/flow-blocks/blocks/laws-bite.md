---
name: laws-bite
kind: decide
does: Break each chosen law in a throwaway clone: is anything said?
in: CHOSEN.json
out: GATE.md
exits: pass, fail
run: works law_gate bite
cost: 0
---
The runner does this one. Exit pass: silent on the repo as it is, and red on the smallest break of each law. {dir}/GATE.md is the line for the
owner's check list.
