---
name: paper-live-drift
description: Match the paper run and the live or shadow run of a strategy decision by decision (by the strategy's own decision_id across two tv-exec audit chains) and decompose where they part - ONLY_PAPER / ONLY_LIVE (a run missed a decision), INTENT_DIFF (different symbol, side, quantity or type), GATE_DIFF with the refusing family named (one passed, the other was refused), UNFILLED_LIVE / UNFILLED_PAPER, PRICE (both filled, live-worse bps sign aware) and SAME - with the dollars live gave up against paper and a TRACKING / DRIFTING verdict naming the largest cause. Read-only. Use this whenever Max asks whether live tracks paper, why live P&L differs from paper, whether the shadow tier agrees with paper before going live, whether a strategy behaves the same on the real broker, or after the first live day of any plan. Pairs with exec-daybook (shares its chain reader), fill-quality, live-preflight and forward-score.
---

# paper-live-drift

The path is paper then live (D191: no fixed paper weeks; live = broker alpaca-live once Max lifts the code lock). Each step is the same strategy under a different
tier, and the honest question at every step is "did anything change besides the tier?" A P&L difference alone cannot
answer it - timing, gates, unfilled orders and prices each move P&L. This skill matches the two runs decision by
decision so the difference lands in a named bin.

## The tool (ships with this skill)

`drift.py` - pure stdlib plus the sibling reader exec-daybook/execchain.py; selftest 9/9:

```
python drift.py PAPER_CHAIN LIVE_CHAIN [--strategy trend] [--max-bps 10] [--json]
python drift.py --selftest
```

Decisions are keyed by (strategy, decision_id) - the id a strategy gives its own decision, which stays the same under
any tier or plan (the idempotency key does not: it hashes the plan name too). For each decision the tool keeps the
intent, the first non-duplicate verdict, whether an order was sent, broker rejects, filled quantity, VWAP and the
first fill time. The comparison bins each decision and prints the counts, the priced pairs (live-worse bps mean and
median, dollars live gave up on the matched quantity) and the verdict: TRACKING when at most 5% of decisions part
seriously, DRIFTING otherwise with the largest cause. PRICE rows are serious only when their mean live-worse cost is
above --max-bps (default 10). Shadow runs have verdicts but no orders: they are compared on verdicts only. Exit 0
TRACKING, 1 DRIFTING.

Real run 2026-10-23: the one paper chain against itself - 1 decision, SAME, TRACKING (the identity check).

## Uses and limits

- Two chains come from two tv-exec data dirs (paper and live instances) or from copying one chain apart at the day
  the tier changed. Running both tiers in one instance with the same decision ids collapses them into one decision.
- A GATE_DIFF where live refused for STALE_FEED / BAD_QUOTE is a feed problem; LIMIT_CERT_FAILED or PLAN_* on live
  only means the live book or plan slice differs from paper's; TIER_FORBIDS / NO_CAPABILITY means the setup is
  wrong - run live-preflight.
- ONLY_PAPER on live is usually a heartbeat or process gap (the live strategy was not running); check the daybook's
  switches for that day.
- Live-worse bps are against the paper fill, not the quote; fill-quality measures against the quote.
- The 5% and 10 bps thresholds are dials, not findings; state them when you report the verdict.
