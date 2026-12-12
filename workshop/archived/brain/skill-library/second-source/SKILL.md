---
name: second-source
description: Cross-check a data source against an independent one before trusting it, and name each disagreement (unadjusted split, bad print, definition offset, drift). Use when adding a data source, when a bar or price looks odd, when a 5x jump appears, or before building analysis on a single feed.
---

# second-source

Two of the best data catches of 2026-10-12 came from asking a second, independent source the same question:
- **Massive** (one call, the whole market's daily bars) agreed with our Yahoo closes for every liquid stock, and flagged
  ZBAO (97.9% off, a ticker reuse or reverse split).
- **Alpaca SIP** daily bars equalled Yahoo's closes to the cent on ordinary days and showed VWAV 2026-09-15/16 sitting
  20x too low in our files: a 1-for-20 reverse split Yahoo adjusted late. Alpaca had it right.
Neither was found by the single-source checks (break guard, quality columns): they only said "something moved 5x".

## The method
1. **Pick a source that shares nothing** with the first: different vendor, different feed (consolidated SIP, not IEX).
2. **Measure agreement on known-good names first** (SPY, AAPL). If they don't agree there, the comparison itself is wrong:
   adjustment mode, timezone of the date, consolidated vs one-venue volume. Fix that before hunting.
3. **Compare everything, then read the disagreements by pattern**, not one by one:
   `python ~/.claude/skills/second-source/scripts/compare_series.py ours.csv:close theirs.csv:c`
   - `factor N` - a round split factor over a run of days: one side is unadjusted (a data break, not a move)
   - `one-day` - a lone day off: a bad print
   - `offset` - small and steady: the sources define the number differently
   - `drift` - look by hand
4. **Assume the older or single-vendor file is the wrong one until shown otherwise**, but never "fix" silently: write
   flag columns (`mx_*`, `al_*`, `dq.jump_cause`) a screen can exclude on, and say what was found.
5. **Make it a nightly check** once the method holds (`crosscheck-massive` step; `fast alcheck` for whole histories).

## Traps already paid for
- One invalid symbol rejects a whole Alpaca request: map names first (`BRK-B` -> `BRK.B`, `CON_` -> `CON`).
- Alpaca's free IEX feed carries 3-6% of volume and its closes differ: always `feed=sip` for daily history.
- Alpaca stamps a daily bar `2026-09-15T04:00:00Z`: take the first 10 characters as the date.
- A forced column name that is missing must be an error, not "0 days compared" (a real bug found by this skill's tests).

`scripts/test_compare_series.py`: 13 tests including the real VWAV numbers; 9 of 9 planted bugs caught.
Selftest: `python scripts/compare_series.py --selftest` (10 hermetic PASS/FAIL checks, exit 0 = all pass).
