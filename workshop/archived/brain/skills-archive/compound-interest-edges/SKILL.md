---
name: compound-interest-edges
description: Let confirmed results pay for the next research - from a ledger of forward PAPER returns per edge and date, only CONFIRMED edges count (candidates, retired and moonshots are UNCOUNTED), they are equal-weighted into a compounding equity line, and the next test budget (tests, compute hours or alpha - never trading money) = base * (1 + reinvest * (equity - 1)) clamped to a floor and cap, dropping to the floor in a HALT once equity draws down past a limit until a new equity peak. Use this whenever Max asks how many tests or how much compute the research lane has earned, wants budget to follow confirmed forward results instead of enthusiasm, or a lane's budget should shrink after its confirmed edges lose. Paper-only. Pairs with significance-budget, forward-score, kelly-sizing and paper-only.
---

# compound-interest-edges

Catalogue name: `compound-interest-edges` (#100, "a forward-scored edge x reinvestment": money begets testing).

## The problem

CATALOG_JUDGED.md row 100 (2026-10-16) is UNBUILT: "returns from confirmed edges fund the next test's budget". The research budget today is set by attention. The strategy state of 2026-10-07 named trend-following drawdown control as the one real edge, but no rule ties testing effort to how that confirmed edge is actually doing forward. Unconfirmed candidates with big backtests compete for the same effort. This makes the link explicit and paper-only: budget units are tests or hours, never orders.

## Procedure

1. Keep `ledger.csv` with `date,edge,status,ret`, where ret is the period's forward paper return of that edge, taken from forward-score.
2. Run the tool with your base budget and policy: reinvest share, floor, cap and halt drawdown.
3. Use the last line, `next budget N`, as the number of tests or hours for the next cycle. In HALT, run only the floor budget and spend it on diagnosing the confirmed edge.
4. Promote an edge to CONFIRMED only through the forward pipeline, never by hand, to raise the budget.

## Tool

```
python compound_budget.py ledger.csv --base 10 --reinvest 0.5 --floor 2 --cap 40 --halt-dd 0.2
python compound_budget.py --selftest
```
Output (demo ledger, ten +2% days then -25%): `2026-10-10  1  1.2190  0.000  11.10 RUN`, `2026-10-11  1  0.9142  0.250  2.00 HALT`, `next budget 2.0 (10 unconfirmed rows not counted)`.

Selftest: 7 checks (candidate returns uncounted, gains raise the budget, cap clamp, a 25% loss halts at the floor, a new peak lifts the HALT, no confirmed edges keeps the base, CRLF CSV). **Planted 1, caught 1.** Counting every status failed 2 checks.

## Limits

Equal weight across confirmed edges. A date with no confirmed row leaves equity flat. The policy numbers are judgement calls; write them in a decision row.

Pairs with significance-budget (alpha spent per family), forward-score, kelly-sizing and paper-only.

## Provenance

`skill-foundry dry run 2026-10-16: compound-interest-edges: PASSES ALL GATES`. Finder top hit: event-stacking, norm 0.31.
