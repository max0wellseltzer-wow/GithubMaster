---
name: finder-tries-counter
description: Count every configuration a finder evaluated across all its result files (a glob plus the keys that make a config's identity), then deflate the reported best Sharpe against the whole family of tries via deflated-sharpe and show the tries the best claims against the tries actually run, paper-only research. Use this whenever Max asks how many things we really tried, whether a finder's best survives the full count, or if evaluate.py counts its own tries. Pairs with deflated-sharpe, pbo-overfit and winners-curse.
---

# finder-tries-counter

Mined evidence: autotrade-strategy-state.md lists "evaluate.py counts its own tries" as an open hole. `tv-tests/harness/evaluate.py` takes `trials=K` from its caller, so the family-wide bar is only as honest as the number someone types. This tool counts K from the result files themselves, across every session that wrote one. This is paper-only research: it reads result files and never trades.

## The tool (ships with this skill)

`tries_counter.py` is pure stdlib and imports deflated-sharpe (`_sr0_for`, `psr`, `break_even_trials`). Selftest has 9 checks, including:
- a planted known answer: 72 evaluations that are 51 distinct configs across 3 overlapping sessions plus a JSONL file;
- unscored tries that still count;
- a planted non-JSON file that is refused;
- a missing identity key that is refused.

```
python tries_counter.py "RESULTS/**/result_*.json" --key strategy,asset,plan.tf
python tries_counter.py "ledger/*.jsonl" --key candidate,root --metric sharpe --claim-keys trials,k
python tries_counter.py GLOB --key ... --n-obs 1500 --ppy 8760        # adds DSR (Sharpes annualised hourly)
python tries_counter.py --selftest
```

- **Rows**: one row per JSONL line, or for JSON the longest list of dicts that holds the metric. Identity keys are dotted. A key missing from a row is looked up in the file's top-level document, which is how `plan.tf` works.
- **Counts**:
  - evaluations: every row;
  - distinct configs: the honest number of tries;
  - unscored: configs with no finite metric, which are still tries;
  - claimed: the trial count the best row or its file recorded (`trials`, `n_trials`, `k` or `tries`).
- **Haircut**: SR0 is the expected best Sharpe of N skill-less configs at the observed cross-config variance, in the same units as the metric. It is computed at N = claimed and at N = actual. With `--n-obs` (and `--ppy` for annualised Sharpes) the tool also prints the DSR at both counts and the break-even number of tries.

Real run, 2026-10-16, read-only on C:\Autotrade\reports\real_kraken_lab_2026-10-10\result_{1h,1w}.json:
- 32 evaluations, all distinct (8 strategies x 2 assets x 2 timeframes).
- The best is vol_calm_uptrend on BTCUSD.kr at 1h, with Sharpe 6.52 from 4 trades. Its file claims k = 16, but 32 configurations were actually run.
- SR0 rises from 4.73 at the claimed 16 to 5.51 at the actual 32, so the best clears the true-count noise ceiling by only +1.01.
- The result files do not record bar counts, so no DSR was claimed.

A second pass, over the ingested algo-lab ledgers (keyed by candidate and root, with synthetic random-walk roots), counted 268 evaluations of 134 distinct configs, 17 of them unscored. None of those rows records a trial count.

## Uses and limits

- The count is only as complete as the files the glob finds. Tries that were never written to a file stay invisible, so say that next to the number.
- The identity keys decide what counts as "the same config". If a parameter is left out of `--key`, real tries are merged together and the count comes out low.
- SR0 assumes roughly independent tries. Heavily correlated configs overstate the haircut, so pbo-overfit is the complementary check.
- Sharpe units must match across the files, since mixing per-trade and annualised Sharpes makes the variance meaningless.
