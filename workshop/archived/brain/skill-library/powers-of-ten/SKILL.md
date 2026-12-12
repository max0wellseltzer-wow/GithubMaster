---
name: powers-of-ten
description: Re-expresses each quantity in a text or a series' mean step at per-trade, per-day, per-year and per-decade scales and marks where it crosses from negligible to material. Use this whenever Max hears that a cost or edge is small or big and wants it at every time scale. Pairs with fermi-estimate, unit-swap and pov-core.
---

# powers-of-ten

A **scale** lens on the time axis. Like the Eames film, it holds one quantity and zooms out: per trade, per day, per year, per decade. "Costs are small, maybe 5 bps" is true per trade. At ten trades a day it is a 126% annual drag.

## The tool (ships with this skill)

`powers_of_ten.py`: pure stdlib on top of pov-core. Selftest 7/7.

```
python powers_of_ten.py <file|text|series> [--opt trades_per_day=10] [--opt days_per_year=252] [--json]
python powers_of_ten.py --selftest
from powers_of_ten import apply, ladder
```

Example (pov-core probe text):

```
[powers-of-ten] (text) 1 quantity(ies) on the trade/day/year/decade ladder; 0 already material per day or sooner
  - 5 bps per trade (assumed) -> 5 bps/trade, 50 bps/day, 1.26e+04 bps/year, 1.26e+05 bps/decade; material from the year scale; as a compounding cost keeps 28.4% of capital per year, 0.00034% per decade
```

A quantity goes on the ladder when the words after it state its period, or when it is a bps figure or stands near a cost word with no period stated, which is read as per trade and marked assumed. A total, a budget, a share of something, or a % or $ with no cost word near it is listed as not a rate and never scaled. bps and % quantities also get a compounding-cost line. Material means 100 bps or $1,000 by default (`material_bps`, `material_usd`). A series uses its mean step in bps, with `steps_per_day`.

## Uses and limits

- The base-period guess comes from nearby words: a cost word within four words of the number, or a bps unit, makes it per trade (assumed).
- Linear scaling plus a cost compounding line. A positive percent is still shown as a cost. For compounding over N steps, use long-now.
- Paper-only. These are scale views of claimed numbers, not P&L.
