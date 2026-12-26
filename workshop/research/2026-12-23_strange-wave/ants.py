"""ants.py: scent trails between files (Deck idea 33, stigmergy).

Ants find food with no map: each leaves a scent, others follow it, and it fades. Here a commit is an ant: it lays scent between
every two files it touched. To test the trail, each of the newest 30% of commits is met one at a time: shown one of its files, the
colony names the three it smells most, and only then is the commit's own scent laid. How fast should it fade? Each half-life
is tried, and so is a trail that never fades and a guess that ignores the file and names the busiest three.

    python -B ants.py               how often one of the three was right, for each half-life
    python -B ants.py FILE          where the ants go from FILE today
    python -B ants.py --selftest

Commits of more than 40 files lay no scent (a mass edit ties nothing). The first file by name is the one shown. Reads git only.
"""
from __future__ import annotations

import sys
from collections import defaultdict

from ghosts import ROOT
from quakes import commits

LIVES: tuple[float, ...] = (10, 50, 200, 1000, float("inf"))      # half-lives in commits


class Colony:
    def __init__(self, life: float):
        self.life, self.now, self.trail, self.busy = life, 0, defaultdict(dict), defaultdict(int)

    def faded(self, mark: tuple[float, int]) -> float:
        return mark[0] * 0.5 ** ((self.now - mark[1]) / self.life)

    def smell(self, file: str, n: int = 3) -> list[tuple[str, float]]:
        there = sorted(((self.faded(m), f) for f, m in self.trail[file].items()), key=lambda r: (-r[0], r[1]))
        return [(f, s) for s, f in there[:n]]

    def walk(self, files: list[str]) -> None:
        self.now += 1
        for a in files:
            self.busy[a] += 1
            for b in files:
                if a != b:
                    self.trail[a][b] = (self.faded(self.trail[a].get(b, (0.0, self.now))) + 1, self.now)


def trails() -> list[list[str]]:
    return [sorted(f) for _, _, f in commits() if 2 <= len(f) <= 40]


def race(walks: list[list[str]]) -> dict:
    """{"tests": n, "busiest": share right, "lives": [[half-life or None, share right]]}."""
    start, busiest, lives = int(len(walks) * .7), 0, []
    for life in LIVES:
        colony, right = Colony(life), 0
        for i, files in enumerate(walks):
            if i >= start:
                right += bool({f for f, _ in colony.smell(files[0])} & set(files[1:]))
                if life == LIVES[0]:
                    top = sorted((f for f in colony.busy if f != files[0]), key=lambda f: (-colony.busy[f], f))[:3]
                    busiest += bool(set(top) & set(files[1:]))
            colony.walk(files)
        lives.append([None if life == float("inf") else life, right / (len(walks) - start)])
    return {"tests": len(walks) - start, "busiest": busiest / (len(walks) - start), "lives": lives}


def report() -> dict:
    """The race, and today's trails between living files for the page."""
    walks = trails()
    got = race(walks)
    best = max(got["lives"], key=lambda r: r[1])[0]
    colony = Colony(best or float("inf"))
    for files in walks:
        colony.walk(files)
    alive = [f for f in sorted(colony.busy, key=lambda f: (-colony.busy[f], f)) if (ROOT / f).is_file()][:150]
    return {**got, "best": best, "trail": {f: [[g, round(s, 2)] for g, s in colony.smell(f, 12) if (ROOT / g).is_file()][:5] for f in alive}}


def selftest() -> int:
    colony = Colony(1)
    for files in (["a", "b"], ["a", "b"], ["a", "c"], ["x", "y"]):
        colony.walk(files)
    assert [f for f, _ in colony.smell("a")] == ["c", "b"] and abs(colony.smell("a")[0][1] - .5) < 1e-9, colony.smell("a")
    never = Colony(float("inf"))
    for files in (["a", "b"], ["a", "b"], ["a", "c"]):
        never.walk(files)
    assert [f for f, _ in never.smell("a")] == ["b", "c"]
    got = race([["a", "b"], ["c", "d"]] * 20)
    assert all(r[1] == 1.0 for r in got["lives"]) and got["tests"] == 12, got
    print("ANTS OK")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    if len(argv) > 1 or argv and argv[0].startswith("-"):
        print(__doc__)
        return 2
    got = report()
    if argv:
        for f, s in got["trail"].get(argv[0], []):
            print(f"{s:6.2f}  {f}")
        return 0 if argv[0] in got["trail"] else 1
    print(f"{got['tests']} commits met blind. Naming the busiest three is right {got['busiest']:.0%} of the time")
    for life, share in got["lives"]:
        print(f"  half-life {f'{life} commits' if life else 'never fades':14} right {share:.0%}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
