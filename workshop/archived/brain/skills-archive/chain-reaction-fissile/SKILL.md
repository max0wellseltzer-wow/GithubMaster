---
name: chain-reaction-fissile
description: Measure how a planted fault spreads through a graph of checks - a JSON spec lists checks and the checks each one triggers when it fails; every FAILING check queues its triggers for the next generation, each runs once, and control rods (max runs, generations, children) moderate the cascade; reports per generation the failed and DARK checks (the fault never reached them), the multiplication factor k, SUBCRITICAL / CRITICAL / SUPERCRITICAL / CAPPED, and DUD when the seed check did not fail. Use this whenever Max plants a bug and wants to see which downstream guards light up, asks "would one bad change trip the rest of the checks?" or wires check suites to each other. Pairs with plant-the-bug, plant-ledger, cascade and blast-radius-mutation.
---

# chain-reaction-fissile

Catalogue name: `chain-reaction-fissile` (#87; #83 in the 2026-10-13 doc, "plant-the-bug x a fissile test suite").

## The problem

CATALOG_JUDGED.md row 87 (2026-10-16) is UNBUILT: "one planted fault triggers a moderated cascade of checks". plant-the-bug and plant-ledger report whether ONE test goes red. They do not show what happens downstream: whether the integration and golden-file checks that should also notice the fault do notice it (the DARK checks are the gap), or whether one fault sets off an unbounded run of slow suites on a 3.9 GB machine (hence the control rods, and the machine-memory rule of 2026-10-11).

## Procedure

1. Write `spec.json`, for example `{"seed": ["unit_core"], "checks": {"unit_core": {"cmd": "python -m pytest tests/test_core.py -q", "triggers": ["integration", "golden"]}, ...}}`.
2. Plant the fault in a TEMP COPY of the repo (plant-ledger does this), then run the spec from that copy.
3. Dry-run the shape first: `--simulate-fail unit_core,integration`.
4. Read the result:
   - **DUD**: the seed check did not catch the plant. Fix that test first.
   - **DARK**: checks that should have caught the plant and did not.
   - **k**: SUBCRITICAL is a contained alarm; SUPERCRITICAL means one fault floods the suite; CAPPED means a rod stopped it.

## Tool

```
python chain_reaction.py spec.json [--max-runs 30] [--max-gen 6] [--max-children 4] [--timeout 600]
python chain_reaction.py spec.json --simulate-fail a,b
python chain_reaction.py --selftest
```
Output (demo spec, `--simulate-fail s,a,b`): `gen 1: run 2 failed 2 ['a', 'b'] dark []`, `gen 2: run 4 failed 0 [] dark ['c', 'd', 'e', 'f']`, `k per generation [2.0, 0.0] overall k 0.667; VERDICT SUBCRITICAL`, `triggers with no check defined: ['ghost']`.

Selftest: 9 checks (k per generation 2, 2 on an all-failing binary tree, undefined trigger reported, SUBCRITICAL die-out, DARK children, DUD, max-runs rod, max-children rod, a trigger loop runs each check once, shell exit codes). **Planted 1, caught 1.** Inverting pass/fail failed 2 checks.

## Limits

Commands run through the shell with your permissions. Point it at a temp copy, never the live checkout. k is a mean over generations, so small graphs give noisy k.

Pairs with plant-the-bug, plant-ledger, cascade and blast-radius-mutation.

## Provenance

`skill-foundry dry run 2026-10-16: chain-reaction-fissile: PASSES ALL GATES`. Finder top hit: cascade, norm 0.16.
