"""antifragile - does a payoff GAIN from volatility (convex) or get hurt by it (concave)? (backs antifragile).

Fascination: antifragility (Taleb) and Jensen's inequality. Some things gain from disorder: a position with
optionality does better when outcomes swing wildly than when they sit still, because its payoff curve bends
upward (convex). Others are fragile: the same volatility hurts them (concave payoff). The tell is the Jensen
gap - the average of the payoff at two symmetric shocks versus the payoff at the center. Positive = convex =
antifragile (volatility helps); negative = concave = fragile; zero = linear = indifferent. Pure stdlib.

    from antifragile import jensen_gap, classify
    python antifragile.py --selftest   # 6/6; x^2 is antifragile, -x^2/sqrt are fragile, a line is robust
"""
from __future__ import annotations

import sys


def jensen_gap(f, x: float, d: float) -> float:
    """(f(x+d) + f(x-d))/2 - f(x). Positive = convex (gains from a symmetric shock), negative = concave."""
    return (f(x + d) + f(x - d)) / 2 - f(x)


def classify(f, x: float, d: float) -> dict:
    """Label the payoff's response to volatility at x with shock size d."""
    g = jensen_gap(f, x, d)
    if g > 1e-9:
        label = "antifragile (convex: gains from volatility)"
    elif g < -1e-9:
        label = "fragile (concave: harmed by volatility)"
    else:
        label = "robust (linear: indifferent to volatility)"
    return {"jensen_gap": round(g, 6), "label": label}


def _selftest() -> bool:
    ok = {}
    ok["x^2 is antifragile (convex)"] = (classify(lambda x: x * x, 3, 1)["label"].startswith("antifragile"))
    ok["-x^2 is fragile (concave)"] = (classify(lambda x: -(x * x), 3, 1)["label"].startswith("fragile"))
    ok["sqrt is fragile (concave)"] = (classify(lambda x: x ** 0.5, 4, 1)["label"].startswith("fragile"))
    ok["a straight line is robust (linear)"] = (classify(lambda x: 2 * x + 1, 3, 1)["label"].startswith("robust"))
    # the gap scales with the square of the shock for a quadratic (convexity is real, not noise)
    g1 = jensen_gap(lambda x: x * x, 0, 1)
    g2 = jensen_gap(lambda x: x * x, 0, 2)
    ok["convexity grows with shock size"] = (g2 > g1 > 0 and abs(g2 - 4 * g1) < 1e-9)
    # a capped (concave) payoff: min(x, 5) is fragile above the cap
    ok["a capped payoff is fragile near the cap"] = (jensen_gap(lambda x: min(x, 5), 5, 2) < 0)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("antifragile is a library: from antifragile import jensen_gap, classify")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
