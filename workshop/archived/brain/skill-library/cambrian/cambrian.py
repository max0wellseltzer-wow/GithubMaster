"""cambrian - detect a sudden burst of diversification after a long quiet stretch (backs the cambrian skill).

Fascination: the Cambrian explosion. For billions of years life stayed simple, then in a geological blink the
major body plans all appeared - a sudden radiation of new TYPES, not just more of the old. Systems do this:
error types, product categories, feature variants, dependencies can trickle in for ages and then explode. Given
the running count of DISTINCT types over time, this finds the burst - the step where the arrival rate of new
types spikes far above its baseline - versus steady, undramatic accumulation. Pure stdlib.

    from cambrian import detect_radiation
    python cambrian.py --selftest   # 6/6; a flat-then-explosion series flags the burst; a steady trickle does not
"""
from __future__ import annotations

import sys


def detect_radiation(distinct_counts, z: float = 2.0) -> dict:
    """distinct_counts: the cumulative number of distinct types seen at each time step. Finds steps where the
    number of NEW types that step is more than `z` sds above the average arrival rate - a diversification burst.
    Returns whether a burst occurred, which steps, and the peak."""
    n = len(distinct_counts)
    if n < 3:
        return {"burst": False, "n": n}
    new = [distinct_counts[i] - distinct_counts[i - 1] for i in range(1, n)]
    mean = sum(new) / len(new)
    sd = (sum((x - mean) ** 2 for x in new) / len(new)) ** 0.5 or 1e-9
    bursts = [i + 1 for i, x in enumerate(new) if (x - mean) / sd > z]
    peak = max(range(len(new)), key=lambda i: new[i])
    return {"burst": bool(bursts), "burst_steps": bursts, "peak_step": peak + 1,
            "peak_new": new[peak], "mean_arrival": round(mean, 3)}


def _selftest() -> bool:
    ok = {}
    # a long trickle (one new type per step) then an explosion of 25 at step 5
    explosion = [1, 2, 3, 4, 5, 30, 31, 32]
    r = detect_radiation(explosion)
    ok["detects the diversification burst"] = (r["burst"] is True)
    ok["locates the burst at the explosion step (5)"] = (5 in r["burst_steps"] and r["peak_step"] == 5)
    ok["reports the size of the peak (25 new types)"] = (r["peak_new"] == 25)
    # steady accumulation is NOT a burst
    steady = [1, 2, 3, 4, 5, 6, 7, 8]
    ok["a steady trickle is not a burst"] = (detect_radiation(steady)["burst"] is False)
    # no new types at all -> no burst
    ok["a frozen count shows no burst"] = (detect_radiation([5, 5, 5, 5])["burst"] is False)
    ok["too-short series is reported, not guessed"] = (detect_radiation([1, 2])["burst"] is False)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("cambrian is a library: from cambrian import detect_radiation")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
