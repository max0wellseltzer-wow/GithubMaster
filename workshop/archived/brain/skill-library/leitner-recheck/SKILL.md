---
name: leitner-recheck
description: Re-verify standing claims on a spaced schedule the way language learners review flash cards in Leitner boxes - every claim has a command that checks it; a pass moves it up a box and it waits longer (1, 2, 4, 8, 16, 32 days by default), a fail drops it to box 1 and it is due tomorrow; state is replayed from an append-only JSONL log (backdated rows refused), due lists NEW and overdue checks, run executes the due commands (no shell) and records the results. Use this whenever memory facts, ground-truth claims, receipts or "this still holds" statements need periodic re-checking without re-running everything every session, when Max asks what we have not re-verified lately, or at session start to spend a small check budget where claims are least trusted.
---
# leitner-recheck

## The problem
[IMAGINED] Leitner boxes space flash-card reviews: cards you know come back rarely, cards you miss come back
tomorrow. [REAL] This workspace re-learns the same facts every session: the memory index points at "ground truth
verified 10-10", receipts go stale, a decision row is removed (D160 removed D70) while other rows still cite it.
Re-running every check every session wastes the small machine; never re-running lets claims rot. The first real run
(2026-10-16) registered three read-only checks: `origin/main exists` and `skill-health's documented commands match`
passed (box 2, next in 2 days); `DECISIONS.md cites no phantom decision` FAILED (cross-cutting-check finds D70, D89,
D90 cited but undefined) and is due again tomorrow.

## Procedure
1. Write a checks JSON: id -> {cmd: argv list ("python" means this interpreter), claim: one line}. Exit 0 = the claim
   holds. Read-only commands only.
2. At session start: `due` (cheap), then `run` - it executes only what is due and appends results.
3. A failed check is a finding to fix, not just a reschedule; it comes back daily until it passes.
4. Never edit the log; corrections are new rows (backdated rows are refused).

## Tool
```
python leitner.py due _work\leitner_log.jsonl --checks _work\leitner_checks.json
  NEW   box 1  autotrade-origin-main-exists     never checked
python leitner.py run _work\leitner_log.jsonl --checks _work\leitner_checks.json
  PASS  autotrade-origin-main-exists     -> box 2  C:/Autotrade has an origin/main ref
  FAIL  decisions-conformable            -> box 1  DECISIONS.md cites no phantom or later-defined decision
python leitner.py record log.jsonl --check my-claim --result pass
python leitner.py --selftest       # 11 PASS lines
```
Exit 0 nothing due / every run check passed, 1 something due / a check failed, 2 bad arguments.

## Proof
Selftest 11/11. Planted 6, caught 6 (`_work/p_leitner.json`: fail keeps box, box cap, interval per box, backdating,
due boundary, log order).

## Provenance
skill-foundry dry run 2026-10-16: `leitner-recheck: PASSES ALL GATES (dry run - nothing created)` (top finder hit
long-job norm 0.29). metaphor-to-algorithm: `BUILD (no skill covers >= 50% of the algorithm query)`; closest long-job
(coverage 0.34) - it supervises running jobs, it does not schedule re-verification; lysogen-guard (0.28) waits for a
trigger, it does not space reviews by track record. OUT THERE extra: pitch [IMAGINED], mechanism and run [REAL].

Pairs with memory-gate, cross-cutting-check, built-not-wired and lysogen-guard.
