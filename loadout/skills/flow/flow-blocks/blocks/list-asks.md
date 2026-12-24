---
name: list-asks
kind: check
does: Cut the owner's words into numbered asks, by code.
in: goal
out: ASKS.json
skill: finish-everything
run: works ask_proof mine
cost: 0
---
The runner does this one: every sentence that asks for something becomes a line of {dir}/ASKS.json, in the owner's order.
