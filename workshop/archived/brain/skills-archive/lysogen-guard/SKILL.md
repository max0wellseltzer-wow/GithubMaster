---
name: lysogen-guard
description: Plant dormant checks beside a pipeline that stay quiet until their trigger appears and then go red - a JSON guard file lists prophages (stale = the newest row of a feed is older than its limit, unscored = a forward ledger has due prediction rows but no score at or after the newest one, absent = a file that should exist by a date does not), each optionally asleep until an "after" date, and the tool reports every one as DORMANT, HELD or LYSED with the reason. Use this whenever Max asks "is the forward test actually being scored", "did the feed stop", "the ledger has rows but nothing scores them", wants a check that waits for a pipeline to start before it can fail, or plants guards for jobs that have not produced data yet. Pairs with egg-lay, built-not-wired and heartbeat-ledger.
---
# lysogen-guard

Catalogue name: lysogen-guard (#31, CROSS_POLLINATION #30, plant-the-bug x chain-the-queue). A lysogenic phage
sits silent in the host's genome and only lyses the cell when a trigger appears.

## The problem
A pipeline that has not started yet cannot fail its tests, and a pipeline that half-started passes them. The
ground-truth audit (autotrade-ground-truth memory, verified 2026-10-10) found only the hourly job runs and 0 cards
were ever locked; the nightly refresh needs ~15 h against an 8 h task limit and its picks have been frozen since
2026-10-11 (nightly-capacity memory). Every test stayed green through that, because no test was looking at the
forward ledger's state: rows arriving with no score behind them, or a feed whose newest bar is days old. egg-lay
defers WORK until a hatch condition; it does not leave a CHECK behind that fires when the condition turns bad.
The CATALOG_JUDGED row 31 verdict: "Medium if pointed at 'forward ledger has rows but no score / feed went stale'" -
that is exactly the two probes here.

## Procedure
1. Write a guard file next to the data it watches (paths in it are relative to the guard file):
   ```json
   {"prophages": [
     {"name": "forward-unscored", "probe": "unscored", "file": "forward.jsonl", "time_field": "asof",
      "pred_kind": "pred", "score_kind": "score", "max_lag_h": 24, "min_rows": 1},
     {"name": "feed-stale", "probe": "stale", "file": "bars.jsonl", "time_field": "t", "max_age_h": 3},
     {"name": "weekly-report", "probe": "absent", "file": "week.jsonl", "after": "2026-10-20"}]}
   ```
2. Run it from the chain or by hand with `--now` when reproducing. A missing or empty ledger is DORMANT (the
   phage waits), not green and not red - the report shows it so a guard that never wakes is visible.
3. LYSED = act: unscored means the scorer has not run since the newest due prediction; stale means the feed
   stopped; absent means a promised file never appeared.
4. Exit 0 nothing lysed, 1 any LYSED, 2 refused (unknown probe, bad JSON, unreadable time).

## Tool
```
python lysogen.py guard.json --now 2026-10-16T12:00Z
  lysogen-guard as of 2026-10-16T12:00Z: LYSED 2, HELD 0, DORMANT 1
    LYSED   forward-unscored: 1 pred rows due, newest due not scored (last score 84.0 h ago) - ledger has rows but no score
    LYSED   feed-stale: newest row 6.0 h old > 3.0 h - the feed went stale
    DORMANT weekly-report: waits until 2026-10-20
python lysogen.py --selftest     # 14 PASS lines, SELFTEST OK
```
Times may be epoch seconds or ISO (Z or offset; naive = UTC). CRLF-safe. Read-only - it never edits a ledger or
starts a job.

## Proof
Selftest 14/14. Planted 8, caught 8 (stale limit loosened, due lag ignored, score-after-due check dropped,
"after" ignored, absent made green, guard-relative paths dropped, missing file treated as empty - this one
survived first and earned the min_rows 0 case - and the unknown-probe refusal removed).

## Provenance
skill-foundry dry run 2026-10-16: `lysogen-guard: PASSES ALL GATES (dry run - nothing created)` (top finder hit
egg-lay norm 0.20). [REAL: unbuilt/CATALOG_JUDGED.md row 31; CROSS_POLLINATION_SKILLS_2026-10-13.md #30]

Pairs with egg-lay (defers work; this defers a check), built-not-wired, heartbeat-ledger, forward-score.
