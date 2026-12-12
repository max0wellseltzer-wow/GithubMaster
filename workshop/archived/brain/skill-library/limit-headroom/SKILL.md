---
name: limit-headroom
description: Room left right now under each of Max's signed money limits (PLAN section 16, D173, tv-exec limits.toml) - per order, per asset position, gross (the live ceiling min(max_gross, live_capital) with --live), today's loss and total loss - plus each plan's slice from trading_plans.toml (used, room, distance to its drawdown halt, per-position share cap), the largest quantity sendable in ONE order per symbol at its mark, and how many max-size orders at an assumed adverse move reach today's stop; --propose prices one order exactly as tv-exec's certificate and plan checks do and names the BINDING term. Read-only. Use this whenever Max asks how much more he can send, how big an order can be, why an order would be refused, which limit or plan rule binds, how far the day is from a stop, or when sizing any order or plan slice against the signed limits. Pairs with exec-daybook (shares its chain reader), position-sizer (what size is wise; this one says what size is allowed), live-preflight and lock-preflight.
---

# limit-headroom

tv-exec refuses an order with one code and never says how much WOULD have passed. Max's question is the other way
round: "how much room do I have?" This skill answers it with the same arithmetic the engine uses (exposures may sit
at a cap, losses must stay strictly below theirs; plan slice and per-position share from the dial's guardrails),
so a PASS here is a PASS there for the same book and price.

## The tool (ships with this skill)

`headroom.py` - pure stdlib (tomllib) plus the sibling reader exec-daybook/execchain.py; selftest 12/12:

```
python headroom.py                                     # tv-exec limits.toml + audit chain + C:\Autotrade\trading_plans.toml
python headroom.py --mark F=11.96 --mark MES=5800      # marks for symbols (the chain holds last fill prices only)
python headroom.py --live                              # gross against min(max_gross, live_capital)
python headroom.py --propose F buy 3 11.96 --plan paper-spread [--mult 5]
python headroom.py --limits L.toml --chain C.jsonl --plans P.toml --adverse-pct 10 --json
python headroom.py --selftest
```

The report: LIMITS_UNSET names first (tv-exec refuses everything while any is empty); the book; a cap / used / room
table for gross, today's loss, total loss; per symbol the position room and three quantities - the largest ONE order
(max_order / price), the most that can be added before the position cap, before the gross cap - and the smallest of
them as "sendable now"; the stops line (a max-size order losing the adverse percentage costs X; N such losses reach
today's stop, M the total stop); and per plan: tier, class, spread, slice, used, room, lost vs its drawdown halt,
per-position cap, PLAN HALTED when reached.

`--propose` prints every term with its figure, cap, share and ok/OVER, the verdict, and the term with the highest
share marked BINDING. Exit 0 on PASS, 1 on REFUSE. The plan terms follow exec/plans.py (NO_PLAN, PLAN_MARKET,
slice, per-position share); the drawdown-halt and tier checks are reported in the headroom table, not here.

Real run 2026-10-23 (paper chain, F held 1 at $11.96): gross room $488.04; one order of F <= 4 shares; a 3-share buy
in plan paper-spread passes all five signed terms (order 72% of $50) and is REFUSED by the plan's 32.5% per-position
share ($35.88 vs $19.50) - the plan's dial, not §16, is what binds at this size.

D186 (2026-10-24) changed two things here. The plan book is read through tv_core.tradeplan itself when tv-core is on the
machine, so mods and per-plan LEVELS apply: the per-position share is a suggestion by default and the propose row shows
`level` and `advice` instead of OVER unless the plan puts it at rule level. And limits.toml's `[paper]` table (the
$100,000 paper budget (D189)) is used for paper runs; `--live` reads the top-level D173 law. Same order, two answers:
100 PLTR at $27.50 in plan long-shot is PASS on paper (order 3% of $100,000) and REFUSE live (5500% of $50).

## Uses and limits

- Marks: the chain carries fills, not quotes, so "used" and the per-symbol quantities are at the last fill price
  unless you pass --mark. For a position that moved, pass the current price.
- The plan slice "used" counts only fills whose intent named the plan; orders sent without a plan (the 10-21 smoke
  test) count toward the signed limits but toward no plan - which is also how tv-exec sees them.
- The stops line is an assumption dial (default a 10% adverse move on a max-size order), not a forecast.
- Allowed is not wise. position-sizer / vol-targeting say how big a position should be; this says how big it may be.
- The arithmetic was copied from exec/certificate.py, exec/plans.py and tv_core/tradeplan.py on 2026-10-23. If those
  change, re-run the selftest against a tv-exec roundtrip and update this copy (the daybook's reader imports the
  real Book, so position and P&L figures track tv-exec automatically; the cap rules here do not).
