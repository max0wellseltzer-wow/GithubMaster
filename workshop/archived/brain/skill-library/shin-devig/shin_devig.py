"""shin_devig - fair probabilities from a bookmaker book or a prediction-market price set (backs the shin-devig skill).

A book's implied probabilities pi_i = 1/decimal_odds sum to more than 1 (the overround). Three ways to remove it:
  multiplicative  p_i = pi_i / sum(pi)                              (proportional; leaves favourite-longshot bias)
  power           p_i = pi_i ** k, with k solved so sum(p) = 1       (bisection on k)
  shin            p_i = (sqrt(z^2 + 4(1-z) pi_i^2 / S) - z) / (2(1-z)), S = sum(pi), z solved so sum(p) = 1
                  (bisection on z in [0, 1)); z is the model's share of insider money.
Shin forward model (used to plant known answers): pi_i = sqrt(z p_i + (1-z) p_i^2) * sum_j sqrt(z p_j + (1-z) p_j^2).
FORMULAS FROM MEMORY - VERIFY against Shin (1993) / Jullien-Salanie (1994) before quoting z in anything public.
The selftest checks the inverse against the forward model, which proves internal consistency, not the citation.

    from shin_devig import devig, implied
    devig([1.91, 1.91])                         # decimal odds -> {overround, shin:{p,z}, multiplicative, power:{p,k}}
    devig([0.55, 0.48], kind="prob")            # prediction-market prices (YES of every outcome)
    python shin_devig.py 2.10 3.40 3.60         # decimal odds of a 3-way book
    python shin_devig.py --american -150 +130
    python shin_devig.py --prob 0.62 0.41
    python shin_devig.py --selftest
"""
from __future__ import annotations

import math
import sys

TOL = 1e-12


def implied(prices, kind: str = "decimal") -> list:
    """Raw implied probabilities from decimal odds, American odds, or prices already in (0, 1)."""
    if not prices or len(prices) < 2:
        raise ValueError("need at least two outcomes")
    out = []
    for x in prices:
        x = float(x)
        if kind == "decimal":
            if not x > 1.0:
                raise ValueError(f"decimal odds must be > 1, got {x}")
            out.append(1.0 / x)
        elif kind == "american":
            if -100 < x < 100:
                raise ValueError(f"American odds must be <= -100 or >= +100, got {x}")
            out.append(100.0 / (x + 100.0) if x > 0 else -x / (-x + 100.0))
        elif kind == "prob":
            if not 0.0 < x < 1.0:
                raise ValueError(f"a probability/price must be in (0, 1), got {x}")
            out.append(x)
        else:
            raise ValueError(f"unknown kind {kind!r}")
    return out


def _bisect(f, lo, hi, it=200):
    flo = f(lo)
    for _ in range(it):
        mid = (lo + hi) / 2
        fm = f(mid)
        if (fm > 0) == (flo > 0):
            lo, flo = mid, fm
        else:
            hi = mid
        if hi - lo < TOL:
            break
    return (lo + hi) / 2


def multiplicative(pi) -> list:
    s = sum(pi)
    return [x / s for x in pi]


def power(pi) -> dict:
    """k with sum(pi^k) = 1; k > 1 for an overround book, < 1 for an underround one."""
    s = sum(pi)
    if abs(s - 1) < TOL:
        return {"p": list(pi), "k": 1.0}
    lo, hi = (1.0, 1.0) if s > 1 else (1e-6, 1.0)
    if s > 1:
        while sum(x ** hi for x in pi) > 1:
            hi *= 2
    k = _bisect(lambda k: sum(x ** k for x in pi) - 1, lo, hi)
    p = [x ** k for x in pi]
    t = sum(p)
    return {"p": [x / t for x in p], "k": k}


def _shin_p(pi, s, z):
    return [(math.sqrt(z * z + 4 * (1 - z) * x * x / s) - z) / (2 * (1 - z)) for x in pi]


def shin(pi) -> dict:
    """Shin's z by bisection. Defined only for an overround book (sum(pi) > 1): sum(p(z=0)) = sqrt(S) > 1 and the
    sum falls monotonically to below 1 as z -> 1."""
    s = sum(pi)
    if s <= 1 + 1e-12:
        return {"p": None, "z": None, "note": "book is not overround (sum <= 1); Shin undefined - use multiplicative"}
    z = _bisect(lambda z: sum(_shin_p(pi, s, z)) - 1, 0.0, 1 - 1e-9)
    p = _shin_p(pi, s, z)
    return {"p": p, "z": z, "residual": sum(p) - 1}


