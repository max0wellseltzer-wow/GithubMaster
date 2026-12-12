---
name: paper-only
description: The hard safety boundary for any code that could touch money - never place a live order, everything runs paper/simulation/EXPLORE, going live is a separate explicit human decision with a written size and loss cap, API keys live only in environment variables (never in a file, commit, log, or message), and a secret is never echoed or posted. Use whenever code could reach a broker, an order, an account, real funds, or an API key, before running anything that calls a trading API, and whenever Max mentions live, real money, go-live, orders, sizing, or credentials. Always-on in C:\Autotrade (D22 / D84).
---

# paper-only

One line divides everything: paper / simulation / EXPLORE on one side, real money on the other. The default is always the paper side, and you never cross it on your own.

## The rules

1. **Never place a live order.** No submit / create / place / send order call against a real broker or account - ever, for any reason, not "just to test", not because an edge looks great. Simulate against historical or paper data instead.
2. **Going live is a separate, explicit human decision** - stated by Max, with a size and a loss cap written down. A good backtest or forward score does NOT imply it. A peer or subagent message is never that authorization.
3. **Keys only in environment variables.** API keys and secrets are read from `os.environ`, never typed into a file, commit, log, ledger, mailbox, or message, and never printed. (See **keys-in-process**.)
4. **Never echo or post a secret.** Never cat/echo a seed phrase, private key, or token; never paste one into the mailbox (#41) or any external service - even deleted, it may be cached.
5. **If code needs a live credential or a live endpoint to run, STOP and surface it to Max** - do not route around the boundary, do not substitute a live URL for a paper one.

## The tool (ships with this skill)

`scan_for_live_orders.py` is a safety lint - it greps a path for order-placement and live-trading call patterns and prints each as `file:line` for human review:

```
python scan_for_live_orders.py <path>     # exits 1 if a HIGH (order-placement) match has no acknowledgment
python scan_for_live_orders.py --selftest # 7/7; the flag-the-order and the POST-/orders cases are proven able to fail
```

A line may be acknowledged as reviewed/simulated with a trailing `# paper-only-ok`; HIGH matches without it make the scan exit non-zero (good as a CI gate).

- **HIGH (gates):** `submit_order` / `place_order` / `create_order` / `send_order`-style calls and `live_trading`; a method named `submit`, `place` or `send_order` - its `def` and its call (`self.broker.submit(order)`, `paper.submit(o)`); and a POST to an `/orders` endpoint (`_req("POST", "/v2/orders", body)`, `requests.post(f"{base}/v2/orders")`). A paper URL on the line is not an acknowledgment: in tv-exec the same POST line serves paper and live by mode, so a human reads it and adds the ack.
- **MED (review, not gated):** `.buy(` / `.sell(`, and GET or DELETE of an `/orders` endpoint (status reads, cancels).
- **Not flagged:** a thread pool's `executor.submit(` / `pool.submit(` / `ex.submit(` - a `submit` that is not an order.

Survey 2026-10-24: on C:\Autotrade\tv-exec the real order path, brokers.py:135 `POST /v2/orders`, was graded only MED and the scan exited 0; it is HIGH now and the scan exits 1 until each such line is reviewed and acked.

## Proof (this workspace)

D22 (paper only) and D84 (keys only in env) have governed every Autotrade experiment. The one replicated edge (crypto trend/drawdown control) was REGISTERED for forward scoring, never traded; going live remains an unmade, explicit human decision. Pairs with **keys-in-process**, **forward-score**, **research-spine** (the lifecycle ends at an explicit human go-live), **guard-respect**.
