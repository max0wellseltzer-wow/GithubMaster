"""Topological ordering of a dependency graph, with named cycles, waves and critical path.

Input is {task: [dependencies]}; a dependency that never appears as a key is a
task with no dependencies of its own. Kahn's algorithm gives a valid run order;
grouping by Kahn level gives parallel WAVES (every task in wave k has all its
dependencies in waves < k, and sits in the earliest wave it can). If the graph
has a cycle, CycleError is raised and it NAMES a concrete cycle (a -> b -> c -> a,
each arrow meaning "depends on") plus every task that is stuck behind it, instead
of just saying "there's a cycle". Given per-task durations, critical_path returns
the minimum total wall time with unlimited parallelism and the chain that forces it.
Why: plan a job chain / build / research queue - what can run now, what runs
together, what blocks the rest, and why an ordering is impossible.

Usage:
    from topo_sort import topo_order, waves, critical_path, CycleError
    topo_order({"b": ["a"], "c": ["a", "b"]})      # ['a', 'b', 'c']
    waves({"b": ["a"], "c": ["a"], "d": ["b", "c"]})  # [['a'], ['b', 'c'], ['d']]
    critical_path(graph, {"a": 2, "b": 5})          # (length, [chain...]); missing durations = 1
    python topo_sort.py graph.json                  # JSON {task: [deps]} -> order, waves, critical path
    python topo_sort.py --selftest
"""
import json
import random
import sys
from collections import deque


class CycleError(ValueError):
    """Raised when the graph has a cycle; .cycle names one, .stuck lists all blocked tasks."""

    def __init__(self, cycle, stuck):
        self.cycle = cycle
        self.stuck = stuck
        super().__init__("dependency cycle: %s (%d task(s) blocked: %s)"
                         % (" -> ".join(map(str, cycle)), len(stuck), ", ".join(map(str, stuck))))


def _key(x):
    return (type(x).__name__, str(x))


def _normalize(graph):
    if not isinstance(graph, dict):
        raise TypeError("graph must be a dict {task: [dependencies]}")
    deps = {}
    for t, ds in graph.items():
        if isinstance(ds, (str, bytes)) or not hasattr(ds, "__iter__"):
            raise TypeError("dependencies of %r must be a list, got %r" % (t, ds))
        deps[t] = list(dict.fromkeys(ds))       # dedupe, keep order
    for t in list(deps):
        for d in deps[t]:
            deps.setdefault(d, [])
    return deps


def _levels(graph):
    """Kahn by levels. Returns (levels, deps); raises CycleError naming a cycle."""
    deps = _normalize(graph)
    indeg = {t: len(ds) for t, ds in deps.items()}
    users = {t: [] for t in deps}
    for t, ds in deps.items():
        for d in ds:
            users[d].append(t)
    level = sorted((t for t, k in indeg.items() if k == 0), key=_key)
    levels, done = [], 0
    while level:
        levels.append(level)
        done += len(level)
        nxt = []
        for t in level:
            for u in users[t]:
                indeg[u] -= 1
                if indeg[u] == 0:
                    nxt.append(u)
        level = sorted(nxt, key=_key)
    if done < len(deps):
        stuck = sorted((t for t, k in indeg.items() if k > 0), key=_key)
        stuck_set = set(stuck)
        # every stuck task has >=1 stuck dependency, so walking deps must revisit a node
        node, seen, path = stuck[0], {}, []
        while node not in seen:
            seen[node] = len(path)
            path.append(node)
            node = next(d for d in deps[node] if d in stuck_set)
        cycle = path[seen[node]:] + [node]
        raise CycleError(cycle, stuck)
    return levels, deps


def waves(graph):
    """List of waves; tasks in one wave can run concurrently once earlier waves finish."""
    return _levels(graph)[0]


def topo_order(graph):
    """A run order (dependencies first). Deterministic: wave by wave, sorted within a wave."""
    return [t for lvl in waves(graph) for t in lvl]


def kahn_order(graph):
    """Plain queue-based Kahn order (one task at a time)."""
    deps = _normalize(graph)
    indeg = {t: len(ds) for t, ds in deps.items()}
    users = {t: [] for t in deps}
    for t, ds in deps.items():
        for d in ds:
            users[d].append(t)
    q = deque(sorted((t for t in deps if indeg[t] == 0), key=_key))
    out = []
    while q:
        t = q.popleft()
        out.append(t)
        for u in users[t]:
            indeg[u] -= 1
            if indeg[u] == 0:
                q.append(u)
    if len(out) < len(deps):
        _levels(graph)                           # raises CycleError with a named cycle
    return out


def critical_path(graph, durations=None, default=1.0):
    """(length, chain): longest duration-weighted dependency chain = min makespan."""
    durations = durations or {}
    levels, deps = _levels(graph)
    for t, d in durations.items():
        if not isinstance(d, (int, float)) or isinstance(d, bool) or d < 0 or d != d:
            raise ValueError("duration of %r must be a non-negative number, got %r" % (t, d))
    finish, prev = {}, {}
    for lvl in levels:
        for t in lvl:
            start, via = 0.0, None
            for d in deps[t]:
                if finish[d] > start or via is None and finish[d] == start:
                    start, via = finish[d], d
            finish[t] = start + durations.get(t, default)
            prev[t] = via
    if not finish:
        return 0.0, []
    end = max(finish, key=lambda t: (finish[t], _key(t)))
    chain = []
    while end is not None:
        chain.append(end)
        end = prev[end]
    chain.reverse()
    return finish[chain[-1]], chain


