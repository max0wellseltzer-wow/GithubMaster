---
name: reveal-lies
kind: decide
does: Open the key: how many of the planted bugs did the reader find?
in: FOUND.json
out: SUSPECTS.json, RECALL.json
exits: sharp, blind
run: works planted_liar reveal
cost: 0
---
The runner does this one. Exit sharp: at least `floor` of the plants were found, so its other findings are worth proving. Exit blind: a
clean report from this reader on this file means nothing. {dir}/SUSPECTS.json holds what it found that nobody planted.
