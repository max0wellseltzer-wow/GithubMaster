---
name: topo-sort
description: Order a dependency graph {task - [dependencies]} with Kahn's algorithm, group it into parallel waves, compute the critical path from per-task durations, and when an order is impossible name the exact cycle (build -> fetch -> config -> test -> build) and every task stuck behind it. Use this whenever Max asks what order to run jobs/steps/builds/merges/landings in, what can run in parallel or "at the same time", what blocks what, how long a chain of tasks takes end to end, why a pipeline or job chain deadlocks or "has a circular dependency", or wants to schedule a queue, a merge plan, a nightly chain or a research backlog with dependencies. Pairs with chain-the-queue, shortest-path, and keystone-find.
---

# topo-sort

Any plan where some steps need others done first is a dependency graph. A topological order is a run order that never starts a task before its inputs exist. Waves show what can run concurrently, and the critical path is the chain that sets the minimum total time no matter how many workers you add. When no order exists the useful answer names the loop, so the tool reports the concrete cycle and not just "there's a cycle".

## The tool (ships with this skill)

`topo_sort.py` - pure stdlib, selftest 8/8:

```
from topo_sort import topo_order, waves, critical_path, CycleError
waves({"b": ["a"], "c": ["a"], "d": ["b", "c"]})               # [['a'], ['b', 'c'], ['d']]
critical_path(graph, {"a": 2, "b": 5, "c": 1, "d": 1})        # (8.0, ['a', 'b', 'd'])
python topo_sort.py graph.json                                 # order, waves, critical path
python topo_sort.py --selftest   # 3289 dependency edges across 60 random DAGs all respected; planted cycles named
```

- A dependency that is never a key counts as a task with no dependencies. Output is deterministic (sorted within each wave).
- Each task sits in its earliest possible wave. `critical_path` uses duration 1 when one is missing and rejects negative durations.
- `CycleError.cycle` is a real closed walk (`a -> ... -> a`, arrow = "depends on"). `CycleError.stuck` lists every task blocked by it, including downstream tasks.

## Uses and limits

Use it for job chains, merge or landing plans, build steps, and backlog sequencing: "what can I start now, and what is the long pole?" The critical path assumes unlimited parallel workers and fixed durations. With N workers the real makespan can be longer (that is a scheduling problem, not this one). Compared with shortest-path, which finds the cheapest route between two nodes, topo-sort orders all nodes, and its critical path is the longest weighted chain, which is only well defined because the graph has no cycles.
