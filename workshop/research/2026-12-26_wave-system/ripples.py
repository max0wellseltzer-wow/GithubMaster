"""ripples.py: GithubMaster as water. A commit is a drop; what does the surface do? (the literal waves)

    python -B ripples.py front       wavefront: after a script changes, how long until a file that uses it changes too, and does
                                     the ring reach the files that use those? Against the same file at any other hour
    python -B ripples.py beat        interference: which parts of the repo are busy in the same hours, which take turns, against
                                     the same hours shuffled
    python -B ripples.py pond FILE   the drops as JSON, as the pond in museum.py is given them
    python -B ripples.py --selftest

"Uses" is read from today's files: a script's name (without .py) as a word in another. A chance figure stands beside every
number, because in a repo with 60 commits a day anything follows anything. Reads git only.
"""
from __future__ import annotations

import json
import random
import re
import statistics
import subprocess
import sys
from bisect import bisect_right
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PARTS = ("loadout/guards", "loadout/checks", "loadout/kits", "loadout/skills", "loadout/presets", "loadout/stacks", "workshop/bench", "workshop/build",
         "workshop/maps", "workshop/research", "workshop/vaults", "workshop/lab", "apps", "config", "memory", ".claude")
BULK = 40                                   # a commit that touches more files is a flood, not a drop


def drops() -> list[tuple[int, list[str]]]:
    """[(unix time, files)] of every commit that is no merge and no flood, oldest first."""
    log = subprocess.run(["git", "-C", str(ROOT), "log", "--no-merges", "--format=%x01%ct", "--name-only", "HEAD"], capture_output=True, text=True,
                         encoding="utf-8", errors="replace").stdout
    out = []
    for block in log.split("\x01")[1:]:
        when, *names = [line for line in block.splitlines() if line]
        if 0 < len(names) <= BULK:
            out.append((int(when), names))
    return sorted(out)


def uses() -> dict[str, set[str]]:
    """{script: the scripts and documents that name it} among today's files, for names that only one file has."""
    names = subprocess.run(["git", "-C", str(ROOT), "ls-files", "loadout", "workshop/bench", "workshop/build"], capture_output=True, text=True).stdout.splitlines()
    names = [n for n in names if n.endswith((".py", ".txt", ".json")) and "archive" not in n and ".d/" not in n]
    stems = defaultdict(list)
    for n in names:
        if n.endswith(".py"):
            stems[Path(n).stem].append(n)
    only = {stem: homes[0] for stem, homes in stems.items() if len(homes) == 1 and len(stem) > 5}
    out = defaultdict(set)
    for n in names:
        if n.endswith(".py"):
            for word in set(re.findall(r"\w+", (ROOT / n).read_text(encoding="utf-8", errors="replace"))) & only.keys():
                if only[word] != n:
                    out[only[word]].add(n)
    return out


def after(when: list[int], start: int) -> float | None:
    """Hours from `start` to the next change in a sorted list, later than it."""
    i = bisect_right(when, start)
    return (when[i] - start) / 3600 if i < len(when) else None


def front(log: list, users: dict[str, set[str]], days: int = 3, seed: int = 1) -> dict[str, tuple[int, float, float]]:
    """{ring: (looks, share that changed within the days, the same for that very file counted from a random drop)}."""
    changed = defaultdict(list)
    for when, names in log:
        for name in names:
            changed[name].append(when)
    times, rng = [when for when, _ in log], random.Random(seed)
    out = {}
    second = {a: {c for b in bs for c in users.get(b, ())} - bs - {a} for a, bs in users.items()}
    for ring, near in (("in the same commit", users), ("files that use it", users), ("files that use those", second)):
        hits, chance = [], []
        for name, others in near.items():
            for when in changed.get(name, []):
                for other in sorted(others):
                    if other not in changed or changed[other][0] > when:
                        continue            # it was not there yet
                    blind = rng.choice(times[bisect_right(times, changed[other][0] - 1):])
                    if ring == "in the same commit":
                        hits.append(when in changed[other])
                        chance.append(blind in changed[other])
                    elif when not in changed[other]:
                        hits.append((after(changed[other], when) or 1e9) <= days * 24)
                        chance.append((after(changed[other], blind) or 1e9) <= days * 24)
        out[ring] = len(hits), sum(hits) / max(1, len(hits)), sum(chance) / max(1, len(chance))
    return out


