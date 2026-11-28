type: result (follows 22-cards; Max 2026-11-27: "apply and save all discovered upgrades", 7-88 new stackables,
12-111 GithubMaster blessings; his answers: a blessing is a repo-wide default; test low effort and no thinking on
hard coding first, apply what survives, "maybe a hybrid that is the best of both"; proof bar: selftest + measured)
status: open (7 stackables built and proven, 12 blessings written; applying them to GithubMaster's own settings was
refused by the permission check twice: Max runs one command, below)
files: `23-hard/` (hard.py, fixture/, hard.tsv)

# 23-hard: the hard-coding decider, the hybrid, 7 stackables, 12 blessings

**GOAL ANCHOR:** "Cut a long multi-session project's billed tokens by more than 50% against bare, with answers still
right, proven 5 v 5."

## The decider (22-cards' next step): does effort low or thinking off lose right answers on hard code?
Task: make a parser meet a long spec (precedence, right-assoc power, short-circuit and/or/if-else that must not
evaluate the dead branch, chained comparisons, error positions). 71 hidden tests, never in the work folder; the
fixture's own selftest proves the reference passes 71/71 and the task as given 32/71. Haiku, `claude -p`, 5 a side.
| Arm | Right (71/71) | Median list $ | vs bare | Turns |
|---|---|---|---|---|
| bare | 5/5 | 0.02450 | - | 10 |
| cuts (deny + no skills + 5 tools + lean rule) | 5/5 | 0.01287 | -47% | 3 |
| cuts + effort low | 5/5 | 0.01075 | -56% | 3 |
| cuts + no thinking | 5/5 | 0.01210 | -51% | 4 |
| cuts + low + no thinking | 5/5 | 0.01072 | -56% | 3 |
| the same + escalation (never fired) | 5/5 | 0.00916 | -63% | 3 |
Read: no arm lost an answer, but bare also got 5/5, so the task had no headroom and the floor is not proven.
The last two arms ran the same settings: -56% against -63% is the noise, about 7 points.
Thinking off saved nothing over effort low, so it is dropped from the interactive piece (the hybrid, below).
Rows: `23-hard/hard.tsv`. Six rows were spoiled when I moved the task files mid-race. Three were re-scored from their
work folders and are marked "rescored". Three were run again and are marked "rerun". No other row was changed.

## The hybrid (Max: "best of both worlds")
- Interactive sessions (budget.lean install.py): tool cuts + effort low + lean rule. Thinking is kept on, because it
  cost nothing measurable and covers work the bench has not tried.
- Headless (lean_p.py): the whole cheap stack, then `--check "<command>"`. Only when the check fails is the same
  session resumed once, at effort high with thinking on. Real run: the hard task, check = its tests plus the
  spec's examples, passed on the cheap run for $0.01001 (bare's median $0.02450, -59%), 71/71 hidden.
  The first real run found a fault: `--edit` gave the edit tools without allowing them, so the headless run edited
  nothing and escalated for nothing ($0.04274). Fixed, with a selftest case.

## Stackables built this round (7; each has a selftest and a real run)
| Stackable | Where | Bin | Receipt |
|---|---|---|---|
| budget.lean (hybrid form) | loadout/kits/limit/budget/budget.lean/install.py | SAVES-NEW | 22-cards -72% long; here effort low lost nothing |
| tools.edit (`lean_p.py --edit`) | lean_p.py | SAVES-NEW | hard task -47% with the lean rule; now allows its tools |
| budget.escalate (`lean_p.py --check`) | lean_p.py | OPEN-WITH-DECIDER | works end to end; never needed on this task. Decider: a task where the cheap run fails |
| dupes.hooks | loadout/checks/dupes/dupes.hooks/ | SAVES-NEW | GithubMaster: 6 twin hooks (settings.local.json), ~507 tokens every start, rtk guard twice on every Bash call |
| gate.envsafe | workshop/bench/benchGHM.py selftests() | SAVES-NEW (stops a loop) | pre-fix pieces now fail at the shell, as under the Stop gate; the old bench passed them. On its first commit it caught a third: packet_receipts.py, fixed the same way |
| cache.drift (`cache_probe.py --drift`) | loadout/kits/limit/cache/cache.probe/ | UNMEASURABLE-AS-STATED (a probe; it finds, it does not save) | two "say ok" starts: first difference at character 277 of the env block (the session id in the scratchpad path); ~6,640 tokens written again every start, 23% of it |
| lift.keeper for the hard sheet (`hard.py --selftest`) | 23-hard/hard.py | SAVES-KNOWN (bench hygiene) | proves the reference passes all 71, the task as given fails some, and the self-check passes the reference. The pilot showed why it is needed: case "1._5" had two defensible answers (both arms failed it the same way), so it was dropped |
Tally: SAVES-NEW 4 / SAVES-KNOWN 1 / COSTS 0 / UNMEASURABLE 1 / OPEN 1.

## Blessings (12): `python loadout/blessGHM.py` lists them, `--apply` holds them
ON: deny.unused, deny.skill, effort.low, rule.lean. KEPT-ON: thinking.kept. KEPT-OFF: ctx.off, bg.never,
caps.kept. HEALTH: hooks.twins, hooks.copies, gate.envsafe, meter.right. Each line in blessGHM.py names its receipt.
On this branch: 7 of 12 held. Missing: the 4 ON blessings and hooks.copies (the .claude/hooks trim copy is still the
buggy one in git). In Max's folder hooks.twins is also missing (settings.local.json is local, never committed).
**Not applied:** `blessGHM.py . --apply` writes `.claude/settings.json`; the permission check refused it (the same
refusal as for budget.lean in 22-cards). Max applies them from the GithubMaster folder:
`python loadout/blessGHM.py . --apply`
Then `git add .claude/settings.json .claude/rules/lean.md .claude/hooks/trim_pointer.py` and commit.

## Single point of failure: still the meter, and now the task set
Every saving above is list $ from claude's own total. 22-cards found that reweighting it moved the stack's saving by
at most 2 points, so the meter holds. The new weak spot is the tasks: no arm on any task failed where bare passed, so
"answers still right" is shown only where bare is right too.

## Missing pieces
- A hard task with headroom (bare right about 3 in 10) is still needed; this one was solved 5/5 by bare.
- The Skill deny claims typed /name commands still expand; that is not tested in an interactive session.
- 22-cards: auto memory off was +17% in 3 runs; lean-long turns it off. Untested 5 v 5.

## Next decider
A sonnet-lead task with real headroom, e.g. this fixture plus a second, unrelated bug elsewhere in the folder:
5 v 5, bare against the hybrid (budget.lean + `lean_p --check`). If the hybrid's right count holds and the
escalation fires on some runs, the hybrid is the default; if not, effort.low leaves the blessings.
