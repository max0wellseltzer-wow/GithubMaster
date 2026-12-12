---
name: flux-balance
description: Verify that flow is conserved through a network - inflow equals outflow at every internal node - and localize the leaks (nodes that gain or lose flow they shouldn't), with sources and sinks exempt. Use this whenever Max has a flow/pipeline/budget/supply-chain/data-flow network that must conserve, wants to find where throughput leaks or is phantom-created, validate a routing, or asks "does this balance / where's it leaking?". Pairs with conserve-check and osmosis.
---

# flux-balance

In a steady-state network - a metabolism, a pipeline, a power grid, a budget, a data flow - whatever enters an internal node must leave it; nothing accumulates or vanishes except at the designated sources and sinks (Kirchhoff's law, flux balance analysis). A node where inflow ≠ outflow is a leak, a bottleneck, or a phantom producer - a bug. This sums the flow at every node and localizes the ones that don't balance.

## The tool (ships with this skill)

`flux_balance.py` - pure stdlib, deterministic, selftest 6/6:

```
from flux_balance import check
check(edges, sources=["s"], sinks=["t"])
# edges = [(u, v, flow), ...]; -> {balanced, imbalances: {node: inflow-outflow}}
python flux_balance.py --selftest
```

- Internal nodes must have inflow == outflow; declared `sources`/`sinks` are exempt. An imbalance's sign tells you the direction (surplus vs starved), and an UNDECLARED source shows up as an imbalance (which catches a phantom producer).

## Uses

Validating a pipeline conserves volume, a budget's allocations tie out, a supply chain balances, a data-flow graph neither drops nor duplicates records, a routing conserves packets. `flux-balance` checks conservation ACROSS a whole network at steady state; `conserve-check` verifies a single quantity is unchanged across one transformation; `osmosis` is the dynamic that equalizes concentrations rather than checking a flow graph.
