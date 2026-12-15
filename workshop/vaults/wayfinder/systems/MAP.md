# Map: systems

Made 2026-12-13 by workshop/build/makeGHM.py. How a map works: workshop/vaults/wayfinder/VAULT.md.

## Destination

every routine sessions repeat by hand runs as code with a small model only at judgment points, each kept only with a bench number

Done when each ticket below is closed: built as a piece in the `systems` stack with a bench row showing fewer
model tokens than a session doing the routine by hand, as right; or closed with the reason it did not pay.
Check: `python -B workshop/build/makeGHM.py frontier systems` lists nothing open.

Where it came from: 192 session cards (workshop/vaults/sessions/cards) mined 2026-12-13 for routines done by hand
again and again (gate 71 cards, CI/PR watching 50, PR merge/ready 50, handoffs 49, commit after a nag 42, conflicts
34, PC commands 34, re-runs 17, relaying facts 16, start size 12).

Waves (each a fresh session; start one with `python -B workshop/build/makeGHM.py prompt systems NN`):
- wave 1 (2026-12-13): hookkit.ask, breath.ship, this map.
- wave 2: 01 shared-ask, 03 card-writer, 04 preflight.
- wave 3: 05 claim-check, 09 pc-commands, 10 start-meter, 11 fact-board.
- wave 4: 06 recipe-compiler, 07 error-to-rule, 08 sweep-lessons.
- wave 5: 02 and a bench row for every built system; drop what does not pay.

## Notes

- Tickets: `NN-<slug>.md` beside this file, made with `python -B workshop/build/makeGHM.py ticket systems <slug> "<question>" --type <type>`.
- What can be worked now: `python -B workshop/build/makeGHM.py frontier systems`.
- Settled with Max while charting (2026-12-13): "build in waves and start new sessions each wave using a handoff that
  is easily copy and pasted. And in the standard savable handoff format GHM uses." On where a system stops: "It
  should actually stop any and every time you feel motivated and inspired to ask for my input". So every system
  ends in READY / WAITING / STOP, and STOP is where Max is asked; nothing merges on its own.
- A model only at judgment points, through hookkit.ask (haiku; GHM_ASK_MODEL to change it). Sonnet only where a
  bench shows haiku fails. Learning loops propose; Max approves any new rule.

## Decisions so far

- [05-claim-check](05-claim-check.md): built as claims.numbers (no model), calibrated 2 of 32 sent back
- [10-start-meter](10-start-meter.md): cache_probe --by-folder: start size per repo from transcripts
- [11-fact-board](11-fact-board.md): exists: memory.py add facts (+ bus.py on one PC); nothing built
- [03-card-writer](03-card-writer.md): built card.py (cache.handoff): facts by code, one haiku call for title/status/Done/Left/Ideas/Lessons; 10-card diff check needs transcripts not in the cloud (wave 5)
- [01-shared-ask](01-shared-ask.md): judge_check.ask and count.sent moved onto hookkit.ask (+more= flags); leanp/flow/recall_probe left: whole sessions, not one call
- [04-preflight](04-preflight.md): built breath.preflight (systems stack): code search + one haiku call; 7 of 10 UNDONE items agree with hand check, 2 closed-unmerged PRs said NEW
- [06-recipe-compiler](06-recipe-compiler.md): built recipe_bash.py propose (no model): a run of 2-6 commands in 3+ sessions/recipes -> proposed .sh + slash command in .git/recipe-proposals naming its sessions
- [07-error-to-rule](07-error-to-rule.md): allergistGHM --propose: each 3+-session error becomes one unticked rule line with evidence in .claude/rule-proposals.md; fix from the error atlas; --word asks the small model; nothing applied without Max's tick
- [08-sweep-lessons](08-sweep-lessons.md): collect.py --lessons: word-pair groups of card Lessons, haiku names them, 5+ session groups proposed in LESSONS.md (10 found, none applied)
- [09-pc-commands](09-pc-commands.md): built guide.pc (systems stack): steps to one-line PowerShell 5 commands, each Set-Location + .git check; Unix forms, && ||, home folder, multi-line, quoting handled; selftest
- [02-ship-cycle](02-ship-cycle.md): breath.ship kept: 3/3 runs as right, -25% to -40% model tokens against shipping by hand (sonnet)
