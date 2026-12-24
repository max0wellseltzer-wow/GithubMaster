"""quakes.py: fixes as aftershocks (Deck idea 239, seismology). After a big quake the tremors thin out as 1/(t + c)^p, Omori's law.

A change is a quake. A commit that says it fixes something is an aftershock of the newest earlier change to any of its files.
The wait between the two is the only thing measured. Two laws are fitted to the older 60% of the waits and judged on the rest:
Omori's, with its long tail, and plain forgetting (exponential), where every hour that passes without a fix is as good as any.

    python -B quakes.py               both laws on the waits they never saw, and the odds of a fix still to come
    python -B quakes.py --selftest

A file that one commit in twenty touches (indexes, budgets) ties nothing to anything and is left out. A fix is a commit whose
subject says so. The same is
asked of changes that fix nothing: if they thin out alike, the tail is how work comes in bursts and not a mark of fixing.
Changes never fixed are not in the waits, so the odds are among changes that do get one. Reads git only.
"""
from __future__ import annotations

import math
import re
import sys
from collections import Counter

from ghosts import git

FIX = re.compile(r"(?i)^(fix|revert)\b|\bfix(es|ed)?\b")
Commit = tuple[float, bool, frozenset]          # (hours since 1970, is it a fix, its files)


def commits() -> list[Commit]:
    """Every commit that is no merge, oldest first, without the files that every twentieth commit touches."""
    rows = []
    for block in git("log", "--reverse", "--no-merges", "--format=@@%ct|%s", "--name-only").decode(errors="replace").split("@@")[1:]:
        head, *paths = [x for x in block.splitlines() if x]
        when, subject = head.split("|", 1)
        rows.append((int(when) / 3600, bool(FIX.search(subject)), frozenset(paths)))
    rows.sort(key=lambda r: r[0])
    often = {p for p, n in Counter(p for r in rows for p in r[2]).items() if n > max(5, len(rows) / 20)}
    return [(t, fix, files - often) for t, fix, files in rows]


def waits(rows: list[Commit], fixes: bool = True) -> list[float]:
    """Hours from each fix back to the newest earlier change to one of its files, in the order the fixes came. fixes=False:
    the same for each change that is no fix, the control."""
    last: dict[str, float] = {}
    out = []
    for t, fix, files in rows:
        if fix == fixes:
            before = [last[f] for f in files if f in last]
            if before:
                out.append(max(0.0, t - max(before)))
        if not fix:
            last.update(dict.fromkeys(files, t))
    return out


def omori(w: list[float], c: float, p: float) -> float:
    """Mean log likelihood of the waits under p-1 over c, times (1 + t/c)^-p."""
    return math.log((p - 1) / c) - p * sum(math.log1p(t / c) for t in w) / len(w)


def fading(w: list[float], mean: float) -> float:
    return -math.log(mean) - sum(w) / len(w) / mean


def fit(w: list[float]) -> tuple[float, float]:
    """The (c, p) under which the waits are likeliest: for each c the best p is known in closed form."""
    best = (-math.inf, 1.0, 2.0)
    for k in range(-30, 41):
        c = 10 ** (k / 10)
        p = 1 + len(w) / sum(math.log1p(t / c) for t in w)
        best = max(best, (omori(w, c, p), c, p))
    return best[1], best[2]


def report() -> dict:
    rows = commits()
    w, plain = waits(rows), waits(rows, False)
    old, new = w[:int(len(w) * .6)], w[int(len(w) * .6):]
    c, p = fit(old)
    mean = sum(old) / len(old)
    ranked = sorted(w)
    marks = (1, 3, 6, 12, 24, 48, 96, 168, 336)
    return {"n": len(w), "c": c, "p": p, "gain": omori(new, c, p) - fading(new, mean), "median": ranked[len(w) // 2], "plain": [len(plain), *fit(plain), sorted(plain)[len(plain) // 2]],
            "left": [[h, sum(t > h for t in w) / len(w), (1 + h / c) ** (1 - p), math.exp(-h / mean)] for h in marks]}


def selftest() -> int:
    rows = [(0.0, False, frozenset("ab")), (5.0, False, frozenset("b")), (7.0, True, frozenset("ab")), (9.0, True, frozenset("z")), (10.0, True, frozenset("a"))]
    assert waits(rows) == [2.0, 10.0] and waits(rows, False) == [5.0]
    tail = [2 * ((1 - (i + .5) / 2000) ** (-1 / .8) - 1) for i in range(2000)]      # drawn from c = 2, p = 1.8
    c, p = fit(tail)
    assert 1.4 < c < 2.8 and 1.65 < p < 1.95, (c, p)
    assert omori(tail, c, p) > fading(tail, sum(tail) / len(tail))
    even = [-10 * math.log(1 - (i + .5) / 2000) for i in range(2000)]               # drawn from forgetting
    assert omori(even, *fit(even)) <= fading(even, 10) + .001
    print("QUAKES OK")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    if argv:
        print(__doc__)
        return 2
    got = report()
    print(f"{got['n']} fixes tied to a change; half came within {got['median']:.1f} hours")
    print(f"Omori p = {got['p']:.2f}, c = {got['c']:.2f} h; on the later 40% it beats forgetting by {got['gain']:+.2f} nats a fix")
    n, c, p, mid = got["plain"]
    print(f"the control, {n} changes that fix nothing, waiting on the change before: p = {p:.2f}, c = {c:.2f} h, half within {mid:.1f} hours")
    for h, real, om, ex in got["left"]:
        print(f"  still to come after {h:4} h: {real:4.0%}   Omori {om:4.0%}   forgetting {ex:4.0%}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
