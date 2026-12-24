---
name: rescan-diff
kind: decide
does: The same scan again, and the suite: nothing open, nothing red.
in: FINDINGS.json
exits: pass, fail
run: works clean_diff rescan
cost: 0
---
The runner does this one. Exit pass: every finding gone or waived with a reason, and the suite green.
