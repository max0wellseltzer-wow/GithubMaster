---
name: reproduce-before-rejudge
description: "Re-judge a saved result (a p-value, verdict, receipt or backtest number) with a new null, method or data in two steps - first rerun the ORIGINAL method today and prove it reproduces the saved numbers within a stated tolerance (expect lines beside got lines), and only then swap the ONE component under test. A rerun that does not reproduce is not like-for-like and must not be judged. Ships reproduce_check.py, which compares keyed numbers from a JSON receipt or key = value output. Use this whenever re-scoring, re-testing or re-judging an old result, when a null or statistic is replaced, when Max asks 'does the old verdict still hold?', 'rerun it with the fixed null', 'is this comparison fair?'. Paper-only research. Pairs with self-attacking-referee (null_audit_sweep.py), receipt-report, numbers-pass and measure-first."
---
# reproduce-before-rejudge

## The problem (2026-10-16, transcript 4443f5bc lines 4964-4981, 02:05Z)
The 2026-10-10 stock scan said p=0.080. After the per-stock null was found to call luck an edge on clustered days
(self-attacking-referee's null_audit_sweep.py), the scan was re-judged with a date-blocked null. The first re-scan printed `mean_trade 0.0024997`
beside `observed_fixed_hold_mean 0.0023855`: the rerun was computing a different statistic from the saved one, so its
new p-value compared two different things. A second script had to be written ("Like-for-like re-judgment ...
expect: p_per_stock near the original 0.080 (same test, 1000 reps); p_blocked higher" - rescan_block2.py), and the
heavy 27-30 minute scan ran again. Proving step 1 first would have caught the mismatch in the first minute.

## Procedure
1. **Write down what the saved result says** (the receipt JSON, or the printed `key = value` lines) and which keys
   must reproduce: the statistic, the count of trades/events, the original p-value.
2. **Set a tolerance per key before running:** exact for counts and deterministic means; for a p-value from R random
   reps, about 2*sqrt(p(1-p)/R) (0.080 with 1000 reps: about 0.017, use 0.02).
3. **Step 1: rerun the original method unchanged** on today's data (save its per-item data so step 2 need not
   rerun the heavy part - rescan_block2.py pickles it). Run `reproduce_check.py saved rerun`.
4. **REPRODUCED** -> step 2: swap exactly ONE component (the null) and report old and new side by side.
   **NOT_LIKE_FOR_LIKE** -> stop. Find why (different statistic, data revised, universe changed) before any verdict;
   say so in the report rather than quoting the new p-value.
5. Report: the expect/got lines of step 1, then step 2's numbers, each beside the original.

## The tool
```
python reproduce_check.py receipt.json rerun.txt --tol-key scan.p_per_stock=0.02
expect: scan.mean_trade = 0.0024997
  got:  scan.mean_trade = 0.0023855   MISMATCH (tol 1e-09)
...
VERDICT: NOT_LIKE_FOR_LIKE - 1 key(s) differ; do not judge the new method against the saved result ...
python reproduce_check.py receipt.json rerun2.txt --tol-key scan.p_per_stock=0.02    -> VERDICT: REPRODUCED (exit 0)
python reproduce_check.py --selftest
```
Inputs: JSON (nested keys flattened to dotted names) or text with `key = value` / `key: value` lines (CRLF fine).
`--tol` (absolute, default 1e-9), `--rtol`, `--tol-key KEY=TOL` (repeatable), `--keys a,b` to compare only some.
Keys only in the rerun print as EXTRA (step 2's new numbers) and do not fail.

Selftest 6/6: the 10-15 mismatch replayed (0.0024997 vs 0.0023855 -> NOT_LIKE_FOR_LIKE), a matching CRLF rerun with
the p-value inside its key tolerance -> REPRODUCED, EXTRA keys, MISSING keys, relative tolerance, and the CLI exit
code. Planted 1, caught 1 (a tolerance that swallows a real difference).

Pairs with self-attacking-referee's null_audit_sweep.py (which old verdicts need re-judging), receipt-report, numbers-pass and measure-first.
