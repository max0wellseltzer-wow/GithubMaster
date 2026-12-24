---
name: prove-asks
kind: decide
does: Run every proof now and on the code as it was before: done means it holds now and did not then.
in: PROOFS.json
out: PROVEN.md
exits: pass, fail
run: works ask_proof prove
cost: 0
---
The runner does this one. Exit pass: every ask is DONE, or blocked with what would unblock it. Exit fail: the open ones, each with
what its proof said. {dir}/PROVEN.md is the table for the owner.
