# Built, not used: what GithubMaster had and never ran, 2026-12-24

Max, 2026-12-24: "Implement what we have built but what ghm does not use."
How: every piece, workshop program and own hook was looked up by who names it in code (docstrings and comments do not
count). Limits: one session, no paid run; "works" means its selftest passes, its stack holds on the bench and its wires
were driven once with made-up events. No saving below is measured unless a number stands beside it.

The same day the pieces were judged one by one, and 118 that helped in no test were taken out (pull requests 556 to 559).
42 of them stood in the first version of this work. Max: "Merge everything", for this work without those 42.

## Why so much looked used and was not

| Cause | What it did | Fixed in |
|---|---|---|
| The doctor deleted a stack's own commands | A script that no hook runs was taken for an older setup's leftover, and removed at the next session start (or called `not run` for ever once committed). Of the stacks craft, handoff-plus, history, meters, probes, scouts and systems as they stood that morning, 32 scripts were gone after one start; then 0 | `loadout/doctorGHM.py` `asked_by_hand` |
| `retireGHM idle` counted talk as use | A piece named in another piece's docstring ("nearest: ...", "folded from ...") was not idle, so the checkup said 2 idle pieces where 56 were | `workshop/bench/retireGHM.py` `retire_idle` |
| A piece called missing for good | `situations.router` keeps its files in a folder of its own, and the doctor looked for them beside the others: 2 faults in every workspace that had it | `doctorGHM.ELSEWHERE` |
| An approved change lost with its branch | GithubMaster's own gate was to be `gate.still` ("yes replace", 2026-12-04, commit 125a252c2; -57% on the gatefire job). The port of 2026-12-13 brought the piece and not the wiring | `.claude/switchboard.json`, preset `ship-guarded` |
| The bench refused two sleep jobs together | Each adds a line to `config/night.txt`, which the bench read as one overwriting the other | `benchGHM.SHARED` |
| Programs with no door | 22 workshop reports were named only in `workshop/bench/README.md` | `ghm run` lists and runs them |
| Selftests nothing ran | 49 workshop programs had one and no gate ran it; `pocketGHM`'s was failing, `fulluseGHM`'s failed when the temp folder is behind a link | the gate runs them (Linux), both mended |

## In use now, each opt-in

Five new stacks hold 15 pieces that no stack held, and two that `meters` has too (budget.meter, ledger.record):
`spendwatch`, `repeats`, `finish`, `desk`, `situations`. No stack or preset that existed gained a piece, but for `ship-guarded`
(gate.still). Nothing new runs in a workspace until its stack is applied: Max, 2026-12-19, "cut down on what claude can use
automatically with no user command".

## Left out, and why

| Piece | Why |
|---|---|
| meter.glance | shows a sum from a file that only `spend.perturn` wrote, and that one is gone |
| sleep.runner | in `lab`; the night jobs it would run here are gone, so a stack `night` would hold a runner and nothing to run |
| lift.numbers | does claims.numbers' job (stack `systems`) |
| lift.antigram | does antigram.base's job (stack `keepers`) |
| lift.second | sends the diff to a second reader at every stop, which spends; review.diff (stack `probes`) does it after 20 lines |
| lift.spark | 1,850 bytes of rules at every start, no sign that they help |
| lift.delta | writes a line into the check list, which is Max's, and serves only GithubMaster |
| unsaved.push+ask | the asking form of unsaved.push (stack `safe`): `ghm apply <ws> --with unsaved.push+ask` |
| briefs.style | a third output style; a workspace has room for one (caveman.style, protocol.style) |
| flow.mod, plugins.on, recall.focus | cannot stand in a list: they want a recipe, a plugin's name, and a first memory note |
| keel.os | in the experiments keel and crown; `everywhereGHM` leaves it out, a second Stop block beside Deck's |
| route.reflex, route.focus, index.synapse | in the draft preset lace-one, not measured |
| run.long, tools.cloudcut, compact.haiku | in the draft preset lean-chat |
| 22 switched-off slots of `.claude/switchboard.json` | switched off on purpose on 2026-12-19, on Max's words above |

Left for Max: `.claude/settings.json` names `idle_handoff.py --wait` twice in Stop, so two processes wait after every reply
(sessions may not edit that file). Take one of the two blocks out.
Not touched, another session has it: the faculties and the thinker, crucible and the fixing techniques.
