# Does tv-lens's surprise scan flag things at the rate it claims?

Answer for Max, 2026-10-18. I only read `C:\Autotrade`. I wrote nothing there and ran nothing there.

## What the scan claims

`tv-lens/lens/scan/surprises.py` `tails()` prints `own_expected = cells_own * 2*tail_pct/100` as "by chance". With
`lens.toml` `tail_pct = 1`, that is **2% of cells**. It turns the gap into an "excess z" with a binomial sd, which
assumes the cells are independent. The cross-section side (`|xz| >= 3`, robust z = median and 1.4826 x MAD) prints a
count but **no expected count at all**. `views.tails_line` adds "features are correlated: the chance line is rough".

The only test is `tests/test_checks.py::test_surprises_come_with_their_chance_baseline`. It asserts
`own_expected == cells_own * 0.02`, which re-checks the formula's arithmetic. It never checks whether 2% is the real
rate when nothing is happening. That is a vacuous test of the claim.

## Which skills, and why

| skill | role here |
|---|---|
| **self-attacking-referee** (lead) | The scan is a detector with a stated false-alarm rate. This skill measures a judge's own false-alarm rate on fake data shaped like the real case, before its verdict counts. That is the question you asked. |
| **null-calibration-certificate** | Makes that measurement durable: worlds such as iid, t(3), AR(1), GARCH and regimes, Wilson intervals, keyed to the code's sha256, and STALE when `norms.py` or `surprises.py` changes. Its tool takes `pvalue(series)`. The flag `p<=1 or p>=99` is a two-sided test at alpha 0.02, so it fits with a thin wrapper. |
| **signal-nulls** | Explains the likely failure: overlapping windows and autocorrelation break iid assumptions. That applies to both the per-cell rate and the binomial excess z. |
| **vacuous-success-audit** | Covers the existing test, which passes whatever the true rate is. |
| **pre-register** + **numbers-pass** | Use them before any later step on real tv-lens data. Fix the acceptance band before looking. |

Skills I did not use: **calibration-check**, because it grades probability forecasts against outcomes, which is a
different question. **declared-count**, because it checks record counts, not rates.

Plan:
1. Measure the null flag rate of the exact code on synthetic no-signal worlds (done below).
2. Measure the same on real tv-lens history with a placebo date: score as-of dates in the past, where "today" is
   an ordinary day, and compare the realised share of tail cells with 2%, per feature family.
3. Measure the excess-z width under cross-instrument correlation (a rough version is done below).
4. Issue a null certificate and replace the vacuous test with one that can fail.

## First step: done (synthetic null worlds, exact code)

`null_rate.py` (in this folder) copies `own_percentile` and `robust_z` verbatim from `lens/features/norms.py` and
uses the `lens.toml` settings (730-bar history, min 100, tail 1, |xz| 3). It runs them on no-signal series: 4,000
independent series per world, seeded. Full output: `null_rate_output.txt`. Runtime: 2 min 12 s.

**Own-history side. Claimed 2.00%.**

| no-signal world | 730-bar history | 100-bar history (min_obs) |
|---|---|---|
| iid normal | 1.98% [1.59, 2.45] | 2.35% [1.92, 2.87] |
| 1-bar return, t(3) | 1.57% [1.23, 2.01] | 2.25% [1.83, 2.76] |
| AR(1) phi 0.9 | 2.50% [2.06, 3.03] (1.25x) | 3.95% (1.98x) |
| AR(1) phi 0.99 | **6.12%** [5.42, 6.91] (3.1x) | **9.53%** (4.8x) |
| 20-bar overlapping return | 2.60% [2.15, 3.14] (1.3x) | 5.42% (2.7x) |
| 20-bar vol, iid returns | 2.05% | 5.60% (2.8x) |
| 20-bar vol, GARCH returns | **3.72%** [3.18, 4.36] (1.9x) | **8.35%** (4.2x) |
| 60-bar vol, GARCH returns | **7.07%** [6.32, 7.91] (3.5x) | **18.25%** (9.1x) |

(Brackets are Wilson 95% intervals.)

**Cross-section side, 40 instruments, |xz| >= 3.** The normal-theory rate is 0.27%. Measured: normal 0.77%, t(3)
4.56%, lognormal (vol-like) 4.05%. The scan prints no baseline here at all.

**Excess z.** I simulated 40 instruments x 4 overlapping-return features with market correlation 0.5 over 400 null
days. The excess z has **sd 3.33** where it should be 1. **17.2%** of null days show |z| > 2, and the maximum is 24.7.

### What this says (graded)

- **S2, measured on synthetic worlds:** The 2% claim holds only for memoryless features. For persistent features
  (rolling-window vols, overlapping returns, slow AR), the scan flags **1.3x to 3.5x** the claimed rate with a full
  730-bar history, and **up to 9x** near the 100-bar minimum. The cause is mechanical. A slow-moving series' last
  value is more likely to sit at the edge of its own recent window, so the rank is not uniform.
- **S2:** The "excess z" is several times too narrow when instruments share a market factor. A null day can print
  "excess 5sd". The "rough" caveat in the output undersells this.
- **S2:** On the cross-section side, |xz| >= 3 fires about 15x the normal rate on fat-tailed or skewed peers, with
  no baseline shown.
- **S0, not yet measured:** How large the inflation is on tv-lens's real features. My worlds are stand-ins, and
  the real families' persistence is unknown until step 2. The iid rows match 2% within noise, so the code does what it
  says for the case it assumes.

Next, cheapest first: step 2, the placebo-date run on real history per feature family. Pre-register the band
first, for example "a family passes if its Wilson interval contains 2%". Then decide on a fix: an empirical or
block-bootstrap baseline per feature in place of the flat 2%, and a correlation-aware width for the excess z.
