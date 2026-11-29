"""partheno - make viable varied copies of a SINGLE parent, no mate (part of the broadcast-spawn skill).

Reproduction here is parthenogenesis: offspring from one parent, no second genome. Useful when you want
diversity from a single good seed and every child must independently be VIABLE by the parent's own standard -
a slight variant that still passes the acceptance test. Unlike mutation-forge (which hill-climbs toward a
fitness), partheno just produces distinct, still-valid variants of one thing (test fixtures, config variants,
jittered seeds), and never forces a birth: if nothing viable varies out, it returns none honestly. Pure stdlib.

    from partheno import reproduce
    python partheno.py --selftest   # 6/6; non-viable variants are culled, a too-strict accept births none
"""
from __future__ import annotations

import random
import sys


def reproduce(parent, vary, accept, n: int = 50, seed: int = 0, want: int = 10) -> dict:
    """Produce up to `want` distinct viable variants of `parent`. `vary(parent, rng)` -> a child; `accept(child)`
    -> bool (the parent's own viability standard). Tries up to `n` times. Children equal to the parent or to an
    already-kept child are skipped. Returns the viable variants and the attempt/viability counts."""
    rng = random.Random(seed)
    kept, seen = [], set()
    tried = 0
    for _ in range(n):
        if len(kept) >= want:
            break
        tried += 1
        child = vary(parent, rng)
        key = repr(child)
        if key == repr(parent) or key in seen:
            continue
        if accept(child):
            seen.add(key)
            kept.append(child)
    return {"variants": kept, "tried": tried, "viable": len(kept)}


def _selftest() -> bool:
    ok = {}
    # parent 5; vary by +/- a small int; viable = stay within [1,10]
    r = reproduce(5, vary=lambda p, rng: p + rng.randint(-4, 4),
                  accept=lambda c: 1 <= c <= 10, n=200, seed=1, want=6)
    ok["produces viable variants of one parent"] = (r["viable"] >= 1)
    ok["every variant passes the parent's standard"] = all(1 <= c <= 10 for c in r["variants"])
    ok["variants are distinct and differ from the parent"] = (
        len(set(r["variants"])) == len(r["variants"]) and 5 not in r["variants"])
    ok["deterministic given the seed"] = (reproduce(5, lambda p, rng: p + rng.randint(-4, 4),
                                                     lambda c: 1 <= c <= 10, n=200, seed=1, want=6) == r)
    # a too-strict acceptance test births nothing (no forced reproduction)
    r2 = reproduce(5, vary=lambda p, rng: p + rng.randint(-4, 4), accept=lambda c: c > 1000, n=50, seed=2)
    ok["an impossible standard births NONE (honest)"] = (r2["viable"] == 0)
    # list-parent: flip one element, viable = still sums positive
    r3 = reproduce([1, 2, 3], vary=lambda p, rng: [v + rng.choice([-1, 0, 1]) for v in p],
                   accept=lambda c: sum(c) > 0, n=100, seed=3, want=4)
    ok["works on structured parents (lists)"] = (r3["viable"] >= 1 and all(sum(c) > 0 for c in r3["variants"]))
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("partheno is a library: from partheno import reproduce")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
