"""quorum - act only when enough independent voices agree (backs the quorum-sense skill).

Reproduction/coordination here is quorum sensing: bacteria hold off on a collective action (glowing, forming
a biofilm, turning virulent) until enough of them are present and agreeing - a density threshold prevents a
lone cell from committing the colony. Apply it to decisions: trigger an action only when the agreeing fraction
of independent votes crosses a threshold, otherwise ABSTAIN. Supports equal and weighted votes. Pure stdlib.

    from quorum import quorum, weighted_quorum
    python quorum.py --selftest   # 6/6; below threshold it abstains, an empty vote never acts
"""
from __future__ import annotations

import sys


def quorum(votes, threshold: float = 0.5) -> dict:
    """votes: an iterable of truthy/falsy votes. Decide True iff (yes / n) >= threshold. An empty vote never
    reaches quorum (a colony of zero does not act)."""
    votes = list(votes)
    n = len(votes)
    yes = sum(1 for v in votes if v)
    frac = yes / n if n else 0.0
    met = n > 0 and frac >= threshold
    return {"decision": met, "yes": yes, "n": n, "fraction": round(frac, 4),
            "threshold": threshold, "quorum_met": met}


def weighted_quorum(votes_weights, threshold: float = 0.5) -> dict:
    """votes_weights: iterable of (vote, weight). Decide by the weighted agreeing fraction."""
    vw = list(votes_weights)
    tot = sum(w for _, w in vw)
    yes = sum(w for v, w in vw if v)
    frac = yes / tot if tot else 0.0
    met = tot > 0 and frac >= threshold
    return {"decision": met, "yes_weight": yes, "total_weight": tot,
            "fraction": round(frac, 4), "threshold": threshold, "quorum_met": met}


def _selftest() -> bool:
    ok = {}
    ok["majority reaches quorum at 0.5"] = quorum([1, 1, 1, 0, 0], 0.5)["decision"] is True
    ok["below a high threshold it ABSTAINS"] = quorum([1, 1, 1, 0, 0], 0.7)["decision"] is False
    ok["unanimous always reaches quorum"] = quorum([1, 1, 1], 0.99)["decision"] is True
    ok["an empty vote never acts (no lone-cell commit)"] = quorum([], 0.0)["decision"] is False
    # weighted: one heavy dissenter can block a headcount majority
    wq = weighted_quorum([(True, 1), (True, 1), (False, 5)], 0.5)
    ok["weighted vote lets weight override headcount"] = (wq["decision"] is False and wq["fraction"] < 0.5)
    ok["weighted agreement passes when weight agrees"] = (
        weighted_quorum([(True, 5), (False, 1)], 0.6)["decision"] is True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("quorum is a library: from quorum import quorum, weighted_quorum")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
