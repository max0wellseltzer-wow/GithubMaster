---
name: plan-item-leverage-order
description: Orders plan items by how many others depend on them and how cheap their check is. Use this whenever Max has a long plan list and asks what to start.
---

# plan-item-leverage-order

1. Take the items as nodes with stated dependencies.
2. Use pk.py order on a CLAIMS.json with decider_cost.
3. Mark headline items and put them last.
4. Print the top three with the one check each.

Parents: topo-sort (waves and critical path) x boundary-view (items near a threshold) x STEERING cheap decider first

Status: Method using protocol-kit's commands; not yet tested on this project.
