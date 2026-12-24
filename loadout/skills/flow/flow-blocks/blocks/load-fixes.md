---
name: load-fixes
kind: decide
does: Look in the sibling repos for the lines this repo's fixes took out.
out: CARGO.json
exits: done, empty
skill: already-done
run: works fix_ferry load
cost: 0
---
The runner does this one: {dir}/CARGO.json. Exit empty: no sibling still holds a line that was fixed here.
