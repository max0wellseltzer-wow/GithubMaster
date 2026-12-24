---
name: green-gate
kind: decide
does: The locked check is green twice, the suite no worse, and every hunk of the fix is needed.
in: LOCKED.json
exits: pass, fail
run: works red_lock green
cost: 0
---
The runner does this one. It runs the locked check twice and the suite once, then takes out each hunk of the fix alone in a
copy. Exit pass: green and lean. Exit fail: it names what is still red or which hunk nobody needs.
