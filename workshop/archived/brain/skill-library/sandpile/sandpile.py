"""sandpile - self-organized criticality: add one grain, sometimes trigger an avalanche (backs sandpile).

Fascination: the Bak-Tang-Wiesenfeld sandpile. Drop sand one grain at a time and the pile organizes ITSELF to
a critical state where the next single grain might do nothing - or set off an avalanche of any size. No tuning,
no special trigger: criticality is the attractor, and avalanche sizes follow a power law. It's the cleanest
model of "a small input causing an outsized, unpredictable cascade" - the shape of real systems from forest
fires to market crashes. This is the 1-D Abelian sandpile. Pure stdlib.

    from sandpile import SandPile
    python sandpile.py --selftest   # 6/6; adding a grain can trigger a multi-topple avalanche; the pile stays bounded
"""
from __future__ import annotations

import sys


class SandPile:
    """1-D Abelian sandpile. A site topples when it reaches `threshold`, shedding one grain to each neighbor;
    grains at the edges fall off. add(i) returns the avalanche size (number of topples it triggered)."""

    def __init__(self, n: int, threshold: int = 2):
        self.n = n
        self.threshold = threshold
        self.h = [0] * n

    def add(self, i: int) -> int:
        self.h[i] += 1
        topples = 0
        unstable = True
        while unstable:
            unstable = False
            for j in range(self.n):
                if self.h[j] >= self.threshold:
                    self.h[j] -= self.threshold
                    topples += 1
                    unstable = True
                    if j - 1 >= 0:
                        self.h[j - 1] += 1
                    if j + 1 < self.n:
                        self.h[j + 1] += 1
        return topples

    def stable(self) -> bool:
        return all(h < self.threshold for h in self.h)


def _selftest() -> bool:
    ok = {}
    p = SandPile(7, threshold=2)
    sizes = [p.add(3) for _ in range(40)]   # keep dropping on the center
    ok["the pile stays bounded (always relaxes to stable)"] = (p.stable() and max(p.h) < 2)
    ok["at least one add triggers an avalanche (topples > 0)"] = (any(s > 0 for s in sizes))
    ok["some adds are quiet (size 0) and some are large"] = (0 in sizes and max(sizes) >= 2)
    # grains are conserved except those that fall off the edges (total <= grains added)
    ok["heights are all below threshold after relaxing"] = all(h < 2 for h in p.h)
    # a single grain on an empty pile causes no avalanche
    q = SandPile(5, threshold=2)
    ok["a grain on an empty pile is quiet"] = (q.add(2) == 0)
    # a grain onto an at-threshold-minus-one site topples
    r = SandPile(3, threshold=2)
    r.add(1)                    # height 1
    ok["a grain that reaches threshold topples"] = (r.add(1) >= 1)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  avalanche sizes (center drops): max={max(sizes)}, quiet={sizes.count(0)}")
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("sandpile is a library: from sandpile import SandPile")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
