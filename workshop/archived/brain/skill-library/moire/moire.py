"""moire - overlay two near-periodic patterns to reveal the slow hidden beat (backs the moire skill).

Fascination: moire / interference. Lay two slightly different gratings over each other and a large, slow new
pattern appears that is in NEITHER grating - the beat. Two cycles close in frequency produce exactly this: a
slow envelope at the DIFFERENCE frequency, and a much longer alignment period when their peaks finally
coincide. It explains aliasing (sampling a fast signal slightly off its rate makes a slow phantom), and it
answers 'how often do these two cycles drift into and out of phase?'. Pure stdlib.

    from moire import beat, beat_from_periods, alignment_period
    python moire.py --selftest   # 6/6; 10 vs 11 Hz beats at 1 Hz; periods 7 and 8 realign every 56
"""
from __future__ import annotations

import math
import sys
from math import gcd


def beat(f1: float, f2: float) -> dict:
    """The beat of two frequencies: its frequency is |f1 - f2| and its period 1/|f1 - f2| (infinite if equal)."""
    bf = abs(f1 - f2)
    return {"beat_freq": bf, "beat_period": (1.0 / bf if bf else math.inf)}


def beat_from_periods(p1: float, p2: float) -> dict:
    """The slow envelope period for two cyclic processes of periods p1, p2: p1*p2/|p1-p2| (how long until the
    phase relationship repeats). Infinite if the periods are identical (they never drift apart)."""
    if p1 == p2:
        return {"beat_period": math.inf, "aligned": True}
    return {"beat_period": p1 * p2 / abs(p1 - p2)}


def alignment_period(p1: int, p2: int) -> int:
    """For integer periods, when peaks EXACTLY coincide again: the least common multiple."""
    a, b = int(p1), int(p2)
    return a * b // gcd(a, b)


def _selftest() -> bool:
    ok = {}
    b = beat(10, 11)
    ok["10 vs 11 Hz beats at 1 Hz, period 1"] = (abs(b["beat_freq"] - 1) < 1e-9 and abs(b["beat_period"] - 1) < 1e-9)
    ok["equal frequencies never beat (infinite period)"] = (beat(10, 10)["beat_period"] == math.inf)
    ok["close periods 100 & 101 drift over ~10100"] = (abs(beat_from_periods(100, 101)["beat_period"] - 10100) < 1e-6)
    ok["integer periods 4 & 6 realign every 12 (lcm)"] = (alignment_period(4, 6) == 12)
    ok["integer periods 7 & 8 realign every 56"] = (alignment_period(7, 8) == 56)
    # aliasing: sampling a 10 Hz signal at 10.5 Hz produces a slow 0.5 Hz phantom
    ok["aliasing: 10 Hz sampled at 10.5 Hz -> 0.5 Hz phantom"] = (abs(beat(10, 10.5)["beat_freq"] - 0.5) < 1e-9)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("moire is a library: from moire import beat, beat_from_periods, alignment_period")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
