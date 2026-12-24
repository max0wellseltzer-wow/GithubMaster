---
name: attach-proofs
kind: think
does: Give every ask the command that would prove it done, before doing any of it.
in: ASKS.json
out: PROOFS.json
skill: finish-everything, is-it-working
gate: works ask_proof attached
cost: 2
---
The asks are in {dir}/ASKS.json. For each one write a row in {dir}/PROOFS.json:
{"n": 1, "proof": "<a command>", "says": "<text it prints when the ask is done>"}, or, when only the owner can move it,
{"n": 2, "blocked": "<why>", "unblock": "<what would>"}.
A proof looks at the thing itself: the file's content, the program's answer, the test's name. It must fail today: one that
holds already is refused. A rule (`do not touch X`) holds before and after: give its row "keep": true. Read each ask literally; a second meaning is a question for the owner, not a guess.
