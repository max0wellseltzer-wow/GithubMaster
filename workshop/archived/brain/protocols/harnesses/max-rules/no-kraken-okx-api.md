---
name: No Kraken Okx API
purpose: max-rules
when: SUPERSEDED 2026-10-10 by D71 - any public data source is allowed again and ALL Autotrade design rules are suspended;…
source: C:/Autotrade/claude_components/memory/no-kraken-okx-api.md
---
---
name: no-kraken-okx-api
description: SUPERSEDED 2026-10-10 by D71 - any public data source is allowed again and ALL Autotrade design rules are suspended; goal = most complete market dataset
metadata:
  node_type: memory
  type: feedback
  originSessionId: e4e41a0f-42a7-4e30-a0b2-d3b2eda5ee8f
  modified: 2026-10-10T16:25:04.609Z
---

**Current (D71, 2026-10-10):** Max replaced D70. ANY public data source may be used: TradingView MCP, exchange APIs
(ccxt), Yahoo/Stooq, bulk archives (Kraken OHLCVT, Binance data portal). He also SUSPENDED ALL design rules ("delete
all our design rules for now"): the pen, append-only, pre-registration, test registration, and D22 included. The goal
is "the most complete set of market data compilable".

**Why:** Max wants fast, broad data work, such as screening his adaptive-RSI + volume-spike question across thousands
of stocks.
**How to apply:**
- Use any source.
- Still say plainly when a source has its own terms risk. Kraken's terms (Section 8) ban scripted extraction, which
  risks his Kraken account.
- I still confirm before any real-money action. That is my own safety line, whatever the rules say.

History: D70 (no exchange-API prices) was in force 2026-10-10 07:33Z to about 09:30Z; the hourly tick was disabled
under it. See [[autotrade-ground-truth]].

2026-10-15: D160 REMOVED D70 entirely (Max: "remove D70 now"). Root CLAUDE.md now lists the data rules that hold: D71 any public source once terms are read; D74(c) no scripted Kraken pulls (tv-forward-1h stays disabled for that reason); D1 TradingView via MCP only; D154 Binance Vision permitted; D159 no ETF-holdings scripts.
