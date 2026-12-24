---
name: one-speedup
kind: do
does: Make the one change the profile points at.
in: CLOCK.json, PROFILE.txt, last
skill: profile-first, python-performance-optimization
cost: 3
---
Goal: {goal}. Round {round}. The clock said: {last}.

Read {dir}/PROFILE.txt. Name the one place that costs the most, and change only that (`python-performance-optimization`): work done
twice, a walk per item, a program started per line. Never parallelize what can be done once. Undo a change that did not help
before trying the next. The output must stay the same to the letter.
