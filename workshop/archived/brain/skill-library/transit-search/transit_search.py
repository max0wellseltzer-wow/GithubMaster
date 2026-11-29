"""transit_search - Box Least Squares (BLS) periodogram: find a small periodic box-shaped DIP hidden in noise
(backs the transit-search skill).

Method: Kovacs, Zucker & Mazeh 2002, A&A 391, 369 ("A box-fitting algorithm in the search for periodic
transits"). For each trial period P the series is folded, binned in phase, and every contiguous run of bins
(wrapping) is tried as the "in-transit" box. With y mean-centred and equal weights 1/n, for a box holding a
fraction r of the points with sum s (of weighted centred values):
    depth = mean_out - mean_in = -s / (r (1 - r))
    SR    = sqrt(s^2 / (r (1 - r)))                     (signal residue; maximised over box and period)
(formulas from memory - verify against the paper; the selftest checks depth and period recovery on planted dips.)
False alarm: the same search on shuffled copies of y (periodicity destroyed, distribution kept);
fap = (1 + #null max-SR >= observed) / (1 + shuffles).

    from transit_search import bls
    r = bls(y, t=None, pmin=2, pmax=None, shuffles=50)   # r["best"] -> period, epoch, duration, depth, sr, snr
    python transit_search.py data.csv [--pmin 2] [--pmax 60] [--shuffles 50]   # 1 col y, or 2 cols t,y
    python transit_search.py --selftest
"""
from __future__ import annotations

import csv
import math
import random
import sys


def _validate(y, t):
    y = [float(v) for v in y]
    t = list(range(len(y))) if t is None else [float(v) for v in t]
    if len(t) != len(y):
        raise ValueError("t and y have different lengths")
    if len(y) < 12:
        raise ValueError("need at least 12 points")
    if any(not math.isfinite(v) for v in y + t):
        raise ValueError("non-finite value in input (clean NaN/inf first)")
    if len(set(t)) != len(t):
        raise ValueError("duplicate timestamps")
    return y, t


def _integer_spaced(t):
    return all(abs(v - round(v)) < 1e-9 for v in t)


def period_grid(t, pmin=2.0, pmax=None, qmin=0.02, max_periods=3000):
    """Trial periods. Integer-spaced time -> every integer period (exact for weekly/monthly calendars).
    Otherwise a frequency-uniform grid fine enough that the phase drift over the whole span stays below
    qmin/2 (so a box of the shortest duration cannot be smeared out), capped at max_periods."""
    span = max(t) - min(t)
    pmax = span / 2.0 if pmax is None else float(pmax)          # at least two dips must be covered
    if pmax <= pmin:
        raise ValueError("pmax must exceed pmin (series too short for this period range?)")
    if _integer_spaced(t):
        return [float(p) for p in range(max(2, math.ceil(pmin)), int(pmax) + 1)]
    fmin, fmax = 1.0 / pmax, 1.0 / pmin
    df = qmin / (2.0 * span)
    m = min(max_periods, max(2, int((fmax - fmin) / df) + 1))
    return [1.0 / (fmin + (fmax - fmin) * i / (m - 1)) for i in range(m)][::-1]


