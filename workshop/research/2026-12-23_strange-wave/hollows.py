"""hollows.py: the empty places between two pieces, and whether they say what gets invented next (lexicon ideas 108, 69).

A hollow is the point halfway between two pieces where no piece stands. The claim worth testing is that hollows are
prophetic: the next piece built lands in one. So the miner is sent back in time. On each past day it sees only the
pieces that lived then, names its best hollows, and is scored on the pieces born afterwards, beside two controls that
know nothing: the same number of random pairs, and the same number of single living pieces.

    python -B hollows.py map [--top N]      today's hollows: the two edges, and the words that would meet there
    python -B hollows.py prophecy           the time-travel test, with its controls
    python -B hollows.py --selftest

Score of a day = the mean, over the pieces born later, of the cosine to the nearest predicted point. Reads git only.
"""
from __future__ import annotations

import random
import sys

from ghosts import commit_at, cos, git, pieces, unit, vectors, words

DAYS = ["2026-11-24", "2026-11-28", "2026-11-30", "2026-12-04", "2026-12-10", "2026-12-14"]
KIN = 0.08      # edges must share something, or every pair of strangers is a hollow
TWINS = 0.45    # edges this close are the same idea twice, with nothing between them


def middle(a: dict[str, float], b: dict[str, float]) -> dict[str, float]:
    return unit({w: a.get(w, 0) + b.get(w, 0) for w in {*a, *b}})


def hollows(vecs: dict[str, dict[str, float]], top: int) -> list[tuple[float, str, str, str]]:
    """The best hollows as (depth, edge, edge, nearest other piece). Each piece is an edge once at most.

    Depth = how alike the edges are, less how close any third piece comes to their middle: two pieces that call to
    each other over an empty place."""
    names = sorted(vecs)
    near = {a: {b: cos(vecs[a], vecs[b]) for b in names if b != a} for a in names}
    rows = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            kin = near[a][b]
            if not KIN <= kin <= TWINS:
                continue
            size = (2 + 2 * kin) ** 0.5
            full, third = max(((near[a][c] + near[b][c]) / size, c) for c in names if c != a and c != b)
            rows.append((kin - full, a, b, third))
    rows.sort(key=lambda r: (-r[0], r[1], r[2]))
    out, used = [], set()
    for row in rows:
        if row[1] in used or row[2] in used:
            continue
        used |= {row[1], row[2]}
        out.append(row)
        if len(out) == top:
            break
    return out


def reach(points: list[dict[str, float]], born: list[dict[str, float]]) -> float:
    return sum(max(cos(p, n) for p in points) for n in born) / len(born)


def prophecy(days: list[str], top: int = 20, draws: int = 200) -> list[dict]:
    """One row per past day: the miner's reach, each control's mean, and how often a control did as well."""
    now, rng, rows = pieces(), random.Random(23), []
    for day in days:
        then = pieces(commit_at(day))
        vecs, weight = vectors(then)
        born = [unit({w: weight[w] for w in set(words(t)) if w in weight}) for n, t in now.items() if n not in then]
        born = [b for b in born if b]
        if len(then) < 10 or len(born) < 10:
            continue
        found = hollows(vecs, top)
        mine = reach([middle(vecs[a], vecs[b]) for _, a, b, _ in found], born)
        names, pairs, singles = sorted(vecs), [], []
        for _ in range(draws):
            picks = [rng.sample(names, 2) for _ in found]
            pairs.append(reach([middle(vecs[a], vecs[b]) for a, b in picks], born))
            singles.append(reach([vecs[n] for n in rng.sample(names, min(len(found), len(names)))], born))
        rows.append({"day": day, "lived": len(then), "born": len(born), "hollows": mine,
                     "pairs": sum(pairs) / draws, "singles": sum(singles) / draws,
                     "pairs_as_good": sum(p >= mine for p in pairs) / draws,
                     "singles_as_good": sum(s >= mine for s in singles) / draws})
    return rows


def meeting(a: dict[str, float], b: dict[str, float], n: int = 6) -> list[str]:
    """The words of the middle, heaviest first, taken from both edges in turn."""
    left, right = (sorted(v, key=lambda w: -v[w]) for v in (a, b))
    out: list[str] = []
    for pair in zip(left, right):
        out += [w for w in pair if w not in out]
    return out[:n]


def selftest() -> int:
    vecs, _ = vectors({"red": "apple stem crimson fruit", "blue": "berry stem azure fruit", "far": "engine piston oil"})
    got = hollows(vecs, 5)
    assert [r[1:3] for r in got] == [("blue", "red")], got
    vecs, _ = vectors({"red": "apple stem crimson fruit", "blue": "berry stem azure fruit",
                       "mid": "apple stem crimson berry azure fruit", "far": "engine piston oil"})
    assert not any(r[1:3] == ("blue", "red") and r[0] > got[0][0] for r in hollows(vecs, 5)), "a filled hollow got deeper"
    assert reach([{"a": 1.0}], [{"a": 1.0}, {"b": 1.0}]) == 0.5
    print("HOLLOWS OK")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    if argv[:1] == ["prophecy"]:
        if git("rev-parse", "--is-shallow-repository").strip() == b"true":
            print("this clone has no past: git fetch --unshallow origin")
            return 2
        print("day         lived  born  hollows  random pairs (as good)  random pieces (as good)")
        for r in prophecy(DAYS):
            print(f"{r['day']}  {r['lived']:5}  {r['born']:4}    {r['hollows']:.3f}         {r['pairs']:.3f} "
                  f"({r['pairs_as_good']:4.0%})          {r['singles']:.3f} ({r['singles_as_good']:4.0%})")
        return 0
    if argv[:1] == ["map"]:
        top = int(argv[argv.index("--top") + 1]) if "--top" in argv else 12
        vecs, _ = vectors(pieces())
        for depth, a, b, third in hollows(vecs, top):
            print(f"{depth:+.3f}  {a}  ^/  {b}: {', '.join(meeting(vecs[a], vecs[b]))}  (nearest: {third})")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
