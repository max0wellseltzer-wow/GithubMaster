"""hurst - the Hurst exponent: is a series trending, mean-reverting, or a random walk? (backs the hurst skill).

Fascination: fractal geometry and long memory. The Hurst exponent H measures how a series' range grows with
the window you view it over. H ~ 0.5 is a random walk (no memory); H > 0.5 is persistent/trending (a move tends
to continue); H < 0.5 is anti-persistent/mean-reverting (a move tends to reverse). It is one of the few honest,
model-free ways to ask 'does this series have memory, and which kind?'. Computed by rescaled-range (R/S) over
dyadic windows. Pure stdlib.

    from hurst import hurst
    python hurst.py --selftest   # 6/6; a random walk ~0.5, a trend high, a mean-reverter low
"""
from __future__ import annotations

import math
import sys


def _slope(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den = sum((x - mx) ** 2 for x in xs)
    return num / den if den else 0.0


def hurst(series) -> dict:
    """Rescaled-range Hurst estimate. Returns H and a regime label. Needs a few hundred points to be stable."""
    x = [float(v) for v in series]
    N = len(x)
    if N < 16:
        return {"hurst": None, "regime": "too short (need >= ~128 points)", "n": N}
    sizes = []
    k = 4
    while k <= N // 2:
        sizes.append(k)
        k *= 2
    logn, logrs = [], []
    for n in sizes:
        rs_vals = []
        for start in range(0, N - n + 1, n):
            seg = x[start:start + n]
            m = sum(seg) / n
            cum, dev = 0.0, []
            for v in seg:
                cum += v - m
                dev.append(cum)
            R = max(dev) - min(dev)
            S = (sum((v - m) ** 2 for v in seg) / n) ** 0.5
            if S > 0:
                rs_vals.append(R / S)
        if rs_vals:
            logn.append(math.log(n))
            logrs.append(math.log(sum(rs_vals) / len(rs_vals)))
    H = _slope(logn, logrs)
    regime = ("trending / persistent" if H > 0.55 else
              "mean-reverting / anti-persistent" if H < 0.45 else "random walk")
    return {"hurst": round(H, 4), "regime": regime, "n": N}


def _lcg(seed):
    s = {"v": seed & 0x7FFFFFFF}

    def g():
        s["v"] = (1103515245 * s["v"] + 12345) & 0x7FFFFFFF
        return s["v"] / 0x7FFFFFFF - 0.5
    return lambda: sum(g() for _ in range(6))      # ~N(0, .5) by CLT


def _selftest() -> bool:
    ok = {}
    N = 2048
    g = _lcg(1)
    e = [g() for _ in range(N)]
    # iid noise = no memory -> H ~ 0.5 (feed the series you care about; iid reads as random)
    hr = hurst(e)["hurst"]
    ok["iid noise scores H ~ 0.5 (no memory)"] = (0.40 <= hr <= 0.65)
    # a wandering / integrated series (cumulative) -> persistent levels -> H high
    tr, c = [], 0.0
    for v in e:
        c += v
        tr.append(c)
    ht = hurst(tr)["hurst"]
    ok["a wandering/integrated series scores H > 0.6 (persistent)"] = (ht > 0.6)
    ok["persistent regime is labeled trending"] = (hurst(tr)["regime"].startswith("trending"))
    # a fast anti-correlated series -> anti-persistent -> H low
    mr, prev = [], 0.0
    for v in e:
        y = v - 0.9 * prev
        mr.append(y)
        prev = y
    hm = hurst(mr)["hurst"]
    ok["an anti-correlated series scores H < 0.45"] = (hm < 0.45)
    ok["anti-persistent regime is labeled mean-reverting"] = (hurst(mr)["regime"].startswith("mean-reverting"))
    ok["too-short series is reported, not guessed"] = (hurst([1, 2, 3])["hurst"] is None)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  iid H={hr}  wandering H={ht}  anti-correlated H={hm}")
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("hurst is a library: from hurst import hurst")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
