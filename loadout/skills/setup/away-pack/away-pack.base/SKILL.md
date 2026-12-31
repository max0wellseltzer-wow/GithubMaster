---
name: away-pack
description: Pack a ghm away run - one task, a done-command, a clean branch - start it after a yes, and check its stub and branch when it ends. Use for "run this overnight" or "while I'm away".
---

# away-pack

`G` = `ghm` or `python -B {{GHM}}/loadout/ghmGHM.py`. `ghm away` runs a headless `claude -p` on its own branch.

1. Pack (ask for what is missing): task in one sentence, done-command (a test or check that prints pass/fail),
   repo; a cap (`--max-usd`, `--max-minutes`) only if they want one. `git -C <repo> status --short` must be empty.
2. Write the task as: `<task>. Done when \`<done-command>\` passes. Stop and write the stub if blocked.`
3. After a yes: `$G away "<task text>" --repo <repo>`.
4. After: read the stub it ends in, `git -C <repo> log --oneline <base>..<away branch>`, run the done-command on
   that branch. Report `cost | done-command result | commits | next`.
Needs `claude` on PATH; without it say so and stop.
