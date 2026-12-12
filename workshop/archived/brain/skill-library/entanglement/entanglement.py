"""entanglement - declare pairs of values that must stay correlated, and catch decoherence (backs entanglement).

Fascination: quantum entanglement. Two entangled particles have states that must stay perfectly correlated -
measure one and you know the other, no matter the distance; a break in that correlation is decoherence. As a
tool that is a standing cross-field invariant: declare that two values must always satisfy a relation (equal,
opposite, sum-to-constant, start<=end), then check a state and get told exactly which bonds have decohered. It
is the always-true-together check that catches the bug where two fields drift out of agreement. Pure stdlib.

    from entanglement import entangle, check, EQUAL, OPPOSITE, sum_to
    python entanglement.py --selftest   # 6/6; a consistent state is coherent; a broken pair is named
"""
from __future__ import annotations

import sys

EQUAL = lambda a, b: a == b                              # noqa: E731
OPPOSITE = lambda a, b: a == -b                          # noqa: E731


def sum_to(total, tol=1e-9):
    """Relation: a + b must equal `total` (e.g. debits + credits == 0, split fractions == 1)."""
    return lambda a, b: a is not None and b is not None and abs((a + b) - total) <= tol


def ordered(a, b):
    """Relation: a <= b (e.g. start <= end, min <= max)."""
    return a is not None and b is not None and a <= b


def entangle(a_key: str, b_key: str, relation, name: str = "") -> dict:
    return {"a": a_key, "b": b_key, "relation": relation, "name": name or f"{a_key}~{b_key}"}


def check(bonds, state: dict) -> dict:
    """Check every entangled bond against `state` (a dict of values). Returns coherence and the decohered
    bonds. A bond whose relation raises or is False is a violation."""
    violations = []
    for bond in bonds:
        a, b = state.get(bond["a"]), state.get(bond["b"])
        try:
            holds = bool(bond["relation"](a, b))
        except Exception:
            holds = False
        if not holds:
            violations.append({"bond": bond["name"], "a": bond["a"], "b": bond["b"], "a_val": a, "b_val": b})
    return {"coherent": not violations, "violations": violations}


def _selftest() -> bool:
    ok = {}
    bonds = [entangle("debits", "credits", sum_to(0.0), "ledger-balances"),
             entangle("start", "end", ordered, "start-before-end"),
             entangle("x", "mirror_x", OPPOSITE, "mirror")]
    good = {"debits": 100, "credits": -100, "start": 1, "end": 5, "x": 3, "mirror_x": -3}
    r = check(bonds, good)
    ok["a fully consistent state is coherent"] = (r["coherent"] is True)
    # break the ledger balance
    bad = dict(good, credits=-90)
    rb = check(bonds, bad)
    ok["a broken sum-bond decoheres"] = (rb["coherent"] is False)
    ok["the violation names the right bond"] = (rb["violations"][0]["bond"] == "ledger-balances")
    # break ordering
    ro = check(bonds, dict(good, start=9))
    ok["an out-of-order pair is caught"] = (any(v["bond"] == "start-before-end" for v in ro["violations"]))
    # a missing value decoheres rather than crashing
    rm = check(bonds, {"debits": 100})
    ok["a missing value decoheres (no crash)"] = (rm["coherent"] is False)
    # EQUAL relation works
    ok["EQUAL bond holds for equal values"] = (check([entangle("p", "q", EQUAL)], {"p": 5, "q": 5})["coherent"])
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("entanglement is a library: from entanglement import entangle, check, EQUAL, OPPOSITE, sum_to, ordered")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
