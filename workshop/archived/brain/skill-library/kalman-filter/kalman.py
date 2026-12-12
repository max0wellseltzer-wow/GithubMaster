"""kalman - optimal recursive estimation of a hidden value (or level+trend) from noisy measurements (backs kalman-filter).

The Kalman filter keeps a running best estimate of a hidden state and its uncertainty, and blends each new
noisy measurement in by the Kalman gain: trust the measurement more when your estimate is uncertain, less when
the measurement is noisy. Two models are provided:
  * local level  - the hidden value drifts as a random walk (process noise q); measurements add noise r.
  * local trend  - hidden level AND slope; tracks a moving target with momentum (a ramp, a trending price).
Unlike a moving average it has no lag window to tune - q/r set the trade-off - and it reports its own variance.
Pure stdlib.

    from kalman import local_level, local_trend
    local_level(zs, q=1e-3, r=1.0)          # -> {estimates, variances, gains}
    local_trend(zs, q_level=1e-3, q_slope=1e-5, r=1.0)   # -> {levels, slopes}
    python kalman.py --selftest
"""
from __future__ import annotations

import sys


def local_level(zs, q: float, r: float, x0=None, p0: float = 1e6) -> dict:
    """1-D random-walk Kalman filter. q = process noise variance, r = measurement noise variance."""
    x = zs[0] if x0 is None else x0
    p = p0
    est, var, gains = [], [], []
    for z in zs:
        p = p + q                       # predict: the level may have drifted
        k = p / (p + r)                 # gain: how much to trust this measurement
        x = x + k * (z - x)             # update
        p = p * r / (p + r)             # == (1-k)*p, without the cancellation error when k is ~1
        est.append(x)
        var.append(p)
        gains.append(k)
    return {"estimates": est, "variances": var, "gains": gains}


def local_trend(zs, q_level: float, q_slope: float, r: float, p0: float = 1e6) -> dict:
    """2-state (level, slope) Kalman filter: x_t = x_{t-1} + slope; slope random-walks. Measures the level."""
    lvl, slp = zs[0], 0.0
    P = [[p0, 0.0], [0.0, p0]]
    levels, slopes = [], []
    for z in zs:
        # predict with F = [[1,1],[0,1]]
        lvl, slp = lvl + slp, slp
        P = [[P[0][0] + P[0][1] + P[1][0] + P[1][1] + q_level, P[0][1] + P[1][1]],
             [P[1][0] + P[1][1], P[1][1] + q_slope]]
        # update with H = [1, 0]
        s = P[0][0] + r
        k0, k1 = P[0][0] / s, P[1][0] / s
        y = z - lvl
        lvl, slp = lvl + k0 * y, slp + k1 * y
        P = [[P[0][0] - k0 * P[0][0], P[0][1] - k0 * P[0][1]],
             [P[1][0] - k1 * P[0][0], P[1][1] - k1 * P[0][1]]]
        levels.append(lvl)
        slopes.append(slp)
    return {"levels": levels, "slopes": slopes}


def _lcg(seed):
    s = {"v": seed & 0x7FFFFFFF}

    def g():
        s["v"] = (1103515245 * s["v"] + 12345) & 0x7FFFFFFF
        return s["v"] / 0x7FFFFFFF - 0.5
    return lambda: sum(g() for _ in range(12))     # ~N(0,1)


def _rmse(a, b):
    return (sum((x - y) ** 2 for x, y in zip(a, b)) / len(a)) ** 0.5


def _selftest() -> bool:
    ok = {}
    n = _lcg(1)
    truth = [10.0] * 400
    zs = [t + 2.0 * n() for t in truth]
    r = local_level(zs, q=1e-4, r=4.0)
    ok["the filtered estimate beats the raw measurements (lower RMSE)"] = (_rmse(r["estimates"][50:], truth[50:]) <
                                                                           0.5 * _rmse(zs[50:], truth[50:]))
    ok["it converges near the true level (10)"] = (abs(r["estimates"][-1] - 10) < 0.6)
    ok["its uncertainty shrinks as evidence accumulates"] = (r["variances"][-1] < r["variances"][5])
    ok["the gain settles (decreasing toward steady state)"] = (r["gains"][-1] < r["gains"][1])
    # with q = 0 the local-level filter reduces to the running mean
    rm = local_level([1.0, 2.0, 3.0, 4.0], q=0.0, r=1.0, x0=0.0, p0=1e12)
    ok["with zero process noise it is the running mean"] = (abs(rm["estimates"][-1] - 2.5) < 1e-6)
    # a trending series: the trend filter recovers the slope
    ramp = [0.5 * i + 1.0 * n() for i in range(300)]
    t = local_trend(ramp, q_level=1e-3, q_slope=1e-6, r=1.0)
    ok["the trend filter recovers the slope (~0.5)"] = (abs(t["slopes"][-1] - 0.5) < 0.05)
    # a level filter lags a ramp; the trend filter does not
    lv = local_level(ramp, q=1e-3, r=1.0)
    ok["on a ramp, the trend model tracks better than the level model"] = (
        _rmse(t["levels"][100:], [0.5 * i for i in range(100, 300)]) <
        _rmse(lv["estimates"][100:], [0.5 * i for i in range(100, 300)]))
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
