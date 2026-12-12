---
name: traffic-light
description: Colours items red, amber or green by threshold rules per numeric column and writes an HTML board with the colour counts. Use this whenever Max has a table of strategies or jobs and wants a red-amber-green status board. Pairs with skill-health, rank-lens, tree-status and pov-core.
---

# traffic-light

A SENSE lens of the point-of-view family (engine: pov-core). A table of numbers asks to be read; a status board is seen. This lens colours every cell and every item. With rules (`column op value:colour`) an item takes the worst colour among the rules it matches and is amber when none match. Without rules each numeric column is split into terciles with its direction guessed from its name (drawdown, turnover, cost, loss... lower is better) and the item takes its mean cell colour. The board is a self-contained HTML table.

## The tool (ships with this skill)

```
python traffic_light.py --selftest
python traffic_light.py <items.json|table.csv> [--opt rules="sharpe>=1:green;drawdown>0.3:red"] [--opt out=board.html] [--json]
```
```python
from traffic_light import apply
apply("strategies.json", rules="sharpe<0.5:red;sharpe>=1:green", out="board.html")["stats"]
```
Example: `RED   momentum - cells sharpe green, turnover red, drawdown red`

## Uses and limits

- Tercile mode is relative: in any set, about a third of cells are red even if every item is fine. Use rules for absolute thresholds.
- Direction guessing is by column name. A column called something unexpected is treated as higher-is-better.
- Without `out` the board goes to the system temp folder. Paper-only for trading tables.
