---
name: call-match
kind: decide
does: Grade every folder blind, open the seal, and say better, worse, tie or too few.
in: PLAYED.json
out: REFEREE.md
exits: better, tie, worse, too-few
run: works referee grade
cost: 0
---
The runner does this one. Exit better or worse: past luck by the sign test. Exit too-few: under six decided jobs, only an impression.
