# Does tv-lens's surprise scan flag at the rate it claims? (first step done)

Read-only on C:\Autotrade. Everything below is from files opened this session or from the one run whose output is in
`run_output.txt` next to this file. S-grades per SPARK: S0 = read off a file, S1 = one measured run, S2 = inference from it,
S3 = my guess.

## What the scan claims (S0)

`tv-lens/lens/scan/surprises.py` lines 42-45: a cell is an "own-history tail" when its percentile `p <= 1` or `p >= 99`
(`lens.toml` `[surprises] tail_pct = 1`). It prints, for every surprises view, `own_expected = cells * 0.02` and
`own_excess_z = (own_tails - expected) / sqrt(expected * 0.98)`, i.e. the binomial z you would get if every cell were an
independent 2% coin. `lens/compose/views.py` line 127 prints that as "N of M cells vs E by chance (excess Zsd)", with the
caveat "features are correlated: the chance line is rough". The only test (`tests/test_checks.py` line 99) checks the
arithmetic `own_expected == cells_own * 0.02`; nothing checks the realised rate on data where nothing is unusual.

## Skills: chosen, and why

I ran the Maestro twice (runs 524ba31523 with Max's words, e5dcdfce74 with a plain restatement; the first pool was all
library-housekeeping skills, so the restatement was needed, as the Maestro's limits section predicts).

1. **self-attacking-referee** (fit: exact). The claim IS a judge ("excess >= 2 sd means something is going on"); this skill
   measures a judge's own false-alarm rate on no-effect worlds shaped like the real data, and ships `referee.audit()`. Used.
2. **predict-then-run** (fit: discipline). Four predictions written to `predictions.jsonl` BEFORE the run so the run grades
   me, not the other way round. Used. Result: 3 misses of 4 (details below).
3. **null-calibration-certificate** (fit: the durable follow-up). Once a `pvalue(series)` wrapper exists for the scan's
   excess-z, this stores the measured false-positive rate keyed by the code's sha256 and refuses the number when the code
   changes. Read, not yet used: it is step 2, after the first step says whether there is anything to certify. There is.

Passed over, and why:
- **pareidolia-check** (ranked 2nd by keywords): shuffles a chart for double tops; wrong object, rated wrong.
- **calibration-check** (the task's own name): grades probability forecasts against outcomes; the scan does not forecast
  anything, it counts tails. Name match, not a fit. Rated wrong.
- **base-rate-view**: Bayes on hit and false-alarm rates; useful only after we have a measured false-alarm rate, which is
  what this step produces. Unused for now.
- **pre-register**: the honest-R1 route. Not needed here because this run moves no money and no verdict on a strategy; it is
  a check of a measuring instrument, and the predictions were written first anyway.
- Easier road declined: re-deriving the expected rate with a pencil (uniform percentile on a grid of 730 gives 14/730 =
  1.92%). That answers the iid, independent case only; the scan runs on smoothed, cross-correlated features, so only a run
  on the real code answers the question. EASIER_NOT_CALLED_FOR.

Receipts: the Maestro state folder has the READ rows for all seven SKILL.md files and the ratings
(useful: self-attacking-referee, predict-then-run, skill-maestro; unused: null-calibration-certificate, base-rate-view;
wrong: pareidolia-check, calibration-check).

## The first step and its result (S1)

`surprise_null_audit.py` (this folder) imports the REAL `lens.scan.surprises.tails`, `lens.features.norms.own_percentile`
and `norms.robust_z` from C:\Autotrade\tv-lens with `python -B` (no bytecode written; .pyc count 3 before and after, tv-lens
git status unchanged). It builds 40 instruments x 860 bars of returns where NOTHING is unusual, computes 6 features of the
kinds the lens serves (last return, 30-bar vol, vol7/vol90, up20 share, skew90, 90-bar momentum), feeds them through the
real percentile and robust-z code into a stub View, and calls `tails(view, ids, 1.0, 3.0)`. 300 worlds per regime, seed
20261018, 638 s on this PC.

| no-edge world | own-tail rate per cell (claimed 2.00%) | Wilson 95% | runs with own_excess_z >= 2 (honest ~2.3%) | sd of z (honest 1) |
|---|---|---|---|---|
| iid normal | 3.05% | 2.93-3.18% | 22.3% (67/300) | 1.33 |
| Student t(3) | 3.32% | 3.19-3.46% | 28.0% | 1.54 |
| GARCH vol clustering | 3.18% | 3.05-3.31% | 22.7% | 1.30 |
| GARCH + common market factor | 3.03% | 2.91-3.16% | 23.3% | 2.95 (max z +17.2) |

Per feature on iid noise: r1 2.02%, vol7_90 2.02%, up20 2.14%, vol30 2.92%, skew90 4.38%, mom90 4.83%.

Referee audit of the judge "own_excess_z >= 2" (alpha 2.275%, 200 trials, seed 7, alt world = 3 instruments given a 5-sd
move today): iid false alarms 0.165 [0.120, 0.223] -> ANTI_CONSERVATIVE, power 1.00; factor+GARCH false alarms 0.270
[0.213, 0.335] -> ANTI_CONSERVATIVE, power 0.93.

## What it means (S2)

- The 2% chance line holds only for features that are fresh each bar (the last return, a ratio of two vols). For
  smoothed rolling features (vol30, skew90, 90-bar momentum) the newest value sits at the edge of its own 730-bar history
  and lands in the tails 1.5-2.4x as often as 2%, on pure noise. So the printed "vs E by chance" is too low by about half
  for the whole scan, and by more than half for the families that dominate it.
- The "excess Zsd" figure is worse: on markets where nothing is happening, it reads >= 2 about one time in four to five,
  and under a common market factor its spread is three times what the formula assumes (z of +17 on noise). An AI reader
  told "excess +2.3sd" has been told almost nothing. The caveat "the chance line is rough" is true but understates it.
- The peer-side line (|xz| >= 3) prints no chance line at all; on t(3) noise it flags 3.9% of cells, on iid 1.0%.
- This is a measuring-instrument finding, not a strategy finding: no view, verdict or trade depends on it today that I
  know of (S3: I did not search downstream consumers).

My own calibration (predict-then-run, `predictions.jsonl`): I predicted iid 1.8-2.1% at p 0.85 (miss: 3.05%), factor
world 1.6-2.3% at p 0.7 (miss: 3.03%), iid share of z >= 2 under 6% at p 0.6 (miss: 22.3%), factor world >= 15% at p 0.75
(hit: 23.3%). One confident miss logged. I underestimated the edge effect of smoothed features; that is the surprise to
remember.

## Next steps, in order (not done; nothing in C:\Autotrade was touched)

1. Reproduce on the real lens: run `tails()` on real stored views at many as-of dates with the newest bar's returns
   shuffled or sign-flipped across instruments (a same-day null), to see the realised rate on the real feature set rather
   than my 6 stand-ins. Same script shape, real `View` instead of the stub.
2. Fix candidates for the tv-lens owner (a failing test first, on `lens/synth.py`): (a) compute the chance line per feature
   from its own history (how often the series' own past points fell in the tails of their trailing window) instead of the
   flat 2%; (b) replace the binomial z with a same-day permutation null, or drop the sd figure and print only the count and
   the empirical expectation; (c) print a chance line for the peer side too.
3. Then wrap the corrected excess as `pvalue(series)` and issue a **null-calibration-certificate**, so the next speed edit
   or feature addition cannot quietly move the rate again. Register the check in tv-lens tests.json.
4. Only after 1-3, use **base-rate-view** to say what a flagged cell is worth to a reader.

Files: `surprise_null_audit.py`, `run_output.txt`, `predictions.jsonl`, this file; Maestro state in `..\state\`.
