"""triage - treat the highest-priority cases first under limited capacity; defer the rest (backs the triage skill).

Fascination: battlefield/ER triage. When there are more casualties than hands, you don't go first-come-first-
served - you rank by urgency and treat the most critical you can, accepting that some wait. It is the honest
response to scarce capacity: an explicit priority order and a hard cutoff, not an implicit one. This ranks
discrete cases by a score and allocates capacity to the top ones, reporting who is treated and who is deferred.
Pure stdlib.

    from triage import triage
    python triage.py --selftest   # 6/6; highest priority treated first; capacity is a hard cutoff
"""
from __future__ import annotations

import sys


def triage(cases, capacity: int, score=lambda c: c.get("priority", 0)) -> dict:
    """Rank `cases` by `score` (higher = more urgent) and treat the top `capacity` of them; defer the rest.
    Returns the treated and deferred indices (original order within each), stable for ties. Capacity is a hard
    cutoff - some urgent-but-over-capacity cases wait, which is the point."""
    ranked = sorted(range(len(cases)), key=lambda i: -score(cases[i]))
    treated = sorted(ranked[:max(0, capacity)])
    deferred = sorted(ranked[max(0, capacity):])
    return {"treated": treated, "deferred": deferred,
            "n_treated": len(treated), "n_deferred": len(deferred), "capacity": capacity}


def _selftest() -> bool:
    ok = {}
    cases = [{"priority": 3}, {"priority": 9}, {"priority": 1}, {"priority": 7}]
    r = triage(cases, capacity=2)
    ok["treats the two highest-priority cases"] = (set(r["treated"]) == {1, 3})       # priorities 9 and 7
    ok["defers the rest"] = (set(r["deferred"]) == {0, 2})
    ok["a higher-priority case is always treated over a lower one"] = (0 not in r["treated"])
    # zero capacity treats no one
    ok["zero capacity treats no one"] = (triage(cases, 0)["n_treated"] == 0)
    # capacity exceeding the count treats everyone
    ok["ample capacity treats everyone"] = (triage(cases, 10)["n_deferred"] == 0)
    # a custom score (severity x urgency)
    cc = [{"sev": 2, "urg": 5}, {"sev": 9, "urg": 1}, {"sev": 4, "urg": 4}]
    rc = triage(cc, 1, score=lambda c: c["sev"] * c["urg"])    # scores: 10, 9, 16 -> index 2 wins
    ok["a custom severity x urgency score ranks correctly"] = (rc["treated"] == [2])
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("triage is a library: from triage import triage")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
