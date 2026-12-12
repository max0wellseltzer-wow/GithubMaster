---
name: nightly-catchup-eta
description: Fit seconds per symbol from the refresh-cache nightly logs, multiply by the remaining backlog and project the catch-up night under an 8 h task window with an interval. Use this whenever Max asks when the nightly refresh will catch up or whether the backlog fits the window. Pairs with scheduled-run-forensics and bootstrap-ci.
---

# nightly-catchup-eta

Mined evidence: memory `nightly-capacity.md` says that since D78 (12,747 stocks) refresh-cache needs "~15 h vs the 8 h task limit" and estimated "~3 nights (about Sat 10-18)". This skill turns that hand estimate into a computed one, with an interval and the real Tue-Sat schedule.

## The tool (ships with this skill)

`catchup_eta.py` - pure stdlib, selftest 9/9, read-only. It imports `bootstrap-ci`. With a backlog of 0 it prints a `CAUGHT UP` line instead of the per-rate nights.

```
python catchup_eta.py --root C:/Autotrade --days Tue,Wed,Thu,Fri,Sat [--backlog N] [--start YYYY-MM-DD]
                      [--window-h 8] [--band 0.15] [--progress p1.json,p2.json] [--pre-steps update-bars]
python catchup_eta.py --selftest
```

How it computes the projection:
- **Rate.** Seconds per symbol = `elapsed_s / done` from each `refresh.progress.json` snapshot.
- **Overhead.** The time the pre-steps eat per night, taken from the non-dry-run rows of `NIGHTLY_LOG.jsonl`.
- **Nights.** `nights = ceil(backlog / floor((window - overhead) / rate))`, counted on the scheduled weekdays only.
- **Interval.** With 3 or more snapshots: a bootstrap CI over the snapshot rates. With fewer: the observed min and max, widened by a labelled ASSUMED ±15% band.
- **Steady state.** It also reports whether a full-universe refresh fits one night.

Real run (2026-10-16), from refresh.progress.json (5,520/12,747 rebuilt at 4.18 s/sym) and the one real update-bars night (1.56 h):
- Remaining backlog of 7,227: 2 nights.
- Full restart after E73's cache invalidation (backlog 12,747, first night Fri 10-16): fast 2 nights (Sat 10-17); mid and slow 3 nights, landing on **Tue 10-20**, not Sat 10-18. Sunday and Monday are not run nights.
- Steady state: a full refresh needs 16.4 h, so it **does not fit** 8 h even after the catch-up.

## Uses and limits

- It reads only the progress file and the log. It does not know whether tonight's run actually started. Use `scheduled-run-forensics` for that.
- One snapshot gives a single rate. The ±15% band is an assumption until more nights are logged.
- FAILED statuses (2,526 so far) count as processed symbols, so a fix that makes them succeed could change the rate.
- The rate also shifts with the number of indicators per symbol.
- Instant.
