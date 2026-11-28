"""sandpile - a leaderless crowd reaches a common heading by local alignment (backs the sandpile skill).

Fascination: a starling sandpile. Thousands of birds wheel as one with no leader - each simply aligns to its
near neighbors, and global coordination EMERGES from that local rule. The same mechanism is decentralized
consensus: agents that only ever average their neighbors' states converge to agreement, no central coordinator
needed. This provides the local-alignment step, an order parameter (0 = chaos, 1 = fully aligned), and a flock()
that runs it to consensus. Pure stdlib (headings as angles).

    from sandpile import flock, order_parameter, align_step
    python sandpile.py --selftest   # 6/6; random headings align to near-consensus via local averaging only
"""
from __future__ import annotations

import math
import sys


def order_parameter(headings) -> float:
    """Alignment of the flock: length of the mean heading vector. 0 = headings cancel (disordered), 1 = all
    pointing the same way (consensus)."""
    n = len(headings)
    if n == 0:
        return 0.0
    c = sum(math.cos(h) for h in headings) / n
    s = sum(math.sin(h) for h in headings) / n
    return (c * c + s * s) ** 0.5


def align_step(headings, neighbors, rate: float = 0.5) -> list:
    """Each agent turns a fraction `rate` toward the average heading of its neighbors (local rule only)."""
    new = list(headings)
    for i in range(len(headings)):
        nb = neighbors(i)
        if not nb:
            continue
        c = sum(math.cos(headings[j]) for j in nb) / len(nb)
        s = sum(math.sin(headings[j]) for j in nb) / len(nb)
        target = math.atan2(s, c)
        diff = math.atan2(math.sin(target - headings[i]), math.cos(target - headings[i]))
        new[i] = headings[i] + rate * diff
    return new


def flock(headings, neighbors, rate: float = 0.5, steps: int = 60) -> list:
    h = list(headings)
    for _ in range(steps):
        h = align_step(h, neighbors, rate)
    return h


def _lcg(seed):
    s = {"v": seed & 0x7FFFFFFF}

    def g():
        s["v"] = (1103515245 * s["v"] + 12345) & 0x7FFFFFFF
        return s["v"] / 0x7FFFFFFF
    return g


def _selftest() -> bool:
    ok = {}
    ok["aligned headings score order 1"] = (abs(order_parameter([0.3, 0.3, 0.3]) - 1.0) < 1e-9)
    ok["opposite headings cancel (order ~0)"] = (order_parameter([0.0, math.pi]) < 1e-9)
    g = _lcg(1)
    n = 40
    headings = [2 * math.pi * g() for _ in range(n)]
    all_to_all = lambda i: [j for j in range(n) if j != i]   # noqa: E731
    start = order_parameter(headings)
    final = flock(headings, all_to_all, rate=0.5, steps=80)
    end = order_parameter(final)
    ok["a disordered flock starts with low order"] = (start < 0.5)
    ok["local alignment drives the flock to near-consensus"] = (end > 0.95)
    ok["alignment strictly increased"] = (end > start)
    # an isolated agent (no neighbors) keeps its heading
    iso = align_step([0.0, 1.0], lambda i: [] if i == 0 else [0], rate=0.5)
    ok["an agent with no neighbors is unchanged"] = (iso[0] == 0.0)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  flock order: start={start:.3f} -> end={end:.3f}")
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("sandpile is a library: from sandpile import flock, order_parameter, align_step")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