def _scan(yc, t, periods, qmin, qmax, min_in, max_bins):
    """Best box per period. yc is centred y. Returns list of (P, sr, info) with info for the best box."""
    n = len(yc)
    t0 = min(t)
    dt = sorted(b - a for a, b in zip(sorted(t), sorted(t)[1:]))
    med_dt = dt[len(dt) // 2] or 1.0
    out = []
    for P in periods:
        nb = int(min(max_bins, max(4, round(P / med_dt))))
        sy = [0.0] * nb
        cn = [0] * nb
        for ti, yi in zip(t, yc):
            b = int(((ti - t0) % P) / P * nb)
            b = nb - 1 if b >= nb else b
            sy[b] += yi
            cn[b] += 1
        kmin = max(1, int(round(qmin * nb)))
        kmax = max(kmin, int(round(qmax * nb)))
        kmax = min(kmax, nb - 1)
        ps, pc = [0.0], [0]
        for j in range(2 * nb):                       # doubled prefix sums handle the wrap
            ps.append(ps[-1] + sy[j % nb])
            pc.append(pc[-1] + cn[j % nb])
        best = (0.0, None)
        for i in range(nb):
            for k in range(kmin, kmax + 1):
                c = pc[i + k] - pc[i]
                if c < min_in or c >= n:
                    continue
                s = (ps[i + k] - ps[i]) / n
                if s >= 0:                           # a bump, not a dip
                    continue
                r = c / n
                sr2 = s * s / (r * (1.0 - r))
                if sr2 > best[0]:
                    best = (sr2, (i, k, c, s, r, nb))
        out.append((P, math.sqrt(best[0]), best[1]))
    return out


def bls(y, t=None, pmin=2.0, pmax=None, periods=None, qmin=0.02, qmax=0.25, min_in=3, max_bins=100,
        shuffles=50, seed="transit_search"):
    """BLS periodogram + shuffled-series false-alarm probability. Dips only (a periodic BUMP is ignored)."""
    y, t = _validate(y, t)
    if not (0 < qmin <= qmax < 1):
        raise ValueError("need 0 < qmin <= qmax < 1")
    n = len(y)
    mu = sum(y) / n
    yc = [v - mu for v in y]
    periods = period_grid(t, pmin, pmax, qmin) if periods is None else [float(p) for p in periods]
    pg = _scan(yc, t, periods, qmin, qmax, min_in, max_bins)
    P, sr, info = max(pg, key=lambda r: r[1])
    best = None
    if info is not None:
        i, k, c, s, r, nb = info
        depth = -s / (r * (1.0 - r))
        t0 = min(t)
        ph = [((ti - t0) % P) / P for ti in t]
        inbox = [((p * nb) - i) % nb < k for p in ph]
        yin = [v for v, b in zip(y, inbox) if b]
        yout = [v for v, b in zip(y, inbox) if not b]
        mo = sum(yout) / len(yout)
        sd = math.sqrt(sum((v - mo) ** 2 for v in yout) / max(1, len(yout) - 1)) or 1e-300
        snr = depth / (sd * math.sqrt(1.0 / len(yin) + 1.0 / len(yout)))
        best = {"period": P, "epoch": t0 + (i + k / 2.0) / nb * P, "phase_center": ((i + k / 2.0) / nb) % 1.0,
                "duration": k / nb * P, "depth": depth, "sr": sr, "snr": snr, "n_in": len(yin),
                "n_events": len({int((ti - t0) // P) for ti, b in zip(t, inbox) if b})}
    null = []
    if shuffles and best is not None:
        rng = random.Random(seed)
        ys = yc[:]
        for _ in range(int(shuffles)):
            rng.shuffle(ys)
            null.append(max(r[1] for r in _scan(ys, t, periods, qmin, qmax, min_in, max_bins)))
    fap = (1 + sum(v >= sr for v in null)) / (1 + len(null)) if null else None
    null95 = sorted(null)[int(0.95 * (len(null) - 1))] if null else None
    if best is not None:
        aliases = [p for p, s2, _ in pg if s2 >= 0.9 * sr and p != P and
                   any(abs(p / P - m) < 0.02 for m in (0.5, 2.0, 3.0, 1 / 3))]
        best["aliases"] = aliases[:5]
    return {"best": best, "fap": fap, "null_sr95": null95, "shuffles": len(null), "n": n,
            "n_periods": len(periods), "periodogram": [(p, s2) for p, s2, _ in pg]}


def _read_csv(path):
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.reader(f):
            try:
                rows.append([float(x) for x in row if x.strip() != ""])
            except ValueError:
                continue                                   # header / text row
    if not rows:
        raise ValueError("no numeric rows")
    if len(rows[0]) >= 2:
        return [r[1] for r in rows], [r[0] for r in rows]
    return [r[0] for r in rows], None


def _selftest() -> bool:
    ok = {}
    rng = random.Random("transit_search/selftest")
    n = 364                                                   # a year of daily bars, weekly sag on weekday 3
    y = [rng.gauss(0, 1) - (1.2 if i % 7 == 3 else 0.0) for i in range(n)]
    r = bls(y, pmax=30, shuffles=30)
    b = r["best"]
    ok["planted weekly dip found at period 7, phase on weekday 3"] = (b["period"] == 7.0 and
                                                                     int(b["epoch"]) % 7 == 3)
    ok["planted depth 1.2 recovered within 25%"] = abs(b["depth"] - 1.2) < 0.3
    ok["planted dip is significant vs shuffled series (fap <= 0.05)"] = r["fap"] <= 0.05
    noise = [rng.gauss(0, 1) for _ in range(n)]
    ok["pure noise is NOT significant (fap > 0.05)"] = bls(noise, pmax=30, shuffles=30)["fap"] > 0.05
    bump = [rng.gauss(0, 1) + (1.2 if i % 7 == 3 else 0.0) for i in range(n)]
    rb = bls(bump, pmax=30, shuffles=30)
    ok["a periodic BUMP is not reported as a dip"] = rb["best"] is None or rb["best"]["period"] != 7.0 or rb["fap"] > 0.05
    t = sorted(rng.uniform(0, 300) for _ in range(400))      # irregular sampling, non-integer period
    yi = [rng.gauss(0, 0.5) - (1.0 if ((ti - 4.0) % 12.5) < 1.0 else 0.0) for ti in t]
    bi = bls(yi, t, pmin=5, pmax=30, qmin=0.05, shuffles=0)["best"]
    ok["irregular sampling: period 12.5 recovered within 1%"] = abs(bi["period"] - 12.5) < 0.125
    try:
        bls([1.0] * 20 + [float("nan")])
        ok["planted bad input (NaN) is rejected"] = False
    except ValueError:
        ok["planted bad input (NaN) is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    opts = {"--pmin": 2.0, "--pmax": None, "--shuffles": 50}
    i = 1
    while i < len(argv):
        if argv[i] in opts and i + 1 < len(argv):
            opts[argv[i]] = float(argv[i + 1]) if argv[i] != "--shuffles" else int(argv[i + 1])
            i += 2
        else:
            print("unknown argument " + argv[i])
            return 2
    y, t = _read_csv(argv[0])
    r = bls(y, t, pmin=opts["--pmin"], pmax=opts["--pmax"], shuffles=opts["--shuffles"])
    b = r["best"]
    if b is None:
        print("no dip-shaped box found")
        return 0
    print(f"n={r['n']} periods tried={r['n_periods']}")
    print(f"best period {b['period']:.4g}  epoch {b['epoch']:.4g}  duration {b['duration']:.3g}  "
          f"depth {b['depth']:.4g}  SR {b['sr']:.4g}  SNR {b['snr']:.2f}  events {b['n_events']}")
    if r["fap"] is not None:
        print(f"false-alarm prob (shuffled, {r['shuffles']}x) = {r['fap']:.3f}   null SR95 = {r['null_sr95']:.4g}")
    if b["aliases"]:
        print("aliases scoring >= 90% of best: " + ", ".join(f"{p:.4g}" for p in b["aliases"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
