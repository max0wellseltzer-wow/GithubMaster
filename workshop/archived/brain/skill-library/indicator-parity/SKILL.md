---
name: indicator-parity
description: Align a ported indicator's output with a TradingView CSV export bar by bar after warmup and issue a parity certificate (max abs and rel diff, first divergent bar, PASS or FAIL at a tolerance). Use this whenever Max ports a Pine indicator to Python or exports a chart to validate one. Pairs with lag-audit and second-source.
---

# indicator-parity

Mined evidence:
- Venture V11 in memory `autotrade-ventures.md` reads "Port + verify TradingView indicators - port + deletion test + parity certificate".
- Max said: "the ADAUSDT file created tonight is for validating a indicator" (`tv-screener/validation/volumedivergence__OKX_ADAUSDT__1h.csv`).

A port is only trusted once it matches TradingView bar for bar, and the certificate is the artifact a V11 client would get.

## The tool (ships with this skill)

`parity.py` - pure stdlib, selftest 7/7, read-only.

```
from parity import certify, load_tv, port
python parity.py --tv export.csv --col "Volume MA" --port sma:Volume:20 --warmup 19
python parity.py --tv export.csv --col "Active RSI" --ours ours.csv --ours-col rsi --abs-tol 0.005 [--min-bars 50]
python parity.py --selftest
```

How it works:
- **Loading.** `load_tv` reads TradingView's "Export chart data" CSV. Unix or ISO times are accepted, and repeated column names become `Plot#2`.
- **Alignment.** `certify` aligns on bar time and skips `warmup` bars.
- **Divergence.** A bar diverges when `|ours - theirs| > abs_tol + rel_tol*|theirs|`. A value present on only one side also diverges.
- **Output.** max abs and max rel diff, the worst bar, the first divergent bar, the divergent count, and PASS/FAIL.
- **Short overlaps fail.** Fewer than `--min-bars` compared bars is a FAIL.
- **Default abs_tol** is half a unit in the last decimal TradingView printed.
- **Built-in ports** (`sma`, `ema` with SMA seed, `rma`) run on the export's own columns.

Real run (2026-10-16) on Max's OKX:ADAUSDT 1h volumedivergence export:
- `sma:Volume:20` vs the export's `Volume MA` gives a PASS over 281 bars after 19 warmup.
- max rel diff 1.3e-15, so the indicator's volume MA is exactly `ta.sma(volume, 20)`.

## Uses and limits

- It certifies one column against one export. Run it on every plotted output and every flag column.
- Warmup is the first trap: TradingView had history before the export window and the port did not. Set `--warmup` to the indicator's longest lookback. For recursive indicators (EMA, RMA) use more, since the seed decays slowly.
- TradingView revises recent bars (memory `autotrade-wiring.md`). Export after the bars have closed, and do not certify the live bar.
- A PASS on one symbol and timeframe is not a PASS everywhere.
- Instant.
