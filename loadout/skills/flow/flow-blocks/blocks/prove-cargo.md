---
name: prove-cargo
kind: check
does: Show each fault in the sibling, or clear it.
in: CARGO.json
out: PROVED.json, FERRY.md
skill: prove-then-fix, diagnosing-bugs, steward
gate: works fix_ferry unload
cost: 4
---
Cargo: {dir}/CARGO.json. The gate said: {last}.

The same line is not yet the same bug: first ask whether that code is ever run there. For each, read the sibling's code around it, then {dir}/PROVED.json: {"id", "repro": "<command run in a copy of the sibling>",
"shows": "<what it prints that is wrong>"} {"id", "not": "<what there makes it safe>"}, or {"id", "unsure": "<what you tried>"}. A proof is run again with this repo's line put in: what it shows must go away (if the cure is more than that line, say what in `more`). Fix nothing in the sibling here: its own
session does that with `red-lock`, and FERRY.md is what it starts from. A sibling with red checks of its own: `steward`.
