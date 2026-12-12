---
name: commons-grazing
description: Treat the machine's RAM as a shared pasture and blame each memory crunch on whoever overgrazed it - from timed snapshots of memory per owner plus free memory (process-owner-map --json files or a JSONL), compute each owner's fair share (free + used - floor) / n, find the crunches where free memory fell under the floor, split each deficit among the owners in proportion to their excess over the fair share, mark a crunch OVERSUBSCRIBED when every owner is above its share (too many herds, no single culprit), and label owners GRAZER, CO-GRAZER or FAIR over the whole series. Use this whenever Max asks who is eating the memory, why builds or the nightly ran out of RAM, whether one session or job is the problem or there are just too many, or before deciding which session should stop or wait. Pairs with process-owner-map, memory-gate and shapley-potluck.
---
# commons-grazing

[IMAGINED] The pitch: the tragedy of the commons. Every herder gains by adding one more cow; the pasture pays. A
memory crunch on a shared machine is the same shape - each session's builder is cheap for that session, the
machine pays - and the useful question is the herdsman's court's: who grazed beyond their share, or were there
simply too many herds?

[REAL] The mechanism: the workspace runs on 3.9 GB RAM with 4 CPUs, shared by up to four Claude sessions, their
builders and the nightly (memory machine-memory-limit: cap builders at 3-4). In a crunch (free < floor F) with
n owners using u_i, fair share f = (free + sum u - F) / n, and the excesses max(0, u_i - f) add up EXACTLY to the
deficit F - free, so blaming by excess is a full, conservative split. Live run 2026-10-16 09:20Z (three
process-owner-map snapshots, floor 500 MB): 2 crunches of 83 and 7 MB; session 11184 led both (30% of blame),
services 29%, session 7904 19% - a SHARED crunch, not one runaway job. The first live run also exposed a
process-owner-map bug (Claude's own processes showed as OTHER:cmd.exe), fixed there.

## Procedure
1. Take snapshots over the period that hurt: `owner_map.py --all --json > snapN.json` each few minutes (or log a
   JSONL of {"t", "free_mb", "owners"}).
2. Run with the floor you need free (machine-memory-limit suggests 500 MB).
3. Read the crunch lines, then the verdicts. GRAZER: ask that owner (mailbox-post) or let memory-gate hold new
   work. OVERSUBSCRIBED crunches mean the cure is fewer concurrent owners, not one culprit.
4. Never stops a process itself.

## Tool
```
python commons_grazing.py snap1.json snap2.json snap3.json --floor 500
  commons-grazing: 3 snapshots, floor 500 MB free, 2 crunches (0 oversubscribed - every owner above its fair share)
    crunch 2026-10-16T09:20:48  deficit 83 MB  fair share 107 MB  blame: SESSION:11184 25, OTHER:services.exe 24, ...
    GRAZER    SESSION:11184            blame      27 MB  share 30%  led 2
python commons_grazing.py ram.jsonl --floor 800 --json
python commons_grazing.py --selftest        # 10 PASS lines, SELFTEST OK
```
Exit 0 no crunch, 1 a crunch, 2 bad args.

## Closest live skill and why this differs
Metaphor gate: BUILD (no skill covers >= 50%); finder top hit capillary 0.19. shapley-potluck shares credit for a
joint result among contributors by marginal contribution; memory-gate waits for free RAM. Neither attributes a
shortfall below a floor to over-share usage across a time series of crunches.

## Proof
Selftest 10/10. Planted 8, caught 8 (fair share ignores the floor; blame by usage not excess; crunch test inverted;
oversubscribed on any instead of all; grazer rule off; owner_map KB not converted; snapshots unsorted; exit 0 on
a crunch).

## Provenance
skill-foundry dry run 2026-10-16: `commons-grazing: PASSES ALL GATES (dry run - nothing created)` (top finder hit
capillary norm 0.19). [REAL: memory machine-memory-limit.md - 3.9 GB shared by builders and live jobs]
[IMAGINED: the tragedy of the commons as the framing]

Pairs with process-owner-map, memory-gate, shapley-potluck, session-roster.
