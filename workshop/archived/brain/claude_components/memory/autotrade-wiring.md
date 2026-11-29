---
name: autotrade-wiring
description: "Wiring v1 + 2026-10-09 results: loop law (D59), scheduler LIVE, W6-W8 landed, R1 REFUTED on its pre-registered historical holdout, TradingView revises recent bars"
metadata:
  node_type: memory
  type: project
  originSessionId: e4e41a0f-42a7-4e30-a0b2-d3b2eda5ee8f
  modified: 2026-10-09T07:51:37.388Z
---

Built 2026-10-08/09 (session max-17): `tv_core/wiremap.py` (15 nodes, 42 edges, 18 loops, 16 gates) checked by `tv_core/wire.py` — `python -m tv_core.wire [check|loops|asks|--json]`. Law (D59): every cycle crosses a guard (seal->CONFIRM, tax->EXPLORE, door->HUMAN, record->OPERATIONAL ceiling); every loop names a null loop + damper; LIVE only when a probe finds the edge firing; the map never outranks records. W7 seal probes measure the forward seal; `event:` probe. Docs: C:\Autotrade\WIRING_v1_2026-10-08.md (sections 1-12), PLANS_v2_2026-10-08.md (19 philosophies). When a wave lands, flip the edge's status in wiremap.py in the same commit.

**2026-10-09 state (all landed + pushed to GitHub per D62):** scheduler LIVE (Max registered tv-forward-1h; first tick 04:02Z, 310 rows on time - the first ever). E2 schedule-command fix, MED-6 tick_bar_not_published, W6 (ledger commit_order_each + CHECK records; tv-tests h4 classifier, no score until H4 3a/3b), W8 power_at_look, D45 enforced at config load, P13 lenses via chain.read_verified. Deep history: D64 yes; converter run kraken-ohlcvt-deep-1d-2026Q2 OK for LTC/BTC/ETH/XRP 1d (LTC 4,446 bars), REFUSED SOL/ADA (Kraken archive vs REST volume differ on 2026-06-23).
**R1 IS REFUTED:** pre-registered historical holdout (pushed before the look; amendment 1 for 2013-2016 gaps, also before the look): 2,472 never-selected LTC daily bars 2018-01-13..2024-10-19, planned power 0.97 -> p 0.695, effect negative, -82.6%. Its in-sample p 0.0014 was selection luck. R1 leaves forward planning; fwd_ltc_rsi2_1d recording continues only as a labelled control. First live Tries Log entries (3). Never cite R1 as a candidate edge again.
**Open work is labelled** in C:\Autotrade\OPEN_TASKS_LEDGER_2026-10-09.md (done / owner / Max-gated / unclaimed, from a scan of all 15 transcripts). G2 trend-premium pre-registration is a DRAFT (root) with two choices to settle before locking. Mutation re-sweeps are Max-gated ("Re-sweep when idle: yes"). Chain() no longer touches existing files (lenses leave no fingerprint). The hourly forward tick takes ~15 min on this laptop: keep heavy runs out of :00-:17.
**Feeds:** TradingView revises recent bars (~52 h, volume up to 11%); exchange REST closed bars do not (3 OKX snapshots + max-33's 1,346-bar check). Compare TradingView exports only on bars older than its revision window.

**Why:** a feedback loop is the overfitting machine unless sealed/taxed; R1 shows why every promising selection needs a decisive pre-registered out-of-sample look.
**How to apply:** machine has 4 GB RAM - keep heavy runs out of :00-:15 (the hourly tick starves otherwise). Pen order etiquette: check `tv_core.writer status` before writing; build in clones and `tv_core.land` when another holds it. Related: [[autotrade-system]], [[autotrade-strategy-state]], [[finders-discipline]].
