"""symbiosis - classify a coupling of two things by WHO benefits (backs the symbiosis skill).

Reproduction/coexistence here is symbiosis: two organisms living together. The honest question before you
couple two components is not "does the pair do something" but "who is better off" - a lichen (mutualism, both
gain) is worth building; a parasite (one gains, the other loses) is not. This scores each partner alone vs
coupled and classifies the relationship: mutualism (both gain), commensalism (one gains, one unaffected),
parasitism (one gains, one harmed), or competition (both worse). Pure stdlib.

    from symbiosis import classify, measure
    python symbiosis.py --selftest   # 6/6; parasitism is distinguished from mutualism, not lumped as "it works"
"""
from __future__ import annotations

import sys

EPS = 1e-9


def classify(a_alone: float, b_alone: float, a_coupled: float, b_coupled: float) -> dict:
    """Given each partner's score alone and when coupled, name the relationship by who gained/lost."""
    da, db = a_coupled - a_alone, b_coupled - b_alone
    ga, gb = da > EPS, db > EPS
    la, lb = da < -EPS, db < -EPS
    if ga and gb:
        rel = "mutualism"
    elif (ga and not lb and not gb) or (gb and not la and not ga):
        rel = "commensalism"
    elif (ga and lb) or (gb and la):
        rel = "parasitism"
    elif la and lb:
        rel = "competition"
    else:
        rel = "neutral"
    return {"relationship": rel, "benefit_a": round(da, 6), "benefit_b": round(db, 6),
            "worth_coupling": rel in ("mutualism", "commensalism")}


def measure(a_fn, b_fn, couple_fn, score, x) -> dict:
    """Convenience: score a_fn and b_fn alone on x, and both as improved by couple_fn(a_fn, b_fn, x) -> (a',b'),
    then classify."""
    a_alone, b_alone = score(a_fn(x)), score(b_fn(x))
    a2, b2 = couple_fn(a_fn, b_fn, x)
    return classify(a_alone, b_alone, score(a2), score(b2))


def _selftest() -> bool:
    ok = {}
    ok["both gain -> mutualism"] = (classify(5, 5, 7, 8)["relationship"] == "mutualism")
    ok["one gains, one unaffected -> commensalism"] = (classify(5, 5, 7, 5)["relationship"] == "commensalism")
    ok["one gains, one harmed -> parasitism"] = (classify(5, 5, 7, 3)["relationship"] == "parasitism")
    ok["both worse -> competition"] = (classify(5, 5, 4, 4)["relationship"] == "competition")
    ok["mutualism/commensalism are worth coupling; parasitism is NOT"] = (
        classify(5, 5, 7, 8)["worth_coupling"] and not classify(5, 5, 7, 3)["worth_coupling"])
    # measure end-to-end: coupling that lifts both (each partner's output grows)
    out = measure(lambda x: x, lambda x: x, couple_fn=lambda a, b, x: (a(x) + 2, b(x) + 3),
                  score=lambda v: v, x=10)
    ok["measure() computes and classifies mutualism"] = (out["relationship"] == "mutualism")
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("symbiosis is a library: from symbiosis import classify, measure")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
