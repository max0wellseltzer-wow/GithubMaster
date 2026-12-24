# Built, not used: what GithubMaster had and never ran, 2026-12-24

Max, 2026-12-24: "Implement what we have built but what ghm does not use."
How: every piece, workshop program and own hook was looked up by who names it in code (docstrings and comments do not
count). Limits: one session, no paid run; "works" means its selftest passes, its stack holds on the bench and its wires
were driven once with made-up events. No saving below is measured unless a number stands beside it.

## Why so much looked used and was not

| Cause | What it did | Fixed in |
|---|---|---|
| The doctor deleted a stack's own commands | A script that no hook runs was taken for an older setup's leftover, and removed at the next session start (or called `not run` for ever once committed). Of the stacks craft, handoff-plus, history, meters, probes, scouts and systems, 32 scripts were gone after one start; now 0 | `loadout/doctorGHM.py` `asked_by_hand` |
| `retireGHM idle` counted talk as use | A piece named in another piece's docstring ("nearest: ...", "folded from ...") was not idle, so the checkup said 2 idle pieces where 56 were | `workshop/bench/retireGHM.py` `retire_idle` |
| A wire to a file nobody writes | `meter.glance` and `meter.spark` read `.claude/state/turns.csv`; `spend.perturn` writes `scratch/spend/turns.csv` | both read the written one, the newest session's rows only |
| One budget for every session ever run | `spend.perturn` kept no session id, so `spend.burn` said `turns left: 0` for good once a folder had spent 500,000 tokens | a `session` column |
| An approved change lost with its branch | GithubMaster's own gate was to be `gate.still` ("yes replace", 2026-12-04, commit 125a252c2; -57% on the gatefire job). The port of 2026-12-13 brought the piece and not the wiring | `.claude/switchboard.json`, preset `ship-guarded` |
| The bench refused two sleep jobs together | Each adds a line to `config/night.txt`, which the bench read as one overwriting the other | `benchGHM.SHARED` |
| Programs with no door | 22 workshop reports were named only in `workshop/bench/README.md` | `ghm run` lists and runs them |
| Selftests nothing ran | 49 workshop programs had one and no gate ran it; `pocketGHM`'s was failing, `fulluseGHM`'s failed when the temp folder is behind a link | the gate runs them (Linux), both mended |

## In use now, each opt-in

Later the same day 42 of these pieces were taken out: each had helped in no test. `cachewatch` went with them (its one
piece left, `cache.unused`, is in `desk`), so six stacks stay. What helps wakes by itself or on request since then:
`workshop/research/2026-12-24_pieces-at-their-moment/README.md`. The text below is as it was written before that.

Seven new stacks hold 58 pieces that no stack held: `cachewatch`, `spendwatch`, `night`, `repeats`, `finish`, `desk`, `situations`. No stack or
preset that existed gained a piece, but for `ship-guarded` (gate.still). Nothing new runs in a workspace until its stack is
applied: Max, 2026-12-19, "cut down on what claude can use automatically with no user command".

## Left out, and why

| Piece | Why |
|---|---|
| reads.fence | the bench says it COSTS |
| lift.numbers | does claims.numbers' job (stack `systems`) |
| lift.antigram | does antigram.base's job (stack `keepers`) |
| lift.second | sends the diff to a second reader at every stop, which spends; review.diff (stack `probes`) does it after 20 lines |
| lift.spark | 1,850 bytes of rules at every start, no sign that they help |
| lift.delta | writes a line into the check list, which is Max's, and serves only GithubMaster |
| sleep.handoff | half built: the reader it scores with is not there |
| index.merge | joins shard files and deletes the originals; nothing here makes such files |
| nap.lock | nothing needs it: a night job that is skipped because another runs would lose that session's notes |
| route.bargain | prepares one paid comparison (a fable lead against opus alone); it waits for that decision |
| route.reader | a second rewriter of a helper's brief; the kit allows one a stack |
| briefs.style | a third output style; a workspace has room for one (caveman.style, protocol.style) |
| unsaved.push+ask | the asking form of unsaved.push (stack `safe`): `ghm apply <ws> --with unsaved.push+ask` |
| flow.mod, plugins.on, recall.focus | cannot stand in a list: they want a recipe, a plugin's name, and a first memory note |
| keel.os | in the experiments keel and crown; `everywhereGHM` leaves it out, a second Stop block beside Deck's |
| route.nerve, route.reflex, route.focus, index.synapse | in the draft preset lace-one, not measured |
| run.long, tools.cloudcut, compact.haiku | in the draft preset lean-chat |
| 22 switched-off slots of `.claude/switchboard.json` | switched off on purpose on 2026-12-19, on Max's words above |

Left for Max: `.claude/settings.json` names `idle_handoff.py --wait` twice in Stop, so two processes wait after every reply
(sessions may not edit that file). Take one of the two blocks out.
Not touched, another session has it: `loadout/faculties` (pull request 535), the unfed stacks `loom` and `reins` (536),
crucible and the fixing techniques (the vulnerability workflow).
