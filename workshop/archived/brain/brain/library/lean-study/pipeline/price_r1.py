"""price_r1.py: row 43. Price "cheap model first, step up to Sonnet medium when the tests fail" from a bench log.
usage: python -B price_r1.py ../evidence/bench_fair_2026-11-02.jsonl
Assumes a failed first try is thrown away and the task rerun at medium, the dearest honest case. Catches only what the tests catch."""
import collections, json, sys

by = collections.defaultdict(dict)
for line in open(sys.argv[1], encoding="utf-8"):
    r = json.loads(line)
    by[r["config"]][r["task"]] = r
print("arm, tasks, passed, list $:", {k: (len(v), sum(x["ok"] for x in v.values()), round(sum(x["usd"] for x in v.values()), 4)) for k, v in by.items()})
med = by["sonnet-medium"]
for first in ("sonnet-low", "haiku-high"):
    f = by.get(first)
    if not f:
        continue
    tasks = sorted(set(f) & set(med))
    a, m = sum(f[t]["usd"] for t in tasks), sum(med[t]["usd"] for t in tasks)
    print(f"{first}: {len(tasks)} tasks, first try ${a:.4f}, medium ${m:.4f}, medium is {m / a:.2f}x, dearest task {max(f[t]['usd'] / med[t]['usd'] for t in tasks):.2f}x medium")
    print(f"  break-even failure rate {1 - a / m:.1%}; ladder cost at 10% ${a + .1 * m:.4f}, 20% ${a + .2 * m:.4f}, 30% ${a + .3 * m:.4f}")
n = 9
print(f"0/{n} failures only rules out failure rates above {1 - .05 ** (1 / n):.1%} (95%, one-sided)")
