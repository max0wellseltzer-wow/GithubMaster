---
name: mutation-niche-grid
description: Builds a package by operator grid from the mutation chain and marks cells with no record as empty, not zero. Use this whenever the next sweep is chosen, since the chain keeps totals and survivor text but no planted count per operator.
---

# mutation-niche-grid

1. Parse shared/mutation.chain.jsonl and read package, caught, planted and survivors from each body.
2. Pull the operator from each survivor string, such as "== -> !=", and the file from its path.
3. Fill a grid of package by operator with survivor counts. Leave unrecorded cells marked empty.
4. Name the best caught over planted run per package and list the empty cells. Edit nothing.

Born from: negative-space. Lens: MAP-Elites. Parents: plant-ledger, blast-radius-mutation.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Not yet run on real work.
