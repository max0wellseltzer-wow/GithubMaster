---
name: warmup-sufficiency
description: Before a screener or forward config ships a `bars =` setting for a long-memory indicator (ADX, RSI, EMA, ATR - anything built on ta.rma or ta.ema), measure how many bars it needs - run the indicator on the newest N bars and on the newest half of them, exactly as tv-screener's history-stability check does, and find the smallest N from which the last value's relative difference stays under stability_tolerance (1e-4) for every larger N. Prints per symbol the difference at each N, STABLE_FROM, and whether a planned bars value would come out OK or OK_NO_VALUE (value withheld). Use this whenever a config sets bars / min_bars / lookback for an indicator, a live run writes OK_NO_VALUE or WARMUP_UNSTABLE rows, a feed serves only a few hundred bars (Gemini daily ~363), or a card picks a bars number. Companion to indicator-parity (TradingView parity after warmup) and data-hygiene.
---

# warmup-sufficiency

Where it came from: erratum E84 (tv-screener/errata.md, 2026-10-19, GT179). `config/fwd_gemini_adx_1d.toml` shipped
with `bars = 300` ("the card's number") and the first live Gemini tick wrote all four daily ADX rows OK_NO_VALUE:
"ADX(14)'s Wilder smoothing had not converged, so the full- vs half-history check (stability_tolerance 1e-4
relative) withheld it (measured 1.5e-4 BTC, 1.4e-4 ETH at 300 bars)". The CONFIRM route reads only OK ADX rows, so
every decision would have been ADX_MISSING. Fixed to 360 after the config had landed. Measuring first costs seconds.

## Procedure

1. Get the bars the feed really serves (the screener cache CSV, or a probe), oldest first.
2. `python warmup.py adx <csv per symbol> --config-bars <planned bars>` with the indicator's own lengths.
3. Ship `bars` >= the largest STABLE_FROM over the symbols, with margin (the difference is not monotone in N, and
   the newest bar changes every day). If the feed cannot serve that many bars, say so in the config comment: the
   value will sometimes be withheld.
4. Pin the chosen number with a test, as tests/test_gemini_adx_config.py does.

## The tool

```
python warmup.py adx BTC.csv ETH.csv --length 14 --smooth 14 --tol 1e-4 --bars 100:360:20 --config-bars 300
python warmup.py rsi|ema|atr BARS.csv --length 14
python warmup.py --selftest                       # 9 checks
```

Exit 1 when `--config-bars` gives OK_NO_VALUE for any file. Pure stdlib, read-only. The indicators are a Python
re-implementation of Pine v6 semantics (ta.rma seeded by an SMA, ta.tr na on bar 0, ta.change na on bar 0,
division by zero na), matching tv-screener's indicators/adx_dmi.pine formula; they are not the PyneCore run itself.

## Receipt (real data, 2026-10-19, read-only)

`python warmup.py adx tv-screener/cache/gemini/{BTC,ETH,SOL,LTC}_USD_*_1d.csv --bars 100:360:20 --config-bars 300`
(Gemini daily bars 2025-10-26 .. 2026-10-18, 359 per symbol):
```
BTC_USD (359 bars) adx(14, 14) tol 0.0001
   first under tol: 260; STABLE_FROM 340; --config-bars 300: 1.3e-04 OK_NO_VALUE (value withheld)
ETH_USD (359 bars) adx(14, 14) tol 0.0001
   first under tol: 200; STABLE_FROM 300; --config-bars 300: 6.6e-06 OK
SOL_USD ...   STABLE_FROM 300; --config-bars 300: 8.3e-05 OK
LTC_USD ...   STABLE_FROM 280; --config-bars 300: 6.1e-05 OK
```
BTC at 300 bars: 1.3e-4, close to E84's measured 1.5e-4, and OK_NO_VALUE as the live tick was; at 359 bars 2.2e-5.
Run before the config landed, this would have said 300 is not enough for BTC.

## Uses and limits

- The numbers move with the data window: E84 measured ETH at 1.4e-4 on 300 bars ending a day earlier; today's
  window gives 6.6e-6. Measure on the window the config will see, and keep margin.
- The difference is not monotone in N (BTC: 1.2e-4 at 180, 1.0e-3 at 220). Use STABLE_FROM, not the first dip.
- It checks the value on the last bar only; firing stability over a window (WARMUP_UNSTABLE) is not measured.
- Four indicators are built in; add another as a function `f(rows, length, smooth) -> list[float]` in INDICATORS.
