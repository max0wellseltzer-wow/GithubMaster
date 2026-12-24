---
name: cross-over
kind: decide
does: Try every ruling in copies of both repos: does each file still parse and pass its own test there?
in: RULING.json
out: out
exits: crosses, sinks
run: works twin_tide cross
cost: 0
---
The runner does this one. Exit crosses: a patch for each file in {dir}/out/, and neither repo written to. Exit sinks: what broke, and where.
