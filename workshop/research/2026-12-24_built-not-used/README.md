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
| The idle check went blind | Two lists that name every piece (`loadout/hear.txt`, and the synth's pictures of the repo) counted as use, so it said 0 of 344 idle by 2026-12-26 where 4 were | `workshop/bench/retireGHM.py` `IDLE_LISTS` |
| A selftest the gate never saw | `moments.base`'s installer kept its test under `__main__`; the gate runs only files with a `def selftest(`. So the default setup's table went stale, and `guard.running` slept through PowerShell | `moments.base/install.py`, and a check that a row wakes its piece for every shell the piece reads |

## What is on now, 2026-12-26

A new workspace gets the preset `keel`. In it, one hook an event wakes a piece at its moment and runs nothing otherwise:
81 wake by themselves, 46 answer when asked. The whole list: `workshop/research/2026-12-24_pieces-at-their-moment/README.md`.
GithubMaster's own folder does not run `keel`: its hooks are `.claude/switchboard.json` (45 on, 23 off, 2 quiet), and of the
pieces below only `gate.still` runs there.

| Group (a stack) | What it does | Awake by itself in `keel` | When asked in `keel` | Only if you apply the stack |
|---|---|---|---|---|
| `finish` | stops "done" while checks or tests fail or a stub is left; says which commit put a line there before it is cut | gate.still, lift.tests, lift.todo, guard.fence | guard.canary | |
| `spendwatch` | says what the next turn costs in a long conversation, and after a pause whether a fresh start is cheaper | budget.meter, budget.tide | | spend.attrib, meter.glance, budget.stop |
| `repeats` | shows only what changed when a command prints nearly the same again; at a fourth like edit, says to do the rest at once | trim.rare, tools.codemode | | |
| `desk` | keeps next moves for the next session, the results of runs, and names start text nobody used | packet.fix | ledger.record, cache.unused | recall.edges |
| `night` | runs the jobs in `config/night.txt` when a session ends | sleep.runner | | sleep.cards |
| `situations` | gives standing orders that fit the job (debug, review, plan ...) | | | situations.router |

And the 22 workshop reports: `ghm run` lists them, `ghm run <name>` runs one.

## Turning it on and off

| To | In the workspace |
|---|---|
| see every piece and whether it is on | `ghm moments` |
| silence one, or several | `ghm moments off <piece> ...` (back: `ghm moments on <piece> ...`) |
| ask for one | your question in plain words, or `ghm do "<question>"` |
| add a whole group to another setup | `ghm apply <folder> <group>` |
| silence a hook such a group brought | `ghm context adopt` once, then `ghm context off <part of its name>` |
| take GithubMaster out again | `ghm uninstall <folder>` shows it, `--yes` does it; a zip of what was there is kept |

Until 2026-12-26 the last two broke the folder they ran in: `adopt` wired a program it did not put there, so every tool call
was refused, and `uninstall` after it left wires to deleted hooks and dropped the owner's own hook. Both mended, each
with a test.

## Every piece of the first count

The seven stacks of 2026-12-24 held 61 pieces: 58 that no stack held, and 3 that one did. 42 helped in no test and were removed
(#556 to #559); `cachewatch` went with them.

| Removed from | Pieces |
|---|---|
| `cachewatch` | cache.blame, cache.churn, cache.clock, cache.depth, cache.gap, cache.order, cache.proof, cache.rerun, cache.resetlog |
| `spendwatch` | budget.forecast, budget.thermostat, meter.spark, spend.burn, spend.halfway, spend.perturn, spend.tags |
| `night` | sleep.brief, sleep.fold, sleep.index, sleep.preanswer |
| `repeats` | recall.seen, streak.return, timebox.turns, trim.search, trim.shellonce |
| `finish` | lift.cage, lift.marks |
| `desk` | index.changed, index.fence, index.seal, index.sugram, lab.codebook, lab.lex, ledger.asof, memory.boxes, packet.brief, packet.parity, recall.pack, recall.walk, route.cardpatch, route.dispatch, route.ladder |

What was left out of the stacks then, and where it is now:

| Piece | Now |
|---|---|
| lift.numbers, route.reflex, route.focus, compact.haiku | mended, awake by themselves in `keel` |
| lift.second | mended, in `keel` when asked |
| reads.fence, index.merge, nap.lock, route.bargain, route.reader, route.nerve, sleep.handoff | removed |
| lift.antigram | idle: antigram.base keeps the same reminders and learns them from the owner's words |
| lift.delta | idle: a rule for GithubMaster's own installers; it wants one line in `config/checks.txt`, which only Max edits |
| lift.spark | idle: 1,922 bytes at every start, and no sign that they help without a paid pair of runs |
| unsaved.push+ask | idle: it pushes work to a remote by itself, which the owner must choose (`ghm apply <ws> --with unsaved.push+ask`) |
| briefs.style | in no setup either (the idle list leaves it out because its size is measured): caveman.core gives the same terse answers for less |
| recall.focus, index.synapse, run.long, tools.cloudcut | only in draft presets, each reason in `moments.base/rows.jsonl` |
| flow.mod, plugins.on | cannot stand in a list (a recipe, a plugin's name); in draft presets |
| keel.os | in `keel`, the default |
| 23 switched-off slots of `.claude/switchboard.json` | switched off on purpose on 2026-12-19: Max, "cut down on what claude can use automatically with no user command" |

`python workshop/bench/retireGHM.py idle` names the four idle ones: 4 of 344.

## Not known

Whether a real session does better work or costs less with these awake: no paid run was made. Only gate.still has a number
(-57% on one job). Nothing was tried by hand on Windows or macOS; there only GitHub's own checks have run them.

Left for Max: `.claude/settings.json` names `idle_handoff.py --wait` twice in Stop, so two processes wait after every reply
(sessions may not edit that file). Take one of the two blocks out.
