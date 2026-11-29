---
name: night-build-2026-10-20
description: "What landed overnight 2026-10-19/20 (Alpaca prices + Witness Court GT190-195, ask S3/S4, plant/laws fixes, GT146) and the two calls still waiting on Max"
metadata:
  node_type: memory
  type: project
  originSessionId: beadd1d3-e149-402e-8551-b6ae4c7311b2
  modified: 2026-10-20T16:45:35.333Z
---

Max, 2026-10-20: "keep everything you said to me in mind". The report I gave him, condensed; everything was pushed
with each project's full check passing.

**Stock prices**
- GT190: Alpaca daily bars replace Yahoo (D170). The one Yahoo run is task AutotradeNightlyYahooOnce, 2026-10-20
  23:55; AutotradeNightly then runs `--prices alpaca` Tue-Sat 02:00 (Wednesday's run is refused by the lock if the
  Yahoo run is still going, so Thursday is the first Alpaca night).
- The jump guard holds a split-sized jump on level money (about 1 a day).
- GT191 court (tv-harvest harvest/witness.py): rescales a stored history only when two witnesses agree. Without it,
  every split Alpaca adjusts correctly would freeze the stock.
- GT192: Dawid-Skene source reliability. A split log is right about 0.95 on corporate actions; a price series alone
  0.24-0.37, on suspicious days only.
- GT193: cross-date, a nightly step. Of 12,747 files: ok 8,055, not tested 4,685, day_off 7 (stale funds).
- AIM 2025-06-17: IEX's trade prints show Yahoo's history is right and Alpaca missed a ~1:100 reverse split. It is
  UNRESOLVED on the alpaca shadow ledger until an 8-K names the factor.

**ask**
- S4 `--track`: a recipe's forward record.
- S3 `python -m tv_blend seal` plus a nightly step `seal-picks`: data/forward/seals.chain.jsonl. The 10-09 nights were
  sealed after their outcomes.

**Tests and plans**
- tools/plant.py runs LF cases against CRLF checkouts (55 dead tv-blend plants revived; 450/450 runnable).
- tv-blend E12: the laws NaN probe was dead, now fixed.
- tv-tests GT146: flat-book benchmark, NOT_BETTER_THAN_FLAT.
- Plan §29 "Witness Court": GT191-GT195.

**GT195 EXPLORE**
- 103 reverse splits; median 20-day excess vs SPY -14.9%, against -4.8% for the same stocks on random dates.
- p 0.0005, or 0.014 across 27 tries; borrow not counted.

**Waiting on Max**
1. Lock a GT195 CONFIRM card or not.
2. May his email be the EDGAR User-Agent contact (SEC 8-K witness, GT194)?

**Still open on the spine:** block-date null for History, stats panel, crypto latest table, alerts, page.

**How to apply:**
- Before telling Max what is left, start from this list and from plans/PLAN.md §28.1 / §29 status lines, not from
  memory.
- Check the first Alpaca night's NIGHTLY_LOG.jsonl plus data/stocks/{alpaca_held,alpaca_disagrees}.txt.
- Related: [[peer-sessions-coordinate-silently]], [[autotrade-ground-truth]].
