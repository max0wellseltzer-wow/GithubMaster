"""sand.py: are big changes just avalanches? (sandpile avalanches, from the wacky catalogue)

Drop grains on a pile one at a time. Mostly nothing slides; now and then half the pile goes, and nothing about that last grain was
special. Such piles have no usual size of slide: the sizes follow a power law. So this asks it of GHM's changes, in lines
touched. Two laws are fitted to the older 60% and judged on the rest: a power law (no usual size) and a lognormal (one
usual size, with a wide spread around it).

    python -B sand.py               both laws on the changes they never saw
    python -B sand.py --selftest

Only changes of 10 lines or more count, for both laws. Generated and mass files are not left out: a slide is a slide. Reads git only.
"""
from __future__ import annotations

import math
import sys

from ghosts import git

LEAST = 10


def sizes() -> list[int]:
    """Lines added and removed by every commit that is no merge, oldest first."""
    out = []
    for block in git("log", "--reverse", "--no-merges", "--numstat", "--format=@@%h").decode(errors="replace").split("@@")[1:]:
        out.append(sum(int(n) for row in block.splitlines() if row.count("\t") >= 2 for n in row.split("\t")[:2] if n.isdigit()))
    return [n for n in out if n >= LEAST]


def power(v: list[int]) -> float:
    return 1 + len(v) / sum(math.log(x / (LEAST - .5)) for x in v)


def power_fit(v: list[int], a: float) -> float:
    """Mean log likelihood of the sizes under the power law."""
    return sum(math.log((a - 1) / (LEAST - .5)) - a * math.log(x / (LEAST - .5)) for x in v) / len(v)


def bell_fit(v: list[int], mid: float, wide: float) -> float:
    """The same under a lognormal that starts at LEAST."""
    kept = .5 * math.erfc((math.log(LEAST - .5) - mid) / wide / math.sqrt(2))
    return sum(-math.log(x * wide * math.sqrt(2 * math.pi)) - ((math.log(x) - mid) / wide) ** 2 / 2 for x in v) / len(v) - math.log(max(kept, 1e-300))


def bell(v: list[int]) -> tuple[float, float]:
    return max(((bell_fit(v, m / 5, w / 10), m / 5, w / 10) for m in range(-10, 50) for w in range(5, 41)), key=lambda r: r[0])[1:]


def report() -> dict:
    v = sizes()
    old, new = v[:int(len(v) * .6)], v[int(len(v) * .6):]
    a, (mid, wide) = power(old), bell(old)
    big = sorted(v, reverse=True)
    return {"n": len(v), "a": a, "usual": round(math.exp(mid)), "gain": bell_fit(new, mid, wide) - power_fit(new, a), "top": sum(big[:len(v) // 100]) / sum(v),
            "middle": big[len(v) // 2], "steps": [[2 ** k, sum(x >= 2 ** k for x in v) / len(v)] for k in range(4, 18)]}


def selftest() -> int:
    slide = [round(9.5 * (1 - (i + .5) / 3000) ** (-1 / 1.2)) for i in range(3000)]                # a = 2.2
    assert 2.05 < power(slide) < 2.35 and power_fit(slide, power(slide)) > bell_fit(slide, *bell(slide)) - .02
    from statistics import NormalDist
    lump = [x for i in range(3000) if (x := round(math.exp(NormalDist(5, .8).inv_cdf((i + .5) / 3000)))) >= LEAST]
    assert bell_fit(lump, *bell(lump)) > power_fit(lump, power(lump)) + .3 and abs(bell(lump)[0] - 5) < .3
    print("SAND OK")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    if argv:
        print(__doc__)
        return 2
    got = report()
    print(f"{got['n']} changes of {LEAST}+ lines; middle one {got['middle']}; the biggest 1% hold {got['top']:.0%} of all lines")
    print(f"power law a = {got['a']:.2f}; lognormal round {got['usual']} lines; on the later 40% the lognormal is better by {got['gain']:+.2f} nats a change")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
