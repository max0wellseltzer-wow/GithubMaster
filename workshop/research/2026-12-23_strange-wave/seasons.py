"""seasons.py: finds GHM's eras from what was worked on each day, the first half of idea 7 in
2026-12-19_novel-arrangements (pieces that sleep outside their season need seasons to exist).

Each day is a handful of touched files, sorted by the part of the repo they are in. A season is a run of days whose
handfuls look alike; the breaks are placed where they explain the history best, and their number is what BIC pays for.

    python -B seasons.py               the seasons, what each was busy with, and the season we are in
    python -B seasons.py exam          against the five eras a session wrote by hand on 2026-12-13, and against luck
    python -B seasons.py --selftest

A day counts for at most 40 files, so one great move does not make a season by itself. Reads git only.
"""
from __future__ import annotations

import math
import random
import sys
from collections import Counter

from ghosts import git

HAND = ["2026-11-24", "2026-11-30", "2026-12-05", "2026-12-11"]     # the starts of eras 2 to 5 in 2026-12-13_cross-pollination
CAP = 40


def part(path: str) -> str:
    bits = path.split("/")
    return "/".join(bits[:2]) if bits[0] in ("loadout", "workshop") and len(bits) > 2 else bits[0] if len(bits) > 1 else "front page"


def days(log: str) -> dict[str, Counter]:
    """{day: how much each part was touched} from `git log --format=@@%as --name-only`, a day scaled down to CAP."""
    out: dict[str, Counter] = {}
    for block in log.split("@@")[1:]:
        day, *paths = [x for x in block.splitlines() if x]
        out.setdefault(day, Counter()).update({part(p) for p in paths})
    return {d: Counter({k: v * min(1, CAP / sum(c.values())) for k, v in c.items()}) for d, c in sorted(out.items()) if c}


def surprise(counts: Counter, parts: int) -> float:
    """How badly one steady habit explains these counts (minus log likelihood, a little smoothed)."""
    total = sum(counts.values())
    return -sum(v * math.log((v + 0.5) / (total + 0.5 * parts)) for v in counts.values())


def breaks(rows: list[Counter], most: int = 9) -> list[list[int]]:
    """For 1, 2, ... seasons: the first day of each, placed at their best."""
    n, parts = len(rows), len(set().union(*rows))
    cost = [[0.0] * (n + 1) for _ in range(n)]
    for i in range(n):
        run: Counter = Counter()
        for j in range(i, n):
            run.update(rows[j])
            cost[i][j + 1] = surprise(run, parts)
    best, back, out = [cost[0][j] if j else 0.0 for j in range(n + 1)], [], [[0]]
    for _ in range(1, min(most, n)):
        nxt, how = [math.inf] * (n + 1), [0] * (n + 1)
        for j in range(1, n + 1):
            for i in range(1, j):
                if best[i] + cost[i][j] < nxt[j]:
                    nxt[j], how[j] = best[i] + cost[i][j], i
        best, back = nxt, back + [how]
        at, cuts = n, []
        for how in reversed(back):
            at = how[at]
            cuts.append(at)
        out.append([0, *reversed(cuts)])
    return out


def chosen(rows: list[Counter]) -> list[int]:
    """The breaks BIC pays for: each season costs one habit, half a log of the evidence for every part it names."""
    parts, total = len(set().union(*rows)), sum(sum(r.values()) for r in rows)

    def price(cuts: list[int]) -> float:
        ends = [*cuts[1:], len(rows)]
        fit = sum(surprise(sum(rows[a:b], Counter()), parts) for a, b in zip(cuts, ends))
        return fit + len(cuts) * (parts - 1) / 2 * math.log(total)
    return min(breaks(rows), key=price)


def near(found: list[int], truth: list[int], slack: int = 1) -> int:
    """How many true breaks have a found one within `slack` working days."""
    return sum(any(abs(f - t) <= slack for f in found) for t in truth)


def history() -> dict[str, Counter]:
    return days(git("log", "--no-merges", "--format=@@%as", "--name-only").decode(errors="replace"))


def seasons(book: dict[str, Counter]) -> list[dict]:
    """[{from, to, days, busy: [(part, its share, times its usual share)]}]."""
    names, rows = list(book), list(book.values())
    whole = sum(rows, Counter())
    all_, cuts = sum(whole.values()), chosen(rows)
    out = []
    for a, b in zip(cuts, [*cuts[1:], len(rows)]):
        here = sum(rows[a:b], Counter())
        size = sum(here.values())
        lift = [(p, v / size, (v / size) / (whole[p] / all_)) for p, v in here.items() if v / size >= 0.04]
        out.append({"from": names[a], "to": names[b - 1], "days": b - a, "busy": sorted(lift, key=lambda r: (-r[2] * math.sqrt(r[1]), r[0]))[:4]})
    return out


def exam(book: dict[str, Counter], tries: int = 20000) -> dict:
    """The hand-made eras found again, with the same number of breaks, against breaks thrown at random."""
    names = [d for d in book if d <= "2026-12-13"]
    truth = [next(i for i, d in enumerate(names) if d >= h) for h in HAND]
    found = breaks([book[d] for d in names])[len(HAND)][1:]
    dice = random.Random(7)
    luck = [near(dice.sample(range(1, len(names)), len(HAND)), truth) for _ in range(tries)]
    hit = near(found, truth)
    return {"hand": HAND, "found": [names[i] for i in found], "hit": hit, "luck": sum(x >= hit for x in luck) / tries, "mean": sum(luck) / tries}


def selftest() -> int:
    assert part("loadout/kits/a/b.py") == "loadout/kits" and part("README.md") == "front page" and part("apps/ui/x") == "apps"
    book = days("@@2026-01-02\n\napps/x\n@@2026-01-01\n\nloadout/kits/a/b\nloadout/kits/a/c\n")
    assert list(book) == ["2026-01-01", "2026-01-02"] and book["2026-01-01"] == {"loadout/kits": 1}, book
    rows = [Counter(a=9, b=1)] * 6 + [Counter(a=1, b=9)] * 6 + [Counter(c=9, b=1)] * 6
    assert chosen(rows) == [0, 6, 12] and chosen([Counter(a=5, b=5)] * 12) == [0], chosen(rows)
    assert near([5, 12], [6, 20]) == 1
    print("SEASONS OK")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    if argv not in ([], ["exam"]):
        print(__doc__)
        return 2
    book = history()
    if argv == ["exam"]:
        got = exam(book)
        print(f"by hand {', '.join(got['hand'])}\nfound   {', '.join(got['found'])}")
        print(f"{got['hit']} of {len(HAND)} within a working day; random breaks get {got['mean']:.1f} and do as well {got['luck']:.0%} of the time")
        return 0
    for i, s in enumerate(seasons(book), 1):
        print(f"{i}. {s['from']} to {s['to']} ({s['days']} working days): " + ", ".join(f"{p} {v:.0%} (x{x:.1f})" for p, v, x in s["busy"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
