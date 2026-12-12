"""resonance - find the period a series 'rings' at (backs the resonance skill).

Fascination: resonance. Push a swing at its natural frequency and small pushes build into a large swing;
every oscillating system has a period at which energy accumulates. Time series have the same hidden periods -
a weekly cycle in traffic, a seasonal cycle in sales, a round-trip in a feedback loop. This finds the dominant
period by autocorrelation: not the trivial short-lag correlation of a smooth curve, but the first strong
PEAK after the autocorrelation completes a trough - the lag at which the pattern repeats. Pure stdlib.

    from resonance import dominant_period, autocorr
    python resonance.py --selftest   # 6/6; a period-12 wave is recovered; noise shows no rhythm
"""
from __future__ import annotations

import math
import sys


def autocorr(x, lag: int) -> float:
    n = len(x)
    m = sum(x) / n
    den = sum((v - m) ** 2 for v in x)
    if den == 0 or lag >= n:
        return 0.0
    num = sum((x[i] - m) * (x[i - lag] - m) for i in range(lag, n))
    return num / den


def dominant_period(series, max_lag: int | None = None) -> dict:
    """The lag of the first strong autocorrelation peak AFTER the series has gone anti-correlated once (so we
    find the true repeat period, not the trivial high correlation at tiny lags of a smooth curve)."""
    x = [float(v) for v in series]
    n = len(x)
    if n < 8:
        return {"period": None, "has_rhythm": False, "n": n}
    max_lag = max_lag or n // 2
    acs = [autocorr(x, lag) for lag in range(max_lag + 1)]
    first_neg = next((lag for lag in range(1, len(acs)) if acs[lag] < 0), None)
    if first_neg is None:
        return {"period": None, "strength": round(max(acs[1:], default=0), 4), "has_rhythm": False, "n": n}
    tail = acs[first_neg:]
    rel = max(range(len(tail)), key=lambda i: tail[i])
    period = first_neg + rel
    strength = tail[rel]
    return {"period": period, "strength": round(strength, 4), "has_rhythm": strength > 0.2, "n": n}


def _lcg(seed):
    s = {"v": seed & 0x7FFFFFFF}

    def g():
        s["v"] = (1103515245 * s["v"] + 12345) & 0x7FFFFFFF
        return s["v"] / 0x7FFFFFFF - 0.5
    return g


def _selftest() -> bool:
    ok = {}
    # a clean period-12 wave
    wave = [math.sin(2 * math.pi * i / 12) for i in range(240)]
    r = dominant_period(wave)
    ok["recovers a period-12 wave (11-13)"] = (r["has_rhythm"] and 11 <= r["period"] <= 13)
    ok["reports strong rhythm strength"] = (r["strength"] > 0.5)
    # a period-7 wave with noise
    g = _lcg(1)
    wk = [math.sin(2 * math.pi * i / 7) + 0.3 * g() for i in range(210)]
    r7 = dominant_period(wk)
    ok["recovers a noisy period-7 wave (6-8)"] = (6 <= r7["period"] <= 8)
    # pure noise: no rhythm
    noise = [g() for _ in range(200)]
    rn = dominant_period(noise)
    ok["pure noise shows no rhythm"] = (rn["has_rhythm"] is False)
    ok["autocorr at lag 0 is 1.0"] = (abs(autocorr(wave, 0) - 1.0) < 1e-9)
    ok["too-short series is reported, not guessed"] = (dominant_period([1, 2, 3])["period"] is None)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  wave period={r['period']} (strength {r['strength']}); noisy-7 period={r7['period']}")
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("resonance is a library: from resonance import dominant_period, autocorr")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
