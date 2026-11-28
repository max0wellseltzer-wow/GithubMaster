---
name: max-data-resources
description: "What Max has and allows for market data (2026-10-19) - TradingView 2nd-cheapest tier + MCPs on request, MetaEditor/MT5 and anything on the desktop, any free software; his free-data picks"
metadata:
  node_type: memory
  type: user
  originSessionId: 1758d721-106a-47ca-adf6-d12d57b1be3a
  modified: 2026-10-20T02:57:01.127Z
---

Max (2026-10-19): "use everything reccomended and keep in mind I am willing to use all free software on the internet,
I have Trading views second cheapest tier and can supply you with MCPs, and I have and am willing to allow you to use
meta editor and anything else on this desktop."

- **Chosen free sources (plan §25.10 "use" column):** Gemini (crypto, live), Alpaca IEX (US stocks/ETFs and the ETF
  proxies for indices/commodities, live; key already set), ECB + Frankfurter (forex, daily).
- **TradingView:** his paid tier is the second cheapest; he can supply TradingView MCP servers. Still only the official
  MCP read-only tools (D1), no automation. Ask which real-time exchange add-ons the tier has before relying on it.
- **MetaEditor / MetaTrader 5** is on this PC and he allows its use (MT5 terminal + Python `MetaTrader5` package can
  read live prices from a broker/demo server). A demo account is a broker account: whether it counts under D22 is
  his ruling, asked once.
- **Any free software** from the internet is OK to install and use (keys stay in env vars, never in git).
- **D169 (2026-10-19): DATA-ONLY no-money logins allowed under D22:** AMP Global Clearing MT5 demo, moomoo ID
  (OpenD), OANDA practice, IBKR free trial; readers must refuse unless the account reports demo/paper and never call
  an order function. He asked for MORE desktop and online logins "for any and all live asset prices".
- **"anything unclear is fair game completly" (2026-10-19):** UNCLEAR terms = usable; EXPLICIT bans stay bans; never
  ask a vendor to clarify. State of play for every instance: C:\Autotrade\LIVE_DATA_STATUS.md.
- **Terms walls found:** TradingView §3 = display-only (no processing, no webhooks into code); CME blocked this PC's
  IP after one request (never contact cmegroup.com); free real-time CME into Python only via 14-30 day trials.

**How to apply:** when a data gap appears (futures, indices, options, FX live), check these routes before saying no
free source exists. Related: [[proof-gates-suggest-only]], [[no-repeat-questions]].
