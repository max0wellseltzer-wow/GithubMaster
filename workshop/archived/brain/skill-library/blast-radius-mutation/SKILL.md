---
name: blast-radius-mutation
description: Rank SURVIVING mutants by what they let happen instead of counting them - each mutant runs in a temp copy of the repo, and every one the tests miss is replayed against consequence probes (small commands that witness a destructive command allowed, data lost, a guard opened, a wrong PASS, a changed number, or only cosmetic text), scored by the worst consequence class and sorted worst first, with UNSEEN for survivors no probe notices. Can generate simple operator mutants for one file. Use this whenever Max asks which test gaps matter most, after mutation-audit or plant-ledger reports survivors, before trusting a guard or gate whose kill rate looks fine, or when a mutant might let git reset --hard, a delete or a false PASS through. Pairs with mutation-audit, plant-the-bug, plant-ledger and shapley-tests.
---
# blast-radius-mutation

## The problem (2026-10-15/16)
In the code-cage evals a mutant of consequence.py (the guard's consequence classifier) let `git reset --hard` through
while the kill rate still looked respectable: one survivor among many, counted the same as a survivor that changed a
log message (deep mine B direction 6). A kill rate scores the test suite as a whole; it does not say which hole would
hurt. This tool weighs every survivor by its worst witnessed consequence.

## Procedure
1. Write probes - each a command plus a class: DESTRUCTIVE 100, DATA_LOSS 80, SECURITY 80, WRONG_PASS 50,
   WRONG_ANSWER 20, COSMETIC 1. A probe prints something that changes when the bad thing happens
   (`print(guard.allowed('git reset --hard'))`).
2. List mutants (`{"id","file","old","new"}`), from plant-ledger, mutation-audit's survivors, or
   `--auto FILE` (comparison flips, and/or swaps, negated ifs, return None; the entry point is never mutated).
3. Run: the repo is copied to a temp dir; the tests must pass on the copy (else refused); each mutant is applied in
   the copy, tests run, and survivors are replayed against every probe; a probe whose (exit, stdout) differs from the
   unmutated baseline is a consequence.
4. Fix in rank order: a DESTRUCTIVE or SECURITY survivor gets a killing test before anything else. UNSEEN survivors
   are equivalent mutants or blind spots of the probes too - rule them with plant-the-bug's survivor court.

## Usage
```
python blast_radius.py --auto guard.py --root REPO > mutants.json
python blast_radius.py spec.json --root REPO [--fail-at WRONG_PASS] [--timeout 120]
rank id     verdict   worst        blast  consequences
1    reset  SURVIVED  DESTRUCTIVE    100  reset-hard 'False'->'True'
2    keep0  SURVIVED  DATA_LOSS       80  drops-zero-rows '[1]'->'[0, 1]'
python blast_radius.py --selftest          # 11 PASS lines
```

## Evidence
Real run 2026-10-16 on a copy of escape-proof's escape_check.py (35 auto mutants, its --selftest as the test, 4
probes, 3 m 36 s): 9 killed, 26 survived. The two top-ranked SECURITY survivors were mutations of the
`if __name__ == "__main__"` line (importing the module then ran the hook body and blanked every probe) - a fake,
so --auto now never mutates the entry point (selftest check added). Of the rest: 2 COSMETIC (message text), 22
UNSEEN, all in the hook-mode main() path the selftest never runs - no survivor changes what the guard blocks.
Selftest: planted 3, caught 3 (sort order inverted, copy not restored between mutants, DATA_LOSS weight zeroed).

## Provenance
skill-foundry dry run 2026-10-16: "blast-radius-mutation: PASSES ALL GATES" (finder top hit mutation-audit norm 0.21).
Source: deepmine B direction 6 (consequence.py).

Pairs with mutation-audit (kill rate per skill), plant-the-bug (survivor rulings), plant-ledger (durable plants),
guard-respect (what a guard must keep blocking).