# ----------------------------------------------------------------- selftest
def _random_dag(rng, n, p):
    nodes = list(range(n))
    rng.shuffle(nodes)
    g = {}
    for i, t in enumerate(nodes):
        g[t] = [nodes[j] for j in range(i) if rng.random() < p]
    return g


def _brute_depth(g, t, memo):
    if t not in memo:
        memo[t] = 0 if not g[t] else 1 + max(_brute_depth(g, d, memo) for d in g[t])
    return memo[t]


def _brute_longest(g, dur):
    """Enumerate every source-to-node path by DFS; return the max total duration."""
    best = 0.0

    def walk(t, acc):
        nonlocal best
        acc += dur[t]
        best = max(best, acc)
        for d in g[t]:
            walk(d, acc)
    for t in g:
        walk(t, 0.0)
    return best


def _selftest():
    results = []

    def check(desc, ok):
        results.append(ok)
        print(("PASS " if ok else "FAIL ") + desc)

    rng = random.Random(11)
    dags = [_random_dag(rng, rng.randint(5, 40), rng.uniform(0.05, 0.4)) for _ in range(60)]

    ok = True
    for g in dags:
        for order in (topo_order(g), kahn_order(g)):
            pos = {t: i for i, t in enumerate(order)}
            ok &= len(order) == len(g) and all(pos[d] < pos[t] for t in g for d in g[t])
    edges = sum(len(v) for g in dags for v in g.values())
    check("60 random DAGs: every one of %d dependency edges respected by both orders" % edges, ok)

    ok = True
    for g in dags:
        memo = {}
        for k, lvl in enumerate(waves(g)):
            ok &= all(_brute_depth(g, t, memo) == k for t in lvl)
    check("waves are minimal: each task's wave == brute-force longest dependency chain depth", ok)

    ok, biggest = True, 0
    for g in dags[:25]:
        if len(g) > 18:
            g = {t: [d for d in ds if d < 18] for t, ds in g.items() if t < 18}
        dur = {t: rng.randint(1, 9) for t in g}
        length, chain = critical_path(g, dur)
        ok &= abs(length - _brute_longest(g, dur)) < 1e-9
        ok &= abs(sum(dur[t] for t in chain) - length) < 1e-9
        ok &= all(chain[i] in g[chain[i + 1]] for i in range(len(chain) - 1))
        biggest = max(biggest, length)
    check("critical path == brute-force longest weighted path on 25 DAGs, and chain is a real "
          "dependency chain (max length %g)" % biggest, ok)

    g = {"build": ["fetch"], "test": ["build"], "fetch": ["config"], "config": ["test"],
         "deploy": ["test"], "lint": []}
    try:
        topo_order(g)
        check("cycle build->fetch->config->test->build is caught and named", False)
    except CycleError as e:
        real = all(e.cycle[i + 1] in g[e.cycle[i]] for i in range(len(e.cycle) - 1))
        check("cycle caught and NAMED: %s; stuck=%s" % (" -> ".join(e.cycle), e.stuck),
              real and e.cycle[0] == e.cycle[-1]
              and set(e.cycle) == {"build", "fetch", "config", "test"}
              and set(e.stuck) == {"build", "fetch", "config", "test", "deploy"})

    ok = True
    for g in dags[:30]:
        ts = [t for t in g if g[t]]
        if not ts:
            continue
        t = rng.choice(ts)
        anc = rng.choice(g[t])
        g2 = {k: list(v) for k, v in g.items()}
        g2[anc].append(t)                        # back edge -> cycle through t and anc
        try:
            kahn_order(g2)
            ok = False
        except CycleError as e:
            ok &= e.cycle[0] == e.cycle[-1] and len(e.cycle) >= 3
            ok &= all(e.cycle[i + 1] in g2[e.cycle[i]] for i in range(len(e.cycle) - 1))
    check("planted back-edge cycles in 30 random DAGs: each reported cycle is a real cycle", ok)

    try:
        waves({"a": ["a"]})
        selfloop = False
    except CycleError as e:
        selfloop = e.cycle == ["a", "a"]
    check("self-dependency a -> a is reported as cycle ['a', 'a']", selfloop)

    w = waves({"b": ["a"], "c": ["a"], "d": ["b", "c"]})
    cp = critical_path({"b": ["a"], "c": ["a"], "d": ["b", "c"]}, {"a": 2, "b": 5, "c": 1, "d": 1})
    check("worked example: waves %s, critical path %s" % (w, cp),
          w == [["a"], ["b", "c"], ["d"]] and cp == (8, ["a", "b", "d"]))

    rejected = 0
    for bad in (lambda: critical_path({"a": []}, {"a": -3}), lambda: waves({"a": "b"}),
                lambda: waves([("a", "b")])):
        try:
            bad()
        except (ValueError, TypeError):
            rejected += 1
    check("rejects negative duration, string-as-deps, non-dict graph (%d/3 raised)" % rejected,
          rejected == 3)

    return all(results)


def main(argv):
    if not argv or argv[0] == "--selftest":
        ok = _selftest()
        print("selftest %s" % ("OK" if ok else "FAILED"))
        return 0 if ok else 1
    with open(argv[0], encoding="utf-8") as f:
        g = json.load(f)
    try:
        lv = waves(g)
    except CycleError as e:
        print("CYCLE: %s" % e)
        return 1
    print("order: %s" % ", ".join(t for l in lv for t in l))
    for k, l in enumerate(lv):
        print("wave %d: %s" % (k, ", ".join(l)))
    length, chain = critical_path(g)
    print("critical path (unit durations): %g  %s" % (length, " -> ".join(chain)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
