"""diauxie - detect two-phase growth with a lag plateau in between (backs the diauxie skill).

Fascination: diauxic growth. Give bacteria glucose and lactose and they don't grow smoothly - they devour the
easy sugar, then PAUSE (a lag while they retool their enzymes), then grow again on the hard one. The growth
curve is rise - plateau - rise. Systems do this too: adoption that surges, stalls while something is retooled,
then resumes on a new driver. This finds that signature - a flat stretch flanked by two growth stretches - and
distinguishes it from a single uninterrupted rise. Pure stdlib.

    from diauxie import detect
    python diauxie.py --selftest   # 6/6; a rise-plateau-rise curve is diauxic; a monotone rise is not
"""
from __future__ import annotations

import re
import sys


def detect(series, flat_tol: float = 0.05) -> dict:
    """Label each step grow (G) / flat (F) / drop (D) relative to the series' span, then look for the diauxic
    signature G+F+G+ (growth, a lag plateau, growth again). Returns whether it's diauxic and the step pattern."""
    n = len(series)
    if n < 5:
        return {"diauxic": False, "pattern": "", "n": n}
    span = max(series) - min(series)
    thr = flat_tol * span if span else 0.0
    diffs = [series[i + 1] - series[i] for i in range(n - 1)]
    pattern = "".join("G" if d > thr else "D" if d < -thr else "F" for d in diffs)
    m = re.search(r"G+F+G+", pattern)
    return {"diauxic": bool(m), "pattern": pattern,
            "lag_span": (m.start() + pattern[m.start():].index("F"), m.end()) if m else None, "n": n}


def _selftest() -> bool:
    ok = {}
    # grow on sugar 1, plateau (retooling), grow on sugar 2
    diauxic = [1, 2, 4, 8, 8, 8, 8, 10, 13, 17]
    r = detect(diauxic)
    ok["a rise-plateau-rise curve is diauxic"] = (r["diauxic"] is True)
    ok["the pattern shows the G..F..G signature"] = ("F" in r["pattern"] and r["pattern"].startswith("G"))
    # a single uninterrupted rise is NOT diauxic
    ok["a monotone rise is not diauxic"] = (detect([1, 2, 4, 8, 16, 32, 64])["diauxic"] is False)
    # a rise that only plateaus (no second growth) is not diauxic
    ok["a rise then plateau (no second rise) is not diauxic"] = (detect([1, 2, 4, 8, 8, 8, 8])["diauxic"] is False)
    # it reports where the lag sits
    ok["the lag plateau is located"] = (r["lag_span"] is not None and r["lag_span"][0] >= 3)
    ok["too-short series is reported, not guessed"] = (detect([1, 2, 3])["diauxic"] is False)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  pattern={r['pattern']} lag={r['lag_span']}")
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("diauxie is a library: from diauxie import detect")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
