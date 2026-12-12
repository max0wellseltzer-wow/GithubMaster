---
name: screener-features-2026-10-11
description: "tv-screener gained plot-vs-plot rules, a per-signal track record ([track]) and an HTML results page on 2026-10-11; red team run 1 is 14/14 fixed; Linux CI is fully green"
metadata:
  node_type: memory
  type: project
  originSessionId: a77daacc-bb55-495d-9783-a896a45d67e6
  modified: 2026-10-11T06:45:35.439Z
---

On 2026-10-11 Max asked to clean up errors in essential code, then to "surpass the competition" in asset screening.
Landed and pushed (a77daacc), each test-first:
- Red-team fixes:
  - F3 (HIGH, closed-bar reference: exchange time at request START on a monotonic anchor), tv-screener ef8456d.
  - F10 (value trust per depth) and m1 (stability runs checked for engine misreads), af74ba4.
  - Red team run 1 is 14/14 fixed.
- Plot-vs-plot conditions: `other = "<plot>"` on a signal, rules gt/lt/cross_above/cross_below. Rows say
  `cross_above:<plot>`. Proven equal to the engine's ta.crossover/crossunder on every bar (0760531).
- `[track]` config section (hold_bars, cost_per_side, cost_source REQUIRED, reps, seed): per-signal track record vs
  random timing over the newest half of history. Outputs `<run>.track.csv` and `.track.pooled.csv` (8871198).
- `<run>.html` results page after every finished screen. `python -m screener page <config>` rebuilds it, and
  `report --kind track` lists the track rows.
- Linux CI fully green since run 38114514663:
  - tv-core d775a54: Windows ctypes behind sys.platform, plus a test that type-checks tv_core for linux and win32.
  - The CI-L4 diagnostic step was removed (c6d38fc).

**Why:** the screener's edge over online screeners is trust (proven Pine parity, repaint and stability checks) plus
honesty about what a signal has been worth. These features make that visible.
**How to apply:** for screener demos, the deep Kraken daily history converted per symbol is at
tv-screener/cache/kraken_ohlcvt/<SYM>_USD__<hash>__1d.csv; copy and rename it to <SYM>_USD__1d.csv for provider = "csv".
Still open: the fast path (screener/fast, another session's) does not support `other` yet. request.security
(multi-timeframe) is not supported. Related: [[github-setup]], [[machine-memory-limit]].
