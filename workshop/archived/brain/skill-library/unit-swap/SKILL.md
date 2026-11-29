---
name: unit-swap
description: Finds numbers with units in a text and converts time into money at an hourly rate, money into hours, and bps or percent into dollars on a notional. Use this whenever Max reads a cost in one unit and wants it felt in another. Pairs with powers-of-ten, fermi-estimate and pov-core.
---

# unit-swap

A **sense** lens: it changes the unit a number is felt in. "The rebuild takes 3 hours" sounds cheap, and "$150 of work" may not. "5 bps" sounds like nothing, and "$5 a trade on $10k" sounds like something. The lens re-expresses each quantity in the other currencies of attention: time, money and basis points.

## The tool (ships with this skill)

`unit_swap.py`: pure stdlib on top of pov-core. Selftest 7/7.

```
python unit_swap.py <file|text> [--opt rate=50] [--opt notional=10000] [--json]
python unit_swap.py --selftest
from unit_swap import apply, find
```

Example:

```
[unit-swap] (text) 3 quantity(ies) swapped; time found adds up to 4.5 h = $225
  - 3 hours = 3 h = $150.00 at $50/h = 7.5% of a 40-hour week
```

Conversions: time (ms to years) becomes hours, dollars and a share of a 40-hour week. Money ($5, 5 USD, $1.5k) becomes hours of work and bps of the notional. bps and % become dollars on the notional and hours of work. The lens uses its own unit regex with a word boundary after the unit, so "24 skills" is not read as 24 seconds.

## Uses and limits

- The rate and notional are your assumptions; the defaults are $50/h and $10,000. A month is 730 h and a year is 8,766 h, as wall-clock time, not work time.
- A percent is always read as a cost on the notional, even when it is a probability. Judge from context.
- A bar size ("1h bars", "2h signal, 6h filters", "timeframes 1h, 4h") is a chart setting and is not counted as time.
- Paper-only for trading costs.
