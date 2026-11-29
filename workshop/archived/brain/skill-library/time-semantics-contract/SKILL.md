---
name: time-semantics-contract
description: Pin down what every time field means before code stamps it - a TIME_CONTRACT table (which instant - bar open, bar close, fetch, our append, decision; whose clock; tz-aware; minute or second; who sets it; the test that pins it) plus a lint for the traps behind 19 time errata - ISO strings ordered as strings, naive now()/utcnow()/fromtimestamp(), a record's time taken from its caller, 30-day "months" and fixture day loops that never reach a month's end. Use this whenever code adds or reads a field named *_utc, as_of, known_time, observed, sealed or a bar window, writes a calendar or fixture world, compares two timestamps, or when a look-ahead, hindsight or "off by one bar" bug is suspected.
---
# time-semantics-contract

## The problem
Look-ahead or a hindsight window in a forward gate is the exact failure the research spine exists to prevent, and
the errata hold 19 time entries in 6 projects (mined 2026-10-16, layer 4, candidate #53):
- The SAME stamp fixed four times: tv-tests E6 (chain append time used, not the bar's) -> E8 (bar CLOSE as decision
  time, but read from a field that holds the bar OPEN) -> E18 (E8 was wrong for this harness) -> E19 (the docstring
  still said "the forward chain's own stamp"). Nobody had written down which instant the field means.
- tv-ledger E1: `append()` accepted the caller's time. E2: times compared as strings ("...Z" sorts after
  "...+00:00"). tv-harvest E1: `Store.add()` accepted known_time from the caller.
- tv-forge E37: synthetic worlds built from 25-day "months" - every fixture skipped 144 hourly bars.
- Also tv-screener E3, E8, E45, E62 (gap dating), tv-forge E16, E31, E38, tv-lens E16, tv-core E5.
code-kaleidoscope's `clock` lens flags naive now()/utcnow(); this skill adds the contract, string ordering, caller
time, calendar traps and an inventory of every time field.

## Procedure
1. Inventory: `fields` lists every time-ish field and where it appears. Each field a record carries gets one row
   in TIME_CONTRACT.md (`template`), answered BEFORE the code that stamps it is written or changed.
2. The decision time of a bar signal is the earliest instant it could exist (the bar's CLOSE); write which field
   holds an OPEN and which a CLOSE, and pin each with a test named after the row.
3. `lint` the package. TC-STRCMP: parse both sides to aware datetimes (or prove one writer formats every value the
   same way, and say so in the row). TC-NAIVE: `now(UTC)`, `fromtimestamp(x, UTC)`. TC-CALLER: the writer stamps
   its own record time; a caller-given time is data, checked against the writer's clock (tv-ledger E6 used 120 s
   tolerance). TC-MONTH: step the calendar, and give fixtures month ends, a weekend, a holiday gap and a DST change.
4. Read each finding at its line; call it REAL or FALSE ALARM in plain words.

## The tool
```
python timecontract.py fields tv-ledger tv-forward/forward       # observed_utc 16, bar_utc 15, last_closed_utc 8 ...
python timecontract.py lint tv-desk tv-core/tv_core              # TC-STRCMP / TC-NAIVE / TC-CALLER / TC-MONTH
python timecontract.py template > TIME_CONTRACT.md
python timecontract.py --selftest                                # 10 PASS lines, SELFTEST PASS
```

## First real run (2026-10-16, read-only, ten projects)
10 findings, 0 naive clocks (the clock errata were fixed). tv-desk: 8 TC-STRCMP (5 in desk code, 3 date-only literals in its
tests) - `dashboard.py` picks the
latest run by `run_utc` STRING order (safe only while one writer formats every stamp; worth a contract row), and
`engine.py` / `spec.py` / `fanrun.py` compare `open_utc` with a parsed start (FALSE ALARM if bars hold datetimes:
read them). TC-MONTH: `tv-core relief.py` retirement default `timedelta(days=30)` (a policy, not a calendar month:
FALSE ALARM) and tv-blend `test_asof.py:86`. The first draft also flagged `as_of_s` (epoch seconds),
`loss_at_stop_pct_equity` and `last_date` (date-only ISO strings order correctly); the string rule now reads only
fields that hold an instant as text (*_utc, *_at, *_time, *_ts, as_of, observed, sealed).

## Proof the selftest can fail
Planted 6, caught 6 (ordering compares dropped; tz keyword ignored; fromtimestamp's tz argument ignored; injected
clocks flagged as caller time; the short-month bound widened; ISO literal detection off).

Pairs with code-kaleidoscope (clock lens), schema-contract (ISO datetime columns), research-spine, forward-score
(anti-backdating), call-time-collaborators (injectable clocks) and metamorphic-test.
