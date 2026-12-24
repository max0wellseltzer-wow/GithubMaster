---
name: works
description: "Proof-run workflows. Use to fix a bug for good, hunt bugs, test the tests, do a list of asks, ready a PR, make a command faster, trim or polish a page, hand off, try guards or an install, forecast, spot drift, compare or carry fixes across repos."
---

# /works <what is wanted, in plain words>

Also for: an answer past the obvious, a module rebuilt from its description, a repo's history turned into a gate, a skill borrowed for
one job, a protocol tied to code, a flow sent to fab0 (`works-rare` lists those). Not for a question or a quick edit.

1. Run `python {{GHM}}/loadout/skills/flow/flow-blocks/flow.py pick "<the owner's words>"` from the repo the work is in. With no
   words, run `... flow.py works` and show the owner the list, one short line each, by what they would say to start it.
2. `NEAREST` names five at most, by words alone. You judge which one is meant: start it with the line it prints. Two could be meant:
   ask the owner which, in one line. None fits, or the job is smaller than its steps: say so and do it as plain work. A flow that
   needs a value (a file, a test command): find it in the repo yourself; ask only when two would do. Where the owner's words change a
   printed setting (`the last 150 commits`, `since HEAD~2`, `the next commits`: back=0), pass it with `--set`.
3. Do each step as it is printed, then the `done` line it ends with. A step marked `(the runner)` is done for you.
   A gate that says no means the work changes, never the check. A step you cannot do: `flow.py stop --note "<why>"`.
4. When the run is over it prints a card. Give the owner that card in plain words: how it ended, by whose check, what it left,
   and what it offers next. If another workflow started by itself, say which and why, and go on with it.
