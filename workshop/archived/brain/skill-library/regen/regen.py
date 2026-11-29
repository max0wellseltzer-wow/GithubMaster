"""regen - regrow a whole from a fragment by deriving the missing parts (backs the regen skill).

Reproduction here is regeneration: a starfish arm regrows the whole animal because the fragment carries enough
to derive the rest. For state/data that means: given a fragment (some parts) and a set of derivation rules
(part <- function of already-known parts), iteratively grow the whole, or report exactly what cannot be
reached because the fragment lacked a stem part. It is a dependency-closure / fixpoint computation framed as
regeneration - recover full state from a seed. Pure stdlib.

    from regen import regenerate
    python regen.py --selftest   # 6/6; a fragment missing the stem is proven unable to regrow the whole
"""
from __future__ import annotations

import sys


def regenerate(fragment: dict, rules: dict) -> dict:
    """fragment: {part_name: value} known at the start. rules: {part_name: (deps_list, derive_fn)} where
    derive_fn(known_dict) -> value, callable once all deps are known. Grows the fragment to a fixpoint.
    Returns the regrown whole, which parts were regrown, and any that stayed unreachable (missing stem)."""
    known = dict(fragment)
    regrown = []
    changed = True
    while changed:
        changed = False
        for part, (deps, fn) in rules.items():
            if part in known:
                continue
            if all(d in known for d in deps):
                known[part] = fn(known)
                regrown.append(part)
                changed = True
    unreachable = [p for p in rules if p not in known]
    return {"whole": known, "regrown": regrown, "unreachable": unreachable,
            "complete": not unreachable}


def _selftest() -> bool:
    ok = {}
    # a linear body plan: B<-A, C<-B, D<-C
    rules = {
        "B": (["A"], lambda k: k["A"] + 1),
        "C": (["B"], lambda k: k["B"] + 1),
        "D": (["C"], lambda k: k["C"] + 1),
    }
    # fragment carrying the stem (A) regrows the whole animal
    r = regenerate({"A": 10}, rules)
    ok["a fragment with the stem regrows the whole"] = (r["complete"] and r["whole"]["D"] == 13)
    ok["reports which parts were regrown"] = (set(r["regrown"]) == {"B", "C", "D"})
    # a fragment WITHOUT the stem cannot regrow past what it has
    r2 = regenerate({"C": 5}, rules)      # has C and D-reachable, but not A/B
    ok["a fragment missing the stem cannot fully regrow"] = (r2["complete"] is False)
    ok["names the unreachable parts"] = (set(r2["unreachable"]) == {"B"})
    ok["still regrows what it CAN (D from C)"] = (r2["whole"].get("D") == 6)
    # a diamond: D needs B and C, both need A
    diamond = {"B": (["A"], lambda k: k["A"] * 2), "C": (["A"], lambda k: k["A"] * 3),
               "D": (["B", "C"], lambda k: k["B"] + k["C"])}
    r3 = regenerate({"A": 1}, diamond)
    ok["multi-dependency parts regrow in order"] = (r3["complete"] and r3["whole"]["D"] == 5)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("regen is a library: from regen import regenerate")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
