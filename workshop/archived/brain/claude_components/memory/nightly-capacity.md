---
name: nightly-capacity
description: "Since D78 (12,747 stocks) the nightly's refresh-cache needs ~15 h at 14.4 stocks/min and is killed at the task's 8 h limit, so snapshot-picks never ran after 10-11; Max chose \"let it catch up\" (2026-10-16)"
metadata:
  node_type: memory
  type: project
  originSessionId: 4443f5bc-3467-49bf-bde7-783800f0d15c
  modified: 2026-10-16T16:05:18.874Z
---

AutotradeNightly (Tue-Sat 02:00, ExecutionTimeLimit 8 h) last ran 2026-10-14: update-bars 1 h 34 m, then refresh-cache
rebuilt 5,520 of 12,747 stocks (14.4/min, 2,526 FAILED statuses) until the 8 h kill at 09:58 (data/stocks/cache/
refresh.progress.json; NIGHTLY_LOG.jsonl stops after update-bars; result 267014 = terminated). No 10-15 run. So
data/forward/screen_picks.jsonl still holds one day per screen (as_of 2026-10-09) and "which screens work forward"
cannot be answered yet. E73 (prims window, landed 10-15) invalidates every prims cache, so 10-16's run restarts.
Per-stock rebuilds persist, so it catches up in ~3 nights. **Re-estimated 10-16 by nightly-catchup-eta**
(4.18 s/symbol from refresh.progress.json): 7,227 left = 2 nights; a full E73 restart (12,747) = mid 3 nights, landing
**Tue 10-20, not Sat 10-18** (Sun/Mon are not run nights). A full refresh needs 16.4 h, so even after catching up it
never fits the 8 h window again - the refresh must stay incremental or the window/limit must change.

**Why:** Max, 2026-10-16, asked the choice: "Let it catch up" (not a 20 h limit, not picks-before-refresh).
**How to apply:** after ~10-18 check refresh.progress.json state and that screen_picks.jsonl grows nightly before
scoring screens forward (task 2 of the 10-16 queue); look into the 2,526 FAILED refresh statuses. Task Scheduler
history is disabled on this PC, so read NIGHTLY_LOG.jsonl and the progress file, not the event log. See [[take-max-literally]].

**2026-10-22 update (caste-split, tv-screener afcaba8 / E86):** the 12.9 h nights were mostly 2 writing workers waiting
on each other's SQLite locks, not computation. One writer: 3.9x faster at full size (939 s -> 241 s per 200 stocks,
one bar each); the nightly now defaults to --workers 1, so an ordinary night should fit the 8 h window (rough
estimate ~1.5-4 h for 12,747 stocks, not yet measured on a real night). Check data/stocks/cache/refresh.progress.json
after the next run (stocks_per_min should be ~100+, not ~16). See [[caste-split]].
