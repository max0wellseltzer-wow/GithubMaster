---
name: mine-laws
kind: check
does: Let Assay read the repo's history for what has always been true of each file.
out: LAWS.json
run: works law_gate mine
cost: 0
---
The runner does this one: {dir}/LAWS.json, each file's laws and how many versions they held.
