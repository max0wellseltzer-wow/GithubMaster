---
name: bid-ask-trade
description: Keep a PAPER trade record in money terms where both sides are pre-registered and the spread is charged - register a trade with its entry thesis AND its exit thesis hashed before it opens, fill long entries at the ask and exits at the bid (short the reverse) from the quote you saw, refuse a close whose exit thesis was edited, refuse backdating, crossed quotes and unregistered trades, hash-chain every row, and report gross mid-to-mid against net after spread and fees. Never places an order, never calls a broker, imports no network module. Use this whenever Max wants a forward record in dollars, asks "what would this have made after the spread", wants to paper trade a signal honestly, or a forward hit rate needs to become a P&L. Pairs with paper-only, market-impact and forward-score.
---
# bid-ask-trade

Catalogue name: bid-ask-trade (#52, CROSS_POLLINATION #49, "a BUY thesis x a SELL thesis"; graded DEFER there
"needs paper-trading infra; honest once built"). PAPER ONLY - this file is not a trading client.

## The problem
The forward lane records predictions and hits; it has no record in money terms. A backtest P&L is mid-to-mid and
the exit is chosen after the fact; market-impact prices a trade's cost in a model; paper-only forbids live orders.
What is missing is a paper ledger in which (1) the exit rule is written down before the entry, so a winning trade
cannot be closed "because it looked done", and (2) every fill pays the quoted spread. CATALOG_JUDGED row 52:
"A paper-trade ledger where both sides are pre-registered and the spread is charged ... forward record in money
terms". The 2026-10-13 lane verdict "reversion cost-killed" (research-spine memory) is what an uncharged spread
hides.

## Procedure
1. Write two short text files: the entry thesis and the exit thesis (the rule, not a target you will move).
2. `register` the trade with side and qty and both files. Their hashes go in the ledger (CRLF-insensitive).
3. `open` with the bid and ask you actually saw, strictly after registration. Long fills at the ask, short at
   the bid.
4. `close` with the quote you saw and the exit thesis file. If its hash differs from registration the close is
   REFUSED - the exit rule was edited. Long exits at the bid, short at the ask.
5. `report` shows per trade gross (mid to mid), the spread paid, fees (`--fee-bps`, both legs) and net, and
   re-verifies the hash chain: an edited row prints CHAIN BROKEN and exits 1.
6. Going live is not a flag here. It is a separate human decision under paper-only (D22 / D84).

## Tool
```
python bid_ask.py register --ledger paper.jsonl --trade btc-1 --side long --qty 0.1 --entry-thesis entry.txt --exit-thesis exit.txt --now 2026-10-16T10:00Z
python bid_ask.py open  --ledger paper.jsonl --trade btc-1 --bid 67000 --ask 67020 --now 2026-10-16T10:05Z
python bid_ask.py close --ledger paper.jsonl --trade btc-1 --bid 67400 --ask 67430 --exit-thesis exit.txt --now 2026-10-18T09:00Z
python bid_ask.py report --ledger paper.jsonl --fee-bps 10
  bid-ask-trade (PAPER): chain OK
    btc-1        long  gross +40.5000  spread -2.5000  fees -13.4420  net +24.5580
    TOTAL        gross +40.5000  spread -2.5000  fees -13.4420  net +24.5580
python bid_ask.py open --ledger paper.jsonl --trade nope --bid 1 --ask 2
  REFUSED: trade nope was never registered - both sides must be pre-registered      (exit 2)
python bid_ask.py --selftest     # 12 PASS lines, SELFTEST OK
```
(Demo numbers are invented quotes, not market data.) `--now` defaults to the clock; pass it when replaying.

## Proof
Selftest 12/12. Planted 10, caught 10 (entry filled at mid, exit filled on the wrong side, open allowed at the
registration instant, exit-thesis check removed, backdating allowed, crossed-quote check loosened, chain check
weakened to "prev present", CRLF normalisation dropped, exit-leg fee dropped, `import socket` added - the
PAPER-ONLY import scan catches it). Two plants survived the first selftest (crossed quote masked by a thesis
refusal; CRLF only at end of file) and earned isolated cases.

## Provenance
skill-foundry dry run 2026-10-16: `bid-ask-trade: PASSES ALL GATES (dry run - nothing created)` (top finder hit
pre-register norm 0.21). [REAL: unbuilt/CATALOG_JUDGED.md row 52; CROSS_POLLINATION_SKILLS_2026-10-13.md #49]

Pairs with paper-only (the boundary), market-impact (cost beyond the quoted spread), forward-score, pre-register,
hac-forward (significance of the net returns).
