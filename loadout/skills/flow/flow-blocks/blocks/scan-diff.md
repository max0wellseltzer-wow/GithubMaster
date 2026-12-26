---
name: scan-diff
kind: check
does: Find in the branch's own lines what a reviewer would send back.
out: FINDINGS.json
skill: staged-secret-scan, block-no-verify-hook
run: works clean_diff scan
cost: 0
---
The runner does this one: {dir}/FINDINGS.json holds secrets, swallowed errors, weakened tests, switched-off checks, comments
that only repeat their line, and leftovers, each with an id.
