---
name: bury-module
kind: check
does: Take one module out of a copy of the repo, once its tests are shown to miss it.
out: grave
run: works resurrection bury
cost: 0
---
The runner does this one: {dir}/grave/ is the repo without the module. The tests were green with it and are red without it.
