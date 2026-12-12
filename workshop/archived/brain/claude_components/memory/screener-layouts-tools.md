---
name: screener-layouts-tools
description: "tv-screener layouts/live/replay/explain/doubt (2026-10-11): what each answers, real-data findings, traps hit"
metadata:
  node_type: memory
  type: project
  originSessionId: ce86f794-4b1d-4eca-9a98-f18c835dec15
  modified: 2026-10-11T21:46:26.847Z
---

Built 2026-10-11 for Max's "5 saved layouts A-E: order by volume gain; average conditions" ask (commits e951471,
8e28df0, c838291; record HYBRID_DOUBT_2026-10-11.md). layouts (condition language, bitmask Kleene logic, --ask by
name, centroid of settings), live (Coinbase matches -> 1m bars), replay (layouts over cached history + symbol-shuffle
luck test), explain (reverse screener + Venn atlas), doubt (TAILS REACH SEAM CLOCK ORACLE -> TRUSTED/FRAGILE).

Real-data facts worth remembering:
- Coinbase trade-built bars are NOT Coinbase candles (303/716 equal; Coinbase files some trades in the previous
  minute) - different definitions, never mix silently.
- Mean of raw volume ratios is ruled by illiquid stocks; replay uses log2.
- Cold reads of indicator .db files dominate screen time on this PC (~95%).
- `python -m screener.layouts` double-import trap: two Ref classes; fixed by handing __main__ to the imported main.

Later the same day (tv-screener, all landed with green checks; ledger section 7-8 has the queue and receipts):
- Max's REAL saved screens are `C:\Autotrade\screens\*.where` (9 files, the peer's dialect). `python -m screener.layouts --screens ..\screens`
  runs them through the layout engine (reuses fast.report.parse_where; all 9 identical to the latest table's own query).
- "Liquid" = close >= 5 and dv20 >= $1M (that convention is in the screens); `--universe liquid|liquid-stocks|stocks|funds` everywhere.
  Max said liquid stocks are "the only kind we will likely be buying": default to them when reporting.
- LatestSource answers from latest.db per stock only where the row is proven current (marker `<ind>.__has`), tails elsewhere; always
  prove auto == tails on the real cache before trusting a fast path. Results list hits most-liquid-first with sector/mcap; `@chg` and
  `@srank` (rank within sector among liquid peers) are computed fact columns; "volume change" defaults to the MEDIAN.
- doubt has 7 checks (+COVERAGE, +CIRCULAR); explain leaves a set's defining plots out; nightly_seal.py seals/scores layout orders
  (the frozen scorer seal_score.py must never change: LP-001's seal pins its hash).
- Plain-words guide for Max: MAX_START_HERE_SCREENER.md. Skills: screener-ask, command-tour, living-prompt, doubt-mind.

- SPEED (2026-10-11, tv-screener e7b5bd9): `<ind>.cols` column files (screener/colstore.py) + `latest.facts` (factstore.py) are DERIVED
  copies; readers use them only while vouched (sidecar `.sig`: no write to the tails db / latest.db since the last refresh) else fall
  back to the old exact paths. Nightly/rebuild: `python -m screener.colstore build --cache DIR`; audit: `... verify`. Read-only
  commands must not import PyneCore (tests/test_light_imports.py); a new module that imports pynecore needs `from . import pyne_patch`.
  Benchmarks + evidence: receipts/2026-10-11_build-advanced-stock-screener/speed/ (CPU seconds, not wall: other sessions load the PC).
  numpy is installed but NOT a declared dependency of tv-screener: do not use it unless Max approves adding it to pyproject.toml.

**Why:** these were each wrong once on real data; the next session should not rediscover them.
**How to apply:** answer Max's layout questions with `--ask ... --doubt`; quote the verdict line, not just the order.
Related: [[screener-features-2026-10-11]] [[autotrade-ground-truth]]
