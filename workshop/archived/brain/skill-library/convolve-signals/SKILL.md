---
name: convolve-signals
description: Build ONE consensus series from two independent feeds of the same quantity - align on common timestamps, measure the a-minus-b gap with a robust MAD scale, mark a print DISPUTED when the gap leaves k MADs, blame the feed that is further from its own neighbours and suppress only that print, then blur both feeds' surviving prints together with a triangular kernel; reports the constant bias between feeds, every suppressed print with the value the other feed implies, unmatched timestamps, and prints the consensus as ts,value on request. Use this whenever Max has the same price, volume or probability from two sources (TradingView and Alpaca, two exchanges, two scrapes), a single bad print would poison a signal, or he asks for "a clean series from both feeds". Pairs with second-source, data-hygiene, signal-fusion and feed-revision-rate.
---

# convolve-signals

Catalogue name: `convolve-signals` (#47; #44 in the 2026-10-13 doc, "signal-nulls x second-source").

## The problem

CATALOG_JUDGED.md row 47 (2026-10-16) is PARTIAL. second-source names each disagreement between two feeds, and signal-fusion ensembles two signals. Nothing produces the cleaned series itself. The wiring notes of 2026-10-09 record that TradingView revises recent bars, and the screener notes record candles that are not trade bars. A one-off spike in one feed then becomes a fake breakout. The consensus keeps what both feeds support and drops each feed's private prints.

## Procedure

1. Export both feeds as `ts,value` CSVs, or name the columns with `--ts-col` and `--val-col`. Timestamps must match exactly, so resample first if they do not.
2. Run the tool and read the report: the bias line (a constant offset is a definition difference, not an error) and each SUPPRESSED print. More than a few suppressed prints means the feeds disagree structurally; go back to second-source.
3. `--series` prints the consensus to stdout. Redirect it to a file for the signal.

## Tool

```
python convolve_signals.py a.csv b.csv [--k 5] [--w 2] [--series]
python convolve_signals.py --selftest
```
Output (demo feeds): `aligned 99 (only in a 1, only in b 0); bias a-b -0.04989691`, `SUPPRESSED feed a at 050: 150.0 (the other feed implies 105.01)`, `SUPPRESSED feed b at 070: 50.0 (the other feed implies 107.03)`.

Selftest: 8 checks (spike in a suppressed in a only, spike in b too, nothing else suppressed, consensus near truth at the spike, bias measured, unmatched timestamp counted, clean feeds suppress nothing, CSV blank skip). **Planted 1, caught 1.** Blaming the wrong feed failed 3 checks.

## Limits

When both feeds glitch at the same timestamp, the less-wrong one is kept. The local-median blame needs neighbours, so the first and last bar are weak. k = 5 MAD is a judgement call.

Pairs with second-source, data-hygiene, signal-fusion and feed-revision-rate.

## Provenance

`skill-foundry dry run 2026-10-16: convolve-signals: PASSES ALL GATES`. Finder top hit: feed-revision-rate, norm 0.32.
