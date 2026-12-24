---
name: read-tide
kind: decide
does: Pair the files two repos share and say which side moved.
out: TWINS.json
exits: done, level
skill: rebuild-detector-quick
run: works twin_tide tide
cost: 0
---
The runner does this one: {dir}/TWINS.json, each pair AHEAD, BEHIND or FORKED. Exit level: every twin is the same, nothing to do.
