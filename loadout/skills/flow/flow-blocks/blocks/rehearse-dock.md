---
name: rehearse-dock
kind: decide
does: Install the other system in five copies of this workspace and count what is lost.
out: DOCK.md, snapshot
exits: safe, unsafe
skill: hook-preflight
run: works safe_dock rehearse
cost: 0
---
The runner does this one: a plain copy, twice over, with Notepad's mark, with one comma too many, and with local rules. Exit safe: no rule lost
or doubled. Exit unsafe: each loss by name, and the real workspace untouched. {dir}/DOCK.md is the table.
