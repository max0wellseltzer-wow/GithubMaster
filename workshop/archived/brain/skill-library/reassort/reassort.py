"""reassort - swap whole modules between two strains to make new strains, and pick the best (backs reassort).

Reproduction here is viral reassortment: two flu strains co-infect a cell and swap entire genome SEGMENTS,
producing new strains (this is how pandemic flu arises). For code that means: given two variants that share
the same named segments (modules/implementations), generate every reassortant by picking each segment from
one parent or the other, and - with a score - find the best combination. It is principled A/B/.../N composition
over interchangeable parts. Pure stdlib.

    from reassort import reassortants, best_reassortant
    python reassort.py --selftest   # 6/6; parents are included; the best combination is found
"""
from __future__ import annotations

import itertools
import sys


def reassortants(a: dict, b: dict, segments: list[str]) -> list[dict]:
    """All 2^k offspring: each child takes each segment from strain A or strain B. Each child carries an
    `_origin` tuple recording which parent gave each segment (so you can see the winning recipe)."""
    out = []
    for picks in itertools.product((0, 1), repeat=len(segments)):
        src = [a if p == 0 else b for p in picks]
        child = {seg: s[seg] for seg, s in zip(segments, src)}
        child["_origin"] = tuple("A" if p == 0 else "B" for p in picks)
        out.append(child)
    return out


def best_reassortant(a: dict, b: dict, segments: list[str], score) -> dict:
    """The reassortant maximizing `score(child)`. Ties break toward the earlier (more A-heavy) combination."""
    return max(reassortants(a, b, segments), key=score)


def _selftest() -> bool:
    ok = {}
    A = {"polymerase": 1, "surface": 1}
    B = {"polymerase": 10, "surface": 10}
    kids = reassortants(A, B, ["polymerase", "surface"])
    ok["2 segments -> 4 reassortants"] = (len(kids) == 4)
    origins = {k["_origin"] for k in kids}
    ok["includes both pure parents and both hybrids"] = (
        {("A", "A"), ("B", "B"), ("A", "B"), ("B", "A")} == origins)
    # best by total value picks all-B
    best = best_reassortant(A, B, ["polymerase", "surface"], score=lambda c: c["polymerase"] + c["surface"])
    ok["best-by-sum is the all-B strain (20)"] = (best["_origin"] == ("B", "B"))
    # a mixed objective: want cheap polymerase (A) but strong surface (B)
    best2 = best_reassortant(A, B, ["polymerase", "surface"],
                             score=lambda c: -c["polymerase"] + c["surface"])
    ok["mixed objective finds the hybrid (A polymerase, B surface)"] = (best2["_origin"] == ("A", "B"))
    ok["a child actually carries the chosen segments"] = (best2["polymerase"] == 1 and best2["surface"] == 10)
    ok["deterministic"] = (reassortants(A, B, ["polymerase", "surface"]) == kids)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("reassort is a library: from reassort import reassortants, best_reassortant")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
