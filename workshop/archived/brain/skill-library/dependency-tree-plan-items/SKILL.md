---
name: dependency-tree-plan-items
description: Builds a dependency tree between plan items and orders them by leverage. Use this whenever Max asks what to build first from a list of plan cards or idea notes.
---

# dependency-tree-plan-items

1. List the items from PLANS_IN_USE.md or one section of plans/PLAN.md with their stated prerequisites.
2. Write CLAIMS.json with deps and decider_cost, then run pk.py order.
3. Run pk.py spof to see which assumption every surviving item rests on.
4. Report foundations first, cheap deciders second, headline items last.

Parents: topo-sort (Kahn order and waves) x card-build-receipt (one receipt per card) x TRIAGE dependency tree

Status: Method using protocol-kit's commands; not yet tested on this project.
