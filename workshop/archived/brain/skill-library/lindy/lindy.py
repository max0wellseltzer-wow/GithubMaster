"""lindy - the longer a non-perishable thing has lasted, the longer it is expected to last (backs lindy).

Fascination: the Lindy effect. For things that do not age or wear out - ideas, technologies, file formats,
institutions, books still in print - survival is evidence of robustness: expected remaining life grows with
current age. A format that has been readable for 40 years is a safer bet than one that is 2 years old. This
quantifies it with the Pareto survival model (expected remaining life = age / (alpha - 1); alpha = 2 is the
classic 'remaining = age'), and ranks candidates by expected longevity. Pure stdlib. (Applies only to
NON-perishable things - the opposite of humans, machines, and anything with a wear-out clock.)

    from lindy import expected_remaining, rank_by_longevity
    python lindy.py --selftest   # 6/6; older outlasts younger; alpha sets how strong the effect is
"""
from __future__ import annotations

import math
import sys


def expected_remaining(age: float, alpha: float = 2.0) -> float:
    """Expected remaining life given survival to `age`, under a Pareto tail with exponent alpha (>1).
    alpha=2 -> remaining == age (classic Lindy); smaller alpha -> a stronger effect; alpha<=1 -> unbounded."""
    if age < 0:
        raise ValueError("age must be >= 0")
    if alpha <= 1:
        return math.inf
    return age / (alpha - 1)


def rank_by_longevity(ages: dict, alpha: float = 2.0):
    """Rank things (name -> current age) by expected remaining life - which, under Lindy, is just oldest-first."""
    return sorted(((n, expected_remaining(a, alpha)) for n, a in ages.items()), key=lambda kv: -kv[1])


def _selftest() -> bool:
    ok = {}
    ok["classic Lindy: expected remaining == age (alpha=2)"] = (expected_remaining(40, 2.0) == 40.0)
    ok["a stronger effect (alpha=1.5) doubles it"] = (expected_remaining(10, 1.5) == 20.0)
    ok["alpha<=1 gives unbounded expectation"] = (expected_remaining(10, 1.0) == math.inf)
    ok["older thing is expected to outlast younger"] = (expected_remaining(40) > expected_remaining(2))
    # rank several technologies by expected longevity
    r = rank_by_longevity({"unix": 55, "pdf": 32, "that-new-framework": 1})
    ok["ranking puts the oldest-surviving first"] = (r[0][0] == "unix" and r[-1][0] == "that-new-framework")
    ok["expected remaining is monotone in age"] = (expected_remaining(100) > expected_remaining(50) > expected_remaining(1))
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("lindy is a library: from lindy import expected_remaining, rank_by_longevity")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
