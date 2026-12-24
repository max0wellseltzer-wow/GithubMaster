---
name: gather-state
kind: check
does: List what the next session cannot see: uncommitted files, commits only here, stashes, open promises.
out: GATHERED.json
skill: open-steps-sweep
run: works safe_handoff gather
cost: 0
---
The runner does this one: {dir}/GATHERED.json.
