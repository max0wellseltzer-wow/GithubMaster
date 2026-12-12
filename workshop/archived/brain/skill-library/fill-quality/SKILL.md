---
name: fill-quality
description: Realized slippage of every tv-exec fill against the quote the intent saw at decision time - cost vs mid in basis points, cost beyond the touch (the ask for a buy, the bid for a sell), the half-spread the quote implied and seconds from decision to fill - grouped by symbol, side, order type or strategy, then judged against the per-side cost the backtest assumed (COSTS_OK / COSTS_UNDERSTATED / INCONCLUSIVE with a 90% interval, TOO_FEW under 20 fills). Reads the audit chain or a CSV of fills. Read-only. Use this whenever Max asks whether fills are as good as the backtest assumed, what slippage really is, whether market or limit orders fill better, whether a strategy's edge survives its real costs, or before re-running backtest-verdict with a cost figure. Pairs with exec-daybook (shares its chain reader), backtest-verdict, market-impact, bid-ask-trade and paper-live-drift.
---

# fill-quality

Every net-of-cost verdict in the research spine (backtest-verdict, market-impact) stands on an ASSUMED cost per side.
tv-exec writes down, for every order, the bid and ask it saw when the intent passed and the price it was filled at.
That pair is the realized cost, and this skill measures it so the assumption can be replaced by a number.

## The tool (ships with this skill)

`fill_quality.py` - pure stdlib plus the sibling reader exec-daybook/execchain.py; selftest 10/10:

```
python fill_quality.py C:\Autotrade\tv-exec\data\audit.chain.jsonl --assumed-bps 5 [--fee-bps 0] [--by side]
python fill_quality.py --csv fills.csv --assumed-bps 5     # symbol,side,order_type,bid,ask,fill_price,qty,decision_time,fill_time
python fill_quality.py CHAIN --json
python fill_quality.py --selftest
```

Per fill: `vs_mid_bps` = +(fill - mid)/mid for a buy, the sign flipped for a sell (positive = you paid), `beyond_touch_bps`
against the quoted side (0 = filled at the touch, positive = worse, negative = price improvement), `half_spread_bps`,
`seconds_to_fill` (fill event time minus the intent's time). Groups show n, mean, median, p90, worst and the share of
adverse fills. The verdict compares the mean realized cost (plus --fee-bps) with --assumed-bps using a normal 90%
interval of the mean: the whole interval above the assumption is COSTS_UNDERSTATED, the whole interval below is
COSTS_OK, otherwise INCONCLUSIVE; under 20 fills it is TOO_FEW and the figures are printed as early numbers.

Real run 2026-10-23 (one paper fill of F): 4.2 bps vs mid, 0 beyond the touch (filled at the ask), 3.5 s to fill;
TOO_FEW.

## Uses and limits

- A market order filled at the touch costs exactly the half-spread vs mid; "beyond touch" isolates what the broker
  or the market added on top. Limit orders can show negative beyond-touch (improvement) and long fill times; compare
  them by `--by order_type`.
- The quote is the one the intent saw, which on the paper tier comes from the feed, not from the broker. A feed /
  execution-venue mismatch shows up here as a consistent beyond-touch cost; name the venues when you report it.
- Fees are not on the chain; pass the venue's real per-side fee with --fee-bps (an execution-venue fee, never a
  feed venue's - see lock-preflight's cost-role tag).
- The interval is a normal approximation and the fills are treated as independent. Burst fills of one decision are
  not independent; group by strategy or look at medians when a few fills dominate.
- Orphan fills (events for orders the chain never saw) are excluded from the measurement.
