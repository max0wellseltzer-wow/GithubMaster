"""sediment - an append-only layered record where depth encodes age, with unconformity detection (backs sediment).

Fascination: stratigraphy. Sediment deposits in layers, oldest at the bottom, youngest on top - read the column
and you read history in order. A GAP in the record (an unconformity) means a stretch of time where nothing was
deposited or it eroded away - a hiatus you can detect from the jump in ages between adjacent layers. As a tool:
an append-only log where layers go on in time order, depth 0 is the oldest, and a large time gap between
consecutive layers is flagged as a period of missing history. Pure stdlib.

    from sediment import deposit, read_at_depth, unconformities, layer_ages
    python sediment.py --selftest   # 6/6; oldest sits at the bottom; a time gap is flagged as an unconformity
"""
from __future__ import annotations

import sys


def deposit(strata: list, item, t: float) -> list:
    """Lay a new layer on top at time t. Time must not go backward (you cannot deposit beneath existing
    layers) - that monotonicity is what makes depth encode age."""
    if strata and t < strata[-1]["t"]:
        raise ValueError(f"cannot deposit at t={t} beneath an existing layer at t={strata[-1]['t']}")
    strata.append({"item": item, "t": t})
    return strata


def read_at_depth(strata: list, depth: int):
    """Depth 0 is the OLDEST (bottom) layer; the last index is the youngest (top)."""
    if 0 <= depth < len(strata):
        return strata[depth]
    return None


def layer_ages(strata: list) -> list:
    return [layer["t"] for layer in strata]


def unconformities(strata: list, gap: float) -> list:
    """Time gaps between consecutive layers larger than `gap` - stretches of missing deposition (a hiatus)."""
    out = []
    for i in range(1, len(strata)):
        dt = strata[i]["t"] - strata[i - 1]["t"]
        if dt > gap:
            out.append({"between_depths": (i - 1, i), "gap": dt})
    return out


def _selftest() -> bool:
    ok = {}
    s = []
    deposit(s, "A", 1)
    deposit(s, "B", 2)
    deposit(s, "C", 10)
    deposit(s, "D", 11)
    ok["the oldest layer sits at the bottom (depth 0)"] = (read_at_depth(s, 0)["item"] == "A")
    ok["the youngest layer is on top"] = (read_at_depth(s, 3)["item"] == "D")
    ok["ages increase with depth upward"] = (layer_ages(s) == [1, 2, 10, 11])
    u = unconformities(s, gap=5)
    ok["a large time gap is flagged as an unconformity"] = (len(u) == 1 and u[0]["between_depths"] == (1, 2))
    ok["the unconformity records the gap size (8)"] = (u[0]["gap"] == 8)
    # depositing beneath an existing layer (time going backward) is rejected
    bad = False
    try:
        deposit(s, "X", 5)
    except ValueError:
        bad = True
    ok["cannot deposit beneath existing layers (no backward time)"] = bad
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("sediment is a library: from sediment import deposit, read_at_depth, unconformities, layer_ages")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
