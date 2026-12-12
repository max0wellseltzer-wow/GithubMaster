---
name: module-rent
description: Charge every check, guard or gate rent in catches - from run receipts (one JSONL row per use with outcome caught, clean or error and optional seconds) count each check's catches per rent period of P uses and label it PAYING (caught something in the latest period), EXPIRING (one empty period), EVICT (two empty periods in a row, a retire candidate never deleted by the tool), NEW, or UNPROVEN when a gate-registry file shows no ARMED proof that it can go red at all, with total cost and seconds per catch. Use this whenever Max asks which checks earn their keep, which guards never fire, why check_all is slow, what can be retired from a pipeline or precommit, or in a monthly audit of the guard set. Pairs with gate-registry, vestigial and skill-retire.
---
# module-rent

Catalogue name: `module-rent` (row 122 of CATALOG_JUDGED.md; SKILLS_FROM_THIS_SESSION.md "Audit skills and
modules for catches against cost", plan SKM06 and SKM13).

## The problem
Checks accumulate and none ever leaves: each was added after a scar, each costs seconds on every run, and nobody
counts what it catches. The 2026-10-16 judgement rated this Medium-high - it "puts a price on gates that never catch
anything". demand-scan counts how often a skill is ASKED for, library-vitals counts skills, vestigial finds code
nobody calls; none counts a running check's catches against its cost. A check that never catches is either
guarding something that cannot happen any more or blind - and only a planted-fault proof tells which.

## Procedure
1. Make each check append a receipt row per use: `{"check": ..., "ts": ..., "outcome": "caught"|"clean"|"error",
   "seconds": ...}` (a wrapper in the check runner is enough).
2. Run `rent.py receipts.jsonl --proven gates.json`. Pick the period P to match how often the check runs (20 uses of
   an hourly check is a day).
3. UNPROVEN first: prove it with gate-registry. A DUD is blind, not quiet - fix or drop it.
4. EXPIRING: look at what it guards; is the threat gone? EVICT: propose retirement in the decision brief (the tool
   never deletes). PAYING with a huge seconds-per-catch: move it to a slower cadence.

## The tool (example output is illustrative, not a recorded run)
```
python rent.py receipts.jsonl --period 20 --proven gates.json
check                         uses  catch  err      sec  s/catch  last catch         status
future-ts-guard                480      3    0     12.0      4.0  2026-10-15T09:00   PAYING
dup-tick-guard                 480      0    0    960.0        -  -                  EVICT
plant-proof-missing            120      0    0      3.1        -  -                  UNPROVEN
period 20 uses; 2 check(s) EVICT or UNPROVEN
python rent.py --selftest
```
Exit 1 when any check is EVICT or UNPROVEN. Rows are sorted by `ts`, so the receipt order does not matter.

## Proof
Selftest 10/10: PAYING, EXPIRING after one empty period, EVICT after two, NEW under one period, a catch in the
unfinished tail keeps PAYING, an old catch does not pay today's rent, cost totals and seconds per catch, receipt
order irrelevant, gate-registry DUD/absent -> UNPROVEN, boolean `caught` accepted.
Planted 5, caught 5 (any catch ever pays, two periods without checking the earlier one, unsorted rows, tail ignored,
NEW only at zero uses).

## Pairs with
gate-registry (the ARMED proofs it reads), vestigial (unused code), skill-retire (retiring), demand-scan (demand for
skills), swiss-cheese (which gates are the only ones that catch a given fault - never evict those blindly).

## Provenance
- skill-foundry dry run 2026-10-16: `module-rent: PASSES ALL GATES` (metaphor BUILD; no collision).
- Source: CATALOG_JUDGED.md row 122 (PARTIAL: demand-scan, library-vitals, vestigial); C:/Autotrade/plans/tv_blend_v3_raw/SKILLS_FROM_THIS_SESSION.md line 18.
