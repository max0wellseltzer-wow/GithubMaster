---
name: plant-ledger
description: Keep planted-bug specs as a durable manifest (file, old text, new text, test command) instead of scratch JSON that vanishes, sweep every plant in a TEMP COPY of the repo (the target is never touched) with verdicts KILLED / SURVIVED / MISSING / TIMEOUT / BASELINE_RED, append each sweep to a hash-chained ledger, and enforce a ratchet - a manifest's kill count may only rise and a plant once killed may never survive again. Also checks read-only which old texts no longer match. Use this whenever Max asks to re-check old planted bugs, to land the plants from a scratchpad, to run a weekly plant sweep, after refactoring a file that has plants, or when "N planted bugs killed" must stay true over time. Pairs with plant-the-bug, mutation-audit, blast-radius-mutation and shapley-tests.
---
# plant-ledger

## The problem (2026-10-16)
Deep mine C found 59 planted-bug specs for 11 tools (backup_small, bus, nightly, doctor, claimed_numbers,
charge_screens, market_structure, precheck, score_report, rot_watch, windows-port-audit) living only in the
d7d9593f scratchpad - the evidence behind every "N planted bugs killed" line of 10-12/13. Main's
experiments/plants/ held four. A claim with no re-runnable plant decays silently: the code moves, the old text stops
matching, and nobody notices that the plant no longer runs. plant-the-bug runs plants once, in place, with restore;
nothing kept them, swept them in a disposable copy, or refused a falling kill count.

## Procedure
1. Import the bare plant lists into one manifest (ids assigned per source file, one test command per file):
   `python plant_ledger.py import a_plants.json b_plants.json --test "{python} -m pytest -q tests/test_a.py" --out plants.manifest.json`
   then edit the per-file test commands in "tests".
2. Read-only check first: `python plant_ledger.py check plants.manifest.json --root REPO` lists MISSING (old text gone)
   and AMBIGUOUS (matches more than once - only the first is planted) plants. Fix those specs; never drop one.
3. Sweep: `python plant_ledger.py sweep plants.manifest.json --root REPO --ledger plants.ledger.jsonl`.
   The repo is copied to a temp dir; each plant is applied there (byte exact, CRLF tolerant), the file's test runs in
   the copy, the copy is restored, and the copy is deleted at the end.
4. Read the verdicts. SURVIVED goes to plant-the-bug's survivor court (missing test / weak assertion / equivalent).
   BASELINE_RED means the unplanted copy already fails - fix that before judging anything.
5. The ledger line is chained (prev sha); `show` verifies the chain. A sweep that kills fewer than the best earlier
   sweep, or lets a previously killed plant survive, prints RATCHET BROKEN and exits 2.

## Usage
```
python plant_ledger.py import *_plants.json --test "{python} -m pytest -q" --out rescued.json
python plant_ledger.py check rescued.json --root C:\Autotrade
python plant_ledger.py sweep rescued.json --root REPO --ledger plants.ledger.jsonl [--timeout 300]
python plant_ledger.py show plants.ledger.jsonl
python plant_ledger.py --selftest          # 11 PASS lines
```
Exit: 0 all killed, 1 survivors/missing/timeouts, 2 ratchet broken or bad input.

## Evidence
Real run 2026-10-16 (read-only `check` against C:\Autotrade): the 12 rescued d7d9593f files import as 51 plants over
11 files; 49 still match exactly once, 2 are MISSING (cs_plants-4 in tools/nightly.py, sr_plants-2 in
tools/score_report.py) - the same two moves deep mine C counted by hand. Selftest: planted 3, caught 2 on the first round (a ratchet that ignored regressions survived because the only test case also lowered the count); a same-count swap check was added and the rerun caught 3 of 3 (verdict
inversion, ratchet ignoring regressions, baseline-red judged as KILLED); see _evidence/plant_all.py.

## Provenance
skill-foundry dry run 2026-10-16: "plant-ledger: PASSES ALL GATES" (finder top hit branch-file-copy norm 0.24 vs 0.6).
Source: deepmine C 1.1 and direction 1; rescued d7d9593f/*_plants.json, rot_cases.json.

Pairs with plant-the-bug (rules for writing plants and ruling survivors), mutation-audit (automatic mutants),
blast-radius-mutation (rank survivors by consequence), shapley-tests (which test kills what).
