---
name: p-charge
description: Charge a p-value for how many things were tried, or run Holm over a list of p-values. Use when a report gives a small p from a search or several tests.
---

# p-charge

`python -I -B scripts/charge.py P TRIES` or `charge.py holm P1 P2 ...`. Assumes independent tries, which overstates the charge when tries are correlated.

Parents: edge-adversary's SELECTION death x traps X5 and X12

Status: Tool: its selftest passes; its usefulness here is not yet measured.
