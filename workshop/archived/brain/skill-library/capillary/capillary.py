"""capillary - distribute a scarce resource fairly, giving the smallest needs in full first (backs capillary).

Fascination: capillary action. Water climbs higher in a NARROWER tube - the thinner the channel, the stronger
the pull. As an allocator that inverts to a fair principle: satisfy the small, strong-pull demands completely,
then share what remains equally among the larger ones, never over-filling anyone past their demand and never
spending more than the supply. This is max-min fair allocation (progressive water-filling) - the honest way to
split a limited budget across competing needs. Pure stdlib.

    from capillary import allocate
    python capillary.py --selftest   # 6/6; supply 10 over demands [2,5,20] -> [2,4,4], total conserved
"""
from __future__ import annotations

import sys


def allocate(supply: float, demands) -> dict:
    """Max-min fair allocation of `supply` across `demands`. Fully meets the smallest demands first, then
    splits the remainder equally among the rest, capped at each one's demand. Never exceeds supply or any
    demand. Returns the per-demand allocation, what was used, leftover, and who was fully met."""
    n = len(demands)
    alloc = [0.0] * n
    remaining = float(supply)
    unmet = list(range(n))
    while unmet and remaining > 1e-12:
        share = remaining / len(unmet)
        progressed = False
        for i in list(unmet):
            need = demands[i] - alloc[i]
            if need <= share + 1e-12:
                alloc[i] += need
                remaining -= need
                unmet.remove(i)
                progressed = True
        if not progressed:                      # everyone left wants more than an equal share -> split evenly
            for i in unmet:
                alloc[i] += share
            remaining = 0.0
            break
    return {"allocation": alloc, "used": round(sum(alloc), 6),
            "leftover": round(supply - sum(alloc), 6),
            "fully_met": [i for i in range(n) if alloc[i] >= demands[i] - 1e-9]}


def _selftest() -> bool:
    ok = {}
    r = allocate(10, [2, 5, 20])
    ok["small demand met, big ones rationed equally ([2,4,4])"] = (r["allocation"] == [2.0, 4.0, 4.0])
    ok["supply is conserved (used == supply)"] = (abs(r["used"] - 10) < 1e-9)
    ok["no one is over-filled past their demand"] = all(r["allocation"][i] <= [2, 5, 20][i] + 1e-9 for i in range(3))
    # abundant supply: everyone met, leftover reported
    r2 = allocate(100, [2, 5, 20])
    ok["abundant supply meets all, reports leftover"] = (r2["allocation"] == [2.0, 5.0, 20.0] and abs(r2["leftover"] - 73) < 1e-9)
    # very scarce: everyone gets an equal thin share
    r3 = allocate(3, [2, 5, 20])
    ok["scarce supply splits thin and equal when none can be fully met"] = (r3["allocation"] == [1.0, 1.0, 1.0])
    ok["fully_met lists who got their whole demand"] = (r["fully_met"] == [0])
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("capillary is a library: from capillary import allocate")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
