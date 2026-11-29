---
name: brood-parasite-check
description: Lay one marked canary record (a future timestamp, a duplicate, a NaN, a banned source - anything a guard exists to stop) inside a TEMP COPY of a scheduled job's real input, run the job there next to a clean control copy, and report FIRED (the guard refused it and the canary id reached no output), LEAKED (the id was written somewhere downstream), SILENT (dropped with no alarm), INCONCLUSIVE (the refusal text appears even without the canary) or CONTROL-FAILED; the original input folder is hashed before and after and nothing is installed into any scheduler. Use this whenever Max asks whether the live guards of the hourly or nightly job still fire on real data, after a pipeline or guard edit, before trusting a forward record a job writes, or when "the guard is there" has only ever been tested on a fixture. Pairs with gate-registry and plant-the-bug.
---
# brood-parasite-check

Catalogue name: `brood-parasite-check` (row 20 of CATALOG_JUDGED.md, 2026-10-16).

## The problem
The cuckoo lays its egg in a real nest and the host raises it unless it spots the fake. The Autotrade ground-truth
note (verified 2026-10-10) says only the hourly job actually runs and its guards are never tested live; the guard
tests that exist run on small fixtures. A guard can pass every fixture and still miss a bad row in the real input
(another file format, a CRLF file, a field the fixture never had). The 2026-10-16 catalogue judgement rated this
High. This tool tests the guard against the REAL input without touching it: copy, lay the egg, run, look.

## Procedure
1. Pick the guard and the bad record it exists to stop. Write it as one line containing `{ID}`.
2. Pick the job command, with `{ROOT}` where the data folder goes and `{PY}` for this Python, and the regex the guard
   prints when it refuses.
3. Run. The job runs twice in two temp copies: CONTROL (as-is) and CANARY (one line added, CRLF kept).
4. Read the verdict. FIRED -> the guard works on real data today. LEAKED -> the egg hatched: the id is in an output
   file (named); fix the guard first. SILENT -> the row vanished without a message; decide whether a silent drop is
   acceptable and say so in the guard. INCONCLUSIVE -> your refusal regex matches clean runs; make it specific.
5. Record the verdict and canary id in the receipt. The tool never edits the real folder and never registers,
   schedules or starts anything.

## The tool (example output is illustrative, not a recorded run)
```
python brood.py --input-dir C:\Autotrade\tv-forward\data --file ticks.jsonl --canary "{\"ts\":\"2099-01-01T00:00\",\"id\":\"{ID}\"}" --cmd "{PY} score.py --data {ROOT}" --refusal "future timestamp"
canary_id            CANARY-3f9a1c0b77de
control_rc           0
canary_rc            0
control_fired        False
canary_fired         True
leaks                []
original_untouched   True
VERDICT FIRED
python brood.py --selftest
```
Exit codes: 0 FIRED, 2 LEAKED, 3 SILENT, 4 INCONCLUSIVE, 5 CONTROL-FAILED. A job that needs paths outside
the copied folder must take them as arguments; otherwise it reads the live files and the check is not isolated.

## Proof
Selftest 8/8: a guarded job FIRES, the original folder is unchanged, a leaky job is LEAKED naming out.json, a quiet
drop is SILENT, an always-printed refusal is INCONCLUSIVE, a job that fails clean is CONTROL-FAILED, the egg keeps
CRLF and lands at the asked line, a canary without `{ID}` is refused.
Planted 4, caught 4 (leak branch removed, INCONCLUSIVE branch removed, CRLF forced to LF, the injected input file
counted as a leak).

## Pairs with
gate-registry (proves the gate on its own planted fault), plant-the-bug, trap-street (proves a report came from a
dataset), live-root-pollution-guard, heartbeat-ledger.

## Provenance
- skill-foundry dry run 2026-10-16: `brood-parasite-check: PASSES ALL GATES` (metaphor BUILD; no collision).
- Source: CATALOG_JUDGED.md row 20; CROSS_POLLINATION_SKILLS_2026-10-13.md line 68 (`brood-parasite-check`).
