---
name: paired-verdict
kind: decide
does: Per task, arm minus control: solved and cost, paired; name the winner only past the pre-registered noise rule.
in: last
out: RESULTS.md
exits: keep, more-runs, drop
cost: 2
---
Pair every arm with bare (and with the current default) on the same task and round. Report mean paired difference in
solved, its spread, and the median cost ratio. Score each prediction in PREREGISTERED.md right or wrong.
keep: a winner beats the default past the noise rule without losing quality. more-runs: the gap is within noise.
drop: an arm loses quality anywhere it was meant to help. Write RESULTS.md in plain words, numbers with n.
