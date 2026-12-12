---
name: autotrade-research-spine
description: "The research spine (settlement-truth store + forward-scorer + entity-resolver + nerve_center) landed 2026-10-13, and the lane verdicts from that session"
metadata:
  node_type: memory
  type: project
  originSessionId: 085faced-8dfd-45cc-835a-204df9b7a37a
  modified: 2026-10-16T06:58:58.540Z
---

**The research spine exists in `experiments/` on main (landed 2026-10-13, commits 4b9a28c / 5615580 / a2d8a9a).**
Built to turn EXPLORE findings into believable ones and to route the prediction-market work:
- `settlement_truth_store.py` — versioned store of resolved outcomes (ground truth); v1 = 1,724 resolved
  Polymarket binaries, `settlement_truth/polymarket_v1.csv` + README. selftest PASS.
- `forward_scorer.py` — the ONLY promotion path out of EXPLORE: register (freeze + prereg hash) / log_prediction
  (no backdating) / score (OOS vs store truth). selftest 11/11.
- `entity_resolver.py` — cross-venue "same event" matcher. v1 is TF-IDF+rules, precision ~0.50 -> a CANDIDATE
  GENERATOR only; output flagged REVIEW_REQUIRED, never auto-trade (it can't see resolution-criteria differences:
  IPO vs S-1, House vs Senate, USD vs AUD, win vs margin). Cross-venue overlap is THIN (~3 real pairs in 450x450).
- `nerve_center.py` — wires the three (4/4 integration selftest); `SPINE_ARCHITECTURE.md` is the map.
Registered the first signal for forward scoring: `crypto_trend_voltarget_v1` (experiments/forward/registry.jsonl).

**Lane verdicts from the 2026-10-13 session (all EXPLORE, paper, honest-finder):**
- Prediction markets: liquid AND thin-tail Polymarket are near-perfectly CALIBRATED with NO favorite-longshot
  bias (fls |t|<1 everywhere; calib slope ~1.0). Naive PM bias-trading is DEAD; the open edges are STRUCTURAL
  (cross-venue divergence, resolution-source risk) and gated by the hard entity-resolution problem. Crowd Brier
  skill +0.52. ~4-5% of markets carry a resolution dispute.
- Within-stock reversion: still cost/turnover-killed (no execution-cost tier nets positive); ONE open follow-up
  — gross reversion is real + near-significant in cheap liquid names (t 2.47), so a LONGER-HOLD/lower-turnover
  variant is the honest next test. Reversion strength is NOT a vol-regime detector (corr ~0).
  STATUS: the longhold test is PRE-REGISTERED + code frozen on main (commit de60619: plans/PREREG_longhold_
  reversion_2026-10-13.md + experiments/longhold_reversion.py) but NOT YET RUN — the ~12k-stock x 5y panel needs
  ~1GB free RAM and the 3.9GB box stayed <400MB free for 7h (sessions + nightly wave). Run on a quiet box:
  `python experiments/longhold_reversion.py` -> writes experiments/longhold_reversion_result.json; if H1 clears,
  register the winner with forward_scorer. Later landing (2026-10-13): the resolution-criteria GATE
  (experiments/resolution_criteria.py, commit a6ca5d8) lifts cross-venue resolver precision 0.50->1.00 (recall
  0.667 unchanged) and is wired into nerve_center.cross_venue_candidates (CONFIRMED_REVIEW / REJECTED_BY_CRITERIA).
- **Trend-following vol-targeted drawdown control REPLICATES on crypto** (BTC+ETH: max-drawdown cut ~38%,
  Sharpe 0.7->1.1, beats 99-100% of random-timing nulls). The one real edge, now registered for forward OOS.

**Forward-record tool pass (2026-10-15, b65f738, experiments/forward_tool_pass/):** forward_scorer had 0 predictions logged for its 1 signal;
tv-forward's 421 directional signals (10-05..10) showed 0 BH survivors of 12 tests, SPRT undecided; screen_picks held ONE day
(10-09) and stopped growing after 10-11 (nightly's only real run since logged update-bars only). Nothing accumulates forward evidence yet.
**Why (found 10-16):** AutotradeNightly WAS scheduled (Tue-Sat 02:00) but its runs died - 10-16 02:00 run wrote the lock, logged nothing, ended 0xC000013A (console closed) with FL Studio open; NIGHTLY_LOG has exactly one real run per step ever. Fixed 53a2f45: task re-registered with a hidden console + data/nightly/nightly_console.log (probed: UTF-8, child output, exit code). Verify with pulsar-timing once >= 3 real runs exist.

**Reference artifacts (claude.ai, private):** Fifty Plays playbook and the 50-spec deep dossier (full build specs
+ dependency graph + phased build order) + a Polymarket calibration dashboard. Updated [[autotrade-strategy-state]].
How to use the spine: register any new signal with forward_scorer before believing it. Related: [[finders-discipline]].
