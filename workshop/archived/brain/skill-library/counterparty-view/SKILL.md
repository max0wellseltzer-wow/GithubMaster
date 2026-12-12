---
name: counterparty-view
description: Name who takes the other side of each strategy, trade or market claim, why they would, and what the turnover pays them in spread. Use this whenever Max looks at a strategy or a confident market call and wants to know who is on the other side. Pairs with market-impact, pair-trade-vet and paper-only.
---

# counterparty-view

A **vantage** lens that sits in the other side's chair.

- **Items:** for each strategy (name, sharpe, turnover, drawdown) it names the textbook counterparty archetype and why they trade, such as hedgers buying insurance from carry, or forced sellers behind reversion. It computes the spread that turnover pays market makers (turnover x spread_bps) and marks items whose return per unit of drawdown is below the median: there the other side may be the informed one. A strategy with no nameable counterparty is flagged UNKNOWN.
- **Text:** each trade or market claim is rewritten as the bet the counterparty is making, with buy/sell, rise/fall, never/at least once and will/will not flipped.

## The tool (ships with this skill)

```
python counterparty_view.py <items.json|table.csv|text> [--opt spread_bps=10] [--json]
python counterparty_view.py --selftest
```

```python
from counterparty_view import apply
v = apply([{"name": "carry", "sharpe": 0.8, "turnover": 0.5, "drawdown": 0.3}])
```

Example finding: `carry: other side = hedgers buying insurance from you; why: they fear the crash you are short; you earn until it comes; turnover pays market makers ~5 bps/yr`

## Uses and limits

- Paper-only. The archetypes are textbook heuristics matched on the strategy's name, not market data, and spread cost is a flat assumption.
- The text flip is word-level, so negations and sarcasm can come out odd.
- It names who is plausibly on the other side, not who actually is.
