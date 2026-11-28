"""options_bs - Black-Scholes(-Merton) prices, greeks and implied volatility (backs the options-iv skill).

European options on a spot S with continuous dividend/carry yield q (q = r gives futures-style Black-76 pricing).
  price(kind, S, K, T, r, sigma, q=0)      kind 'call' or 'put'; T in years
  greeks(kind, S, K, T, r, sigma, q=0)     delta, gamma, vega (per 1.00 vol), theta (per year), rho
  implied_vol(kind, price, S, K, T, r, q=0)  safeguarded Newton with bisection fallback; raises on prices outside
                                           the no-arbitrage bounds instead of returning a nonsense vol
  parity_gap(call, put, S, K, T, r, q=0)   C - P - (S e^-qT - K e^-rT); far from 0 means stale or bad quotes

    from options_bs import price, greeks, implied_vol
    python options_bs.py --selftest
"""
from __future__ import annotations

import math
import sys


def _N(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def _n(x):
    return math.exp(-0.5 * x * x) / math.sqrt(2 * math.pi)


def _check(kind, S, K, T, sigma=None):
    if kind not in ("call", "put"):
        raise ValueError("kind must be 'call' or 'put'")
    if S <= 0 or K <= 0 or T < 0:
        raise ValueError("need S > 0, K > 0, T >= 0")
    if sigma is not None and sigma < 0:
        raise ValueError("sigma must be >= 0")


def _d12(S, K, T, r, sigma, q):
    v = sigma * math.sqrt(T)
    d1 = (math.log(S / K) + (r - q + 0.5 * sigma * sigma) * T) / v
    return d1, d1 - v


def price(kind, S, K, T, r, sigma, q=0.0):
    _check(kind, S, K, T, sigma)
    fs, fk = S * math.exp(-q * T), K * math.exp(-r * T)
    if T == 0 or sigma == 0:
        return max(fs - fk, 0.0) if kind == "call" else max(fk - fs, 0.0)
    d1, d2 = _d12(S, K, T, r, sigma, q)
    if kind == "call":
        return fs * _N(d1) - fk * _N(d2)
    return fk * _N(-d2) - fs * _N(-d1)


def greeks(kind, S, K, T, r, sigma, q=0.0):
    _check(kind, S, K, T, sigma)
    if T == 0 or sigma == 0:
        raise ValueError("greeks need T > 0 and sigma > 0")
    d1, d2 = _d12(S, K, T, r, sigma, q)
    eq, er, sq = math.exp(-q * T), math.exp(-r * T), math.sqrt(T)
    gamma = eq * _n(d1) / (S * sigma * sq)
    vega = S * eq * _n(d1) * sq
    common = -S * eq * _n(d1) * sigma / (2 * sq)
    if kind == "call":
        delta = eq * _N(d1)
        theta = common - r * K * er * _N(d2) + q * S * eq * _N(d1)
        rho = K * T * er * _N(d2)
    else:
        delta = -eq * _N(-d1)
        theta = common + r * K * er * _N(-d2) - q * S * eq * _N(-d1)
        rho = -K * T * er * _N(-d2)
    return {"delta": delta, "gamma": gamma, "vega": vega, "theta": theta, "rho": rho}


def implied_vol(kind, target, S, K, T, r, q=0.0, tol=1e-10, max_iter=200):
    _check(kind, S, K, T)
    if T <= 0:
        raise ValueError("implied vol needs T > 0")
    fs, fk = S * math.exp(-q * T), K * math.exp(-r * T)
    lo_b = max(fs - fk, 0.0) if kind == "call" else max(fk - fs, 0.0)
    hi_b = fs if kind == "call" else fk
    if not (lo_b < target < hi_b):
        raise ValueError(f"price {target:.6g} is outside the no-arbitrage range ({lo_b:.6g}, {hi_b:.6g}) - no implied vol")
    lo, hi, s = 1e-6, 10.0, 0.3
    for _ in range(max_iter):
        diff = price(kind, S, K, T, r, s, q) - target
        if abs(diff) < tol:
            return s
        if diff > 0:
            hi = s
        else:
            lo = s
        v = S * math.exp(-q * T) * _n(_d12(S, K, T, r, s, q)[0]) * math.sqrt(T)
        nxt = s - diff / v if v > 1e-12 else None
        s = nxt if nxt is not None and lo < nxt < hi else 0.5 * (lo + hi)   # fall back to bisection
    return s


def parity_gap(call, put, S, K, T, r, q=0.0):
    return call - put - (S * math.exp(-q * T) - K * math.exp(-r * T))


def _selftest() -> bool:
    ok = {}
    c, p = price("call", 100, 100, 1, 0.05, 0.2), price("put", 100, 100, 1, 0.05, 0.2)
    ok["textbook value: call 10.4506, put 5.5735 (S=K=100, T=1, r=5%, vol 20%)"] = abs(c - 10.4506) < 1e-4 and abs(p - 5.5735) < 1e-4
    worst = 0.0
    for S in (60, 90, 100, 110, 160):
        for T in (0.05, 0.5, 2):
            for q in (0, 0.03):
                worst = max(worst, abs(parity_gap(price("call", S, 100, T, 0.04, 0.3, q), price("put", S, 100, T, 0.04, 0.3, q), S, 100, T, 0.04, q)))
    ok["put-call parity holds across a grid (< 1e-10)"] = worst < 1e-10
    err, n = 0.0, 0
    for kind in ("call", "put"):
        for K in (50, 80, 100, 125, 200):
            for T in (0.1, 1.0):
                for vol in (0.05, 0.2, 0.6, 1.5):
                    px = price(kind, 100, K, T, 0.03, vol, 0.01)
                    g = greeks(kind, 100, K, T, 0.03, vol, 0.01)
                    if g["vega"] < 1e-4 or px < 1e-8:
                        continue                                 # no information about vol in the price
                    err = max(err, abs(implied_vol(kind, px, 100, K, T, 0.03, 0.01) - vol))
                    n += 1
    ok[f"implied vol round-trips the input vol (< 1e-6, {n} cases)"] = err < 1e-6 and n > 50
    h, gerr = 1e-4, 0.0
    for kind in ("call", "put"):
        g = greeks(kind, 105, 100, 0.7, 0.04, 0.25, 0.02)
        f = lambda **kw: price(kind, **{"S": 105, "K": 100, "T": 0.7, "r": 0.04, "sigma": 0.25, "q": 0.02, **kw})
        fd = {"delta": (f(S=105 + h) - f(S=105 - h)) / (2 * h),
              "gamma": (f(S=105 + h) - 2 * f() + f(S=105 - h)) / (h * h),
              "vega": (f(sigma=0.25 + h) - f(sigma=0.25 - h)) / (2 * h),
              "theta": -(f(T=0.7 + h) - f(T=0.7 - h)) / (2 * h),
              "rho": (f(r=0.04 + h) - f(r=0.04 - h)) / (2 * h)}
        gerr = max(gerr, max(abs(g[k] - fd[k]) / max(1.0, abs(fd[k])) for k in fd))
    ok["greeks match finite differences (rel < 1e-4)"] = gerr < 1e-4
    ok["expiry and zero vol give intrinsic value"] = (price("call", 110, 100, 0, 0.05, 0.3) == 10 and
                                                     price("put", 90, 100, 1, 0.0, 0.0) == 10)
    try:
        implied_vol("call", 3.0, 110, 100, 0.5, 0.0)                # below intrinsic 10: arbitrage
        ok["planted bad input (price below intrinsic) is rejected"] = False
    except ValueError:
        ok["planted bad input (price below intrinsic) is rejected"] = True
    try:
        implied_vol("call", 101.0, 100, 100, 1, 0.0)                 # a call can't cost more than the stock
        ok["planted bad input (call above spot) is rejected"] = False
    except ValueError:
        ok["planted bad input (call above spot) is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  call {c:.4f} put {p:.4f}; parity worst {worst:.1e}; IV round-trip worst {err:.1e} over {n} cases; "
          f"greek vs finite-diff worst rel {gerr:.1e}")
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