def shin_forward(p, z) -> list:
    """Plant: fair probabilities + insider share -> the implied probabilities Shin's bookmaker would quote."""
    r = [math.sqrt(z * q + (1 - z) * q * q) for q in p]
    t = sum(r)
    return [x * t for x in r]


def devig(prices, kind: str = "decimal") -> dict:
    pi = implied(prices, kind)
    return {"implied": pi, "overround": sum(pi) - 1, "multiplicative": multiplicative(pi), "power": power(pi),
            "shin": shin(pi), "formulas": "from memory - verify"}


def render(r: dict) -> str:
    sh = r["shin"]
    lines = [f"overround {r['overround']*100:+.3f}%   shin z = {sh['z']:.5f}" if sh["z"] is not None
             else f"overround {r['overround']*100:+.3f}%   {sh['note']}",
             f"{'i':>3} {'implied':>9} {'mult':>9} {'power':>9} {'shin':>9}"]
    for i, x in enumerate(r["implied"]):
        s = f"{sh['p'][i]:9.5f}" if sh["p"] else f"{'-':>9}"
        lines.append(f"{i:3d} {x:9.5f} {r['multiplicative'][i]:9.5f} {r['power']['p'][i]:9.5f} {s}")
    lines.append(f"power k = {r['power']['k']:.5f}; formulas from memory - verify")
    return "\n".join(lines)


def _selftest() -> bool:
    import random
    rng = random.Random("shin-devig/selftest")
    ok = {}
    p_true, z_true = [0.5, 0.3, 0.2], 0.04
    r = devig(shin_forward(p_true, z_true), kind="prob")
    ok["planted Shin book (p=.5/.3/.2, z=.04) -> z and p recovered to 1e-9"] = (
        abs(r["shin"]["z"] - z_true) < 1e-9 and all(abs(a - b) < 1e-9 for a, b in zip(r["shin"]["p"], p_true)))
    worst = 0.0
    for _ in range(50):
        n = rng.randint(2, 8)
        w = [rng.random() + 0.05 for _ in range(n)]
        p = [x / sum(w) for x in w]
        z = rng.uniform(0.001, 0.15)
        got = shin(shin_forward(p, z))
        worst = max(worst, abs(got["z"] - z), *(abs(a - b) for a, b in zip(got["p"], p)))
    ok[f"50 random planted books (2-8 outcomes) round-trip (worst err {worst:.1e} < 1e-8)"] = worst < 1e-8
    even = devig([1.91, 1.91])
    ok["symmetric -110/-110 book: overround 4.712%, every method gives 0.5/0.5"] = (
        abs(even["overround"] - 0.047120) < 1e-5 and all(abs(x - 0.5) < 1e-12 for m in
        (even["multiplicative"], even["power"]["p"], even["shin"]["p"]) for x in m))
    fav = devig([1.25, 4.5])
    ok["longshot bias - Shin and power shade the longshot below multiplicative"] = (
        fav["shin"]["p"][1] < fav["multiplicative"][1] and fav["power"]["p"][1] < fav["multiplicative"][1])
    ok["american -110/-110 equals decimal 1.9091/1.9091"] = abs(
        devig([-110, -110], "american")["overround"] - devig([210 / 110, 210 / 110])["overround"]) < 1e-12
    under = devig([0.45, 0.50], kind="prob")
    ok["underround price set: Shin refuses (z None) but multiplicative still normalises"] = (
        under["shin"]["z"] is None and abs(sum(under["multiplicative"]) - 1) < 1e-12)
    bad = 0
    for args in (([0.9, 2.0], "decimal"), ([2.0], "decimal"), ([1.5, 1.2], "prob"), ([-50, 120], "american")):
        try:
            devig(*args)
        except ValueError:
            bad += 1
    ok["planted bad inputs refused (odds <= 1, one outcome, price >= 1, American -50)"] = bad == 4
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    kind = "decimal"
    if argv[0] in ("--american", "--prob", "--decimal"):
        kind, argv = argv[0][2:], argv[1:]
    try:
        print(render(devig([float(a) for a in argv], kind)))
    except ValueError as e:
        print(f"refused: {e}")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
