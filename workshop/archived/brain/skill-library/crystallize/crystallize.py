"""crystallize - grow an ordered region outward from a seed until it hits an incompatible boundary (backs crystallize).

Fascination: crystal nucleation. In a saturated solution, structure doesn't appear everywhere at once - it
nucleates at a seed and grows outward, each molecule joining only if it fits the lattice, until it meets a
boundary where nothing more fits. That is exactly region-growing: from a seed, absorb neighbors that are
compatible, and theirs in turn, stopping cleanly at the edge of the compatible region. Great for flood-fill,
connected-region extraction, and 'find everything reachably similar to this seed'. Pure stdlib.

    from crystallize import crystallize
    python crystallize.py --selftest   # 6/6; the crystal grows through compatible cells and stops at a jump
"""
from __future__ import annotations

import sys


def crystallize(seeds, neighbors_of, compatible) -> set:
    """Grow a region from `seeds`. neighbors_of(item) -> iterable of candidate neighbors; compatible(a, b) ->
    bool (does b join the lattice next to a?). Returns the full connected compatible region (the crystal)."""
    seeds = list(seeds) if not isinstance(seeds, (list, tuple, set)) else list(seeds)
    region = set(seeds)
    frontier = list(seeds)
    while frontier:
        u = frontier.pop()
        for v in neighbors_of(u):
            if v not in region and compatible(u, v):
                region.add(v)
                frontier.append(v)
    return region


def _selftest() -> bool:
    ok = {}
    # a line of values; neighbors are adjacent indices; compatible if values are within 1.5 of each other
    vals = [10, 10.5, 11, 11.5, 50, 50.2, 9, 10.2]   # indices 0..7; a big jump at index 4
    nbr = lambda i: [i - 1, i + 1]                     # noqa: E731
    nbr_valid = lambda i: [j for j in nbr(i) if 0 <= j < len(vals)]   # noqa: E731
    comp = lambda a, b: abs(vals[a] - vals[b]) <= 1.5  # noqa: E731
    region = crystallize([0], nbr_valid, comp)
    ok["the crystal grows through the compatible run"] = ({0, 1, 2, 3} <= region)
    ok["it stops at the incompatible jump (index 4 not included)"] = (4 not in region)
    ok["it does not leak across the boundary (50s excluded)"] = (5 not in region)
    # seeding inside the far cluster grows only there
    region2 = crystallize([4], nbr_valid, comp)
    ok["a seed in the far cluster grows only that cluster"] = (region2 == {4, 5})
    # a seed with no compatible neighbor stays a singleton
    lonely = crystallize([6], lambda i: [j for j in nbr(i) if 0 <= j < len(vals)],
                         lambda a, b: abs(vals[a] - vals[b]) <= 0.1)
    ok["a seed with no compatible neighbor stays a singleton"] = (lonely == {6})
    # deterministic
    ok["deterministic"] = (crystallize([0], nbr_valid, comp) == region)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("crystallize is a library: from crystallize import crystallize")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
