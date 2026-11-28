"""next_extreme - project the next high and low of a roughly-periodic signal (part of the resonance skill).

Fascination: a tide table. Knowing the rhythm of the tides lets you predict the next high and low water before
they arrive - not by modeling the ocean, just from the period and the last peak. Any roughly-periodic series
allows the same forecast: find the peaks, measure their spacing, and project the next crest and trough. This
detects the peaks, estimates the period from their median spacing, and projects the upcoming extremes. Pure
stdlib.

    from next_extreme import next_extremes, peaks
    python next_extreme.py --selftest   # 6/6; a period-20 wave -> period ~20, next peak projected past the data
"""
from __future__ import annotations

import math
import sys


def peaks(series) -> list:
    """Indices of local maxima."""
    return [i for i in range(1, len(series) - 1)
            if series[i] > series[i - 1] and series[i] >= series[i + 1]]


def next_extremes(series) -> dict:
    """Estimate the period from peak spacing and project the next peak and trough (as indices beyond the
    series). Returns None period if there aren't enough peaks to measure a rhythm."""
    pk = peaks(series)
    if len(pk) < 2:
        return {"period": None, "next_peak": None, "next_trough": None, "n_peaks": len(pk)}
    gaps = sorted(pk[i + 1] - pk[i] for i in range(len(pk) - 1))
    period = gaps[len(gaps) // 2]           # median spacing (robust to a missed peak)
    last = pk[-1]
    return {"period": period, "last_peak": last, "next_peak": last + period,
            "next_trough": last + period // 2, "n_peaks": len(pk)}


def _selftest() -> bool:
    ok = {}
    wave = [math.sin(2 * math.pi * i / 20) for i in range(120)]
    r = next_extremes(wave)
    ok["recovers the period (~20)"] = (18 <= r["period"] <= 22)
    ok["projects the next peak beyond the data's last peak"] = (r["next_peak"] > r["last_peak"])
    ok["the next trough sits between peaks (~half a period on)"] = (
        r["last_peak"] < r["next_trough"] < r["next_peak"])
    # evenly spaced synthetic peaks give an exact period (array extends past the last peak so it's interior)
    even = [0] * 45
    for i in (10, 20, 30, 40):
        even[i] = 5
    re = next_extremes(even)
    ok["evenly spaced peaks give period 10"] = (re["period"] == 10 and re["next_peak"] == 50)
    # a flat/no-peak series reports no rhythm
    ok["a flat series reports no period"] = (next_extremes([1, 1, 1, 1, 1])["period"] is None)
    # robust to one missed peak (median spacing)
    gappy = [0] * 61
    for i in (10, 20, 40, 50, 60):          # a peak 'missing' near 30 -> one double gap
        gappy[i] = 5
    ok["median spacing is robust to a missed peak"] = (next_extremes(gappy)["period"] == 10)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  wave period={r['period']}, last peak {r['last_peak']} -> next peak {r['next_peak']}, trough {r['next_trough']}")
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("next_extreme is a library: from next_extreme import next_extremes, peaks")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
