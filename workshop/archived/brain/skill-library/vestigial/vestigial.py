"""vestigial - find structure that still exists but hasn't been used in a long time (backs the vestigial skill).

Fascination: vestigial organs. Evolution leaves behind structures that once had a function and now just persist
- the appendix, wing stubs on flightless birds. Codebases and systems accumulate the same: a feature flag no
one toggles, a code path never hit, an endpoint with no callers, a config key read nowhere. They cost
maintenance and confuse readers. Given when each element was last used, this separates the still-active from the
vestigial (not used within a recency window) - the removal candidates. Pure stdlib.

    from vestigial import find_vestigial
    python vestigial.py --selftest   # 6/6; long-unused elements are flagged; recently-used ones are active
"""
from __future__ import annotations

import sys


def find_vestigial(last_used: dict, now: float, max_age: float) -> dict:
    """last_used: {element: time it was last used}. An element is vestigial if it has not been used within the
    last `max_age` (now - last_used > max_age). Returns the vestigial (removal-candidate) and active elements,
    with each vestigial element's age."""
    vestigial, active = [], []
    ages = {}
    for el, t in last_used.items():
        age = now - t
        ages[el] = age
        (vestigial if age > max_age else active).append(el)
    return {"vestigial": sorted(vestigial, key=lambda e: -ages[e]), "active": sorted(active),
            "ages": ages}


def _selftest() -> bool:
    ok = {}
    last = {"active_fn": 100, "old_flag": 10, "recent_fn": 95, "never_used": 0, "just_used": 100}
    r = find_vestigial(last, now=100, max_age=20)
    ok["a long-unused element is vestigial"] = ("old_flag" in r["vestigial"])
    ok["a never-used element is vestigial"] = ("never_used" in r["vestigial"])
    ok["a recently-used element is active"] = ("recent_fn" in r["active"] and "active_fn" in r["active"])
    ok["the just-used element is active"] = ("just_used" in r["active"])
    ok["vestigial is ranked oldest-first"] = (r["vestigial"][0] == "never_used")   # age 100 > old_flag's 90
    # tightening the window reclassifies a borderline element
    r2 = find_vestigial(last, now=100, max_age=3)
    ok["a tighter window flags more as vestigial"] = ("recent_fn" in r2["vestigial"])   # age 5 > 3
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("vestigial is a library: from vestigial import find_vestigial")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
