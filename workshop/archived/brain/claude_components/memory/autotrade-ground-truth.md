---
name: autotrade-ground-truth
description: "What Autotrade ACTUALLY does, read from code 2026-10-10 - only the hourly forward job runs; 0 cards ever locked; deep data barely wired; read HOW_AUTOTRADE_WORKS.md before claiming anything"
metadata:
  node_type: memory
  type: project
  originSessionId: e4e41a0f-42a7-4e30-a0b2-d3b2eda5ee8f
  modified: 2026-10-10T07:34:59.969Z
---

On 2026-10-10 Max said "you don't understand the very code you are working on" after I repeated stale notes: I had
called data the bottleneck while 9 GB of Kraken history sat on disk. I rebuilt the picture from code, with
file:line citations, in C:\Autotrade\HOW_AUTOTRADE_WORKS.md. Re-read that file (and spot-check it) before stating
how the system works.

Ground truths, all verified on disk 2026-10-10:
- The only self-running part was the Windows task Autotrade\tv-forward-1h (:02 hourly; OKX 50 coins 1h + Kraken LTC 1d).
  It was DISABLED 2026-10-10 07:33Z under Max's rule (no Kraken/OKX API prices, see [[no-kraken-okx-api]]). Nothing
  runs on its own now.
  forward.chain.jsonl had 9,884 entries.
- Tries Log: 3 real tries plus 11 named fixtures. 0 cards ever locked, so 0 CONFIRM tests have ever run.
- The deep Kraken archive is converted only for BTC/ETH/LTC/XRP daily; only r1_holdout_look.py reads it. 17
  experiments read the overwritten ~720-bar REST cache.
- Never run or empty: tv-harvest, tv-ledger CLI (a stub), tv-guard hook (not installed), tv-lab (1 line), the
  certificates chain, and the governance chains (empty).
- 24 of 43 tv_core modules have no importer outside tv-core.
- Binance bulk download started 2026-10-10 (experiments/binance_bulk.py into data/binance/, resumable).

**Why:** a confident claim from an old note cost Max's trust twice in one day.
**How to apply:** before any claim about what the system does or holds, open the file or count the records in
this session. See [[autotrade-strategy-state]] (dated; its data caveat was superseded).