def part(name: str) -> str:
    return next((p for p in PARTS if name.startswith(p)), "")


def correlation(a: list[float], b: list[float]) -> float:
    return statistics.correlation(a, b) if len(set(a)) > 1 and len(set(b)) > 1 else 0.0


def beat(log: list, hours: int = 6, rounds: int = 200, seed: int = 1) -> list[tuple[float, float, str, str]]:
    """[(how together, chance that shuffled days do as much, part, part)]: each part's share of the commits in a stretch of hours."""
    slots = defaultdict(lambda: defaultdict(int))
    for when, names in log:
        for p in {part(n) for n in names} - {""}:
            slots[when // (hours * 3600)][p] += 1
            slots[when // (hours * 3600)]["all"] += 1
    rows = [s for s in slots.values() if s["all"] >= 5]
    share = {p: [s[p] / s["all"] for s in rows] for p in PARTS}
    share = {p: v for p, v in share.items() if sum(x > 0 for x in v) >= len(rows) / 5}
    rng, out = random.Random(seed), []
    for i, a in enumerate(share):
        for b in list(share)[i + 1:]:
            real = correlation(share[a], share[b])
            other = share[b][:]
            beaten = 0
            for _ in range(rounds):
                rng.shuffle(other)
                beaten += abs(correlation(share[a], other)) >= abs(real)
            out.append((real, beaten / rounds, a, b))
    return sorted(out)


def pond(log: list) -> dict:
    """The drops, small enough for a page: [hours since the first, part or -1, files touched]."""
    start = log[0][0]
    return {"start": start, "parts": PARTS, "drops": [[(when - start) // 3600, PARTS.index(part(names[0])) if part(names[0]) else -1, len(names)] for when, names in log],
            "front": {ring: [round(real, 3), round(chance, 3)] for ring, (_, real, chance) in front(log, uses()).items()}}


def selftest() -> int:
    assert after([10, 7200 + 10], 10) == 2.0 and after([10], 10) is None
    log = [(0, ["a.py", "b.py", "c.py", "z.py"]), (86400, ["a.py"]), (90000, ["b.py"]), (9 * 86400, ["z.py"])]
    got = front(log, {"a.py": {"b.py"}, "b.py": {"c.py"}})
    assert got["files that use it"][0] == 2 and got["files that use it"][1] == 0.5, got
    assert correlation([1, 2, 3], [3, 2, 1]) == -1 and part("loadout/kits/x") == "loadout/kits" and part("x") == ""
    print("RIPPLES OK")
    return 0


def main(argv: list[str]) -> int:
    if argv == ["--selftest"]:
        return selftest()
    log = drops()
    if argv == ["front"]:
        for ring, (looks, real, chance) in front(log, uses()).items():
            print(f"{ring:22} {real:6.1%} of {looks:,} looks; the same file from any other hour {chance:.1%}")
    elif argv == ["beat"]:
        rows = beat(log)
        print(f"{len(log):,} commits; share of the work in six hours; {sum(p < .01 for _, p, _, _ in rows)} of {len(rows)} pairs beat 99% of the shuffles")
        for real, chance, a, b in rows[:8] + rows[-8:]:
            print(f"    {real:+.2f}  {'take turns' if real < 0 else 'move together':14} {a} and {b}   (chance {chance:.3f})")
    elif len(argv) == 2 and argv[0] == "pond":
        got = pond(log)
        Path(argv[1]).write_text(json.dumps(got), encoding="utf-8")
        print(f"{len(got['drops']):,} drops in {argv[1]}")
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
