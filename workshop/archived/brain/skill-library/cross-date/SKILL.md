---
name: cross-date
description: Date an undated stretch of a series against a dated master series the way dendrochronologists date a timber beam against a ring-width chronology - slide the segment's first differences (or log returns) along the master's, score every offset by correlation, report the best offset as real start and end times, the runner-up outside a guard band and the margin, and a shuffled-segment null p-value over ALL offsets, with a verdict DATED, AMBIGUOUS (a repeating pattern fits twice) or UNDATED. Use this whenever Max has an export, pasted column, screenshot transcription or log with lost, shifted or untrusted timestamps and wants to know which bars it really is, or to check whether two feeds' timestamps are offset. Pairs with matched-filter, second-source and data-hygiene.
---
# cross-date

## Pitch [IMAGINED]
A beam from an old barn has 60 rings and no date. Its pattern of fat and thin years is slid along the regional
master chronology; where the wiggles line up, every ring gets a calendar year - and a pattern that fits two places
equally well is reported as undatable, not guessed. A price column copied out of a chart, a CSV whose time column
was lost or shifted by a time zone, a log without dates: same problem.

## Mechanism [REAL]
Differences remove level and drift; Pearson correlation removes scale; the significance comes from shuffling the
segment's differences and asking how often a shuffled segment fits ANY offset as well (the search over offsets is
inside the null, so the p-value pays for the look-elsewhere effect). The margin to the best offset outside +-guard
catches periodic data. The tool refuses a shuffle count that cannot reach the requested alpha (p >= 1/(null+1)).
Closest live skill: matched-filter (finds where a known template occurs by normalized correlation and a
threshold); cross-date adds the dating (offset -> master timestamps), differencing, a look-elsewhere-corrected
null and the ambiguity margin.

## Procedure
1. Master: a dated CSV of the same quantity (the cache, an exchange export). Segment: the undated values.
2. `python cross_date.py master.csv segment.txt --null 200` (`--log` for prices across a big range).
3. DATED: use the printed start/end. AMBIGUOUS: the pattern repeats - get a longer segment. UNDATED: it does not
   match this master at all (different asset? different bar size?).

## Tool
```
python cross_date.py MASTER.csv SEGMENT.txt [--time-col time --value-col close] [--seg-col close] [--log]
                     [--null 200] [--seed 3] [--alpha 0.01] [--min-margin 0.1] [--guard 5]
  DATED: segment of 30 values starts at master row 60 (2026-10-03T12:00Z) and ends at 2026-10-04T17:00Z
    r = 1.000, runner-up r = 0.399 (margin 0.601), p = 0.0323 from 30 shuffles
python cross_date.py --selftest      # 14 PASS lines, about 6 s
```
Exit 0 DATED, 1 AMBIGUOUS / UNDATED, 2 bad input. Pure Python O(null x master x segment): keep the master to the
plausible window on big files.

## Proof
Round 1 planted 10, caught 4 (end offset, guard band, the +1 in p, log returns, the too-long refusal untested) -
5 tests added; round 2 planted 10, caught 9; the miss (removing the zero-variance guard in corr) is equivalent:
the covariance is exactly 0 whenever a variance is.

## Provenance
skill-foundry dry run 2026-10-16: `cross-date: PASSES ALL GATES (dry run - nothing created)` (top finder hit
matched-filter norm 0.19). Source [REAL: data-hygiene - TradingView exports and exchange bars disagree, revision
and timestamp checks are done by hand].

Pairs with matched-filter, second-source, data-hygiene, feed-revision-rate.
