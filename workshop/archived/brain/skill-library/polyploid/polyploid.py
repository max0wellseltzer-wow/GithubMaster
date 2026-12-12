"""polyploid - run a capability in N redundant copies and combine, so one bad copy can't decide (backs polyploid).

Reproduction here is polyploidy: plants that carry several copies of their whole genome are robust - a fault in
one copy is outvoted by the others. Apply it to a computation: run N independent "chromosomes" (copies, maybe
with different seeds or implementations), drop the ones that fail, and combine the survivors by median or
majority. A single wrong or crashing copy no longer decides the answer. Pure stdlib.

    from polyploid import express
    python polyploid.py --selftest   # 6/6; a faulty copy is outvoted, and all-fail is surfaced not hidden
"""
from __future__ import annotations

import sys
from collections import Counter


def express(chromosomes, x, combine: str = "median") -> dict:
    """Run every chromosome on x, drop the ones that raise, combine the survivors. combine='median' (numeric)
    or 'majority' (discrete vote). Raises only if EVERY copy failed - a silent empty result would be the bug
    redundancy is meant to prevent."""
    vals, failed = [], 0
    for c in chromosomes:
        try:
            vals.append(c(x))
        except Exception:
            failed += 1
    if not vals:
        raise RuntimeError("all chromosomes failed - no quorum")
    if combine == "majority":
        value = Counter(vals).most_common(1)[0][0]
    else:
        s = sorted(vals)
        value = s[len(s) // 2]
    return {"value": value, "ploidy": len(chromosomes), "survived": len(vals), "failed": failed}


def _selftest() -> bool:
    ok = {}
    good = lambda x: x * 2          # noqa: E731
    wrong = lambda x: x * 2 + 100   # noqa: E731  a miscalibrated copy
    crash = lambda x: 1 / 0         # noqa: E731  a crashing copy
    # 1) two good + one wrong: median is outvoted toward the correct value
    r = express([good, good, wrong], 5, combine="median")
    ok["a wrong copy is outvoted (median = 10, not 110)"] = (r["value"] == 10 and r["survived"] == 3)
    # 2) a crashing copy is dropped, survivors still answer
    r2 = express([good, good, crash], 5, combine="median")
    ok["a crashing copy is dropped, quorum survives"] = (r2["value"] == 10 and r2["survived"] == 2 and r2["failed"] == 1)
    # 3) majority vote on discrete labels
    r3 = express([lambda x: "A", lambda x: "A", lambda x: "B"], 0, combine="majority")
    ok["majority vote picks the plurality label"] = (r3["value"] == "A")
    # 4) all-fail is raised, never silently empty
    raised = False
    try:
        express([crash, crash], 1)
    except RuntimeError:
        raised = True
    ok["all-copies-fail is surfaced (raises)"] = raised
    # 5) reports ploidy and failure count honestly
    ok["reports ploidy/survived/failed"] = (r2["ploidy"] == 3 and r2["failed"] == 1)
    ok["deterministic"] = (express([good, good, wrong], 5) == r)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("polyploid is a library: from polyploid import express")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
