"""warmup-sufficiency: how many bars does a long-memory indicator need before its last value stops depending on
where the history starts? Measured the way tv-screener's history-stability check measures it (screen.py
_stability): run the indicator on the newest N bars and on the newest half of those N bars, compare the value on
the last bar, relative difference |a - b| / max(|a|, |b|), against stability_tolerance (1e-4 by default).

    python warmup.py adx BARS.csv [BARS2.csv ...] [--length 14] [--smooth 14] [--tol 1e-4]
                     [--bars 100:400:10] [--config-bars 300]
    python warmup.py rsi|ema|atr BARS.csv ... [--length 14]
    python warmup.py --selftest

BARS.csv needs a header with high, low, close columns (timestamp/open/volume optional), oldest row first.
Prints per file the relative difference at each N, the smallest N under the tolerance, the smallest N from which
EVERY larger N tested stays under it (STABLE_FROM: use this one), and with --config-bars whether a planned bars
setting passes (OK / OK_NO_VALUE, the screener's status when only the value is unstable). Pure stdlib, read-only.
Indicators follow Pine v6 semantics: ta.rma seeded by an SMA of its first `length` defined values, ta.tr na on the
first bar, ta.change na on the first bar (DM = 0 there), division by zero gives na.
"""
from __future__ import annotations

import csv
import math
import re
import sys
from pathlib import Path

NA = float("nan")


def rma(xs: list[float], n: int) -> list[float]:
    out, prev, win = [], NA, []
    for x in xs:
        if math.isnan(prev):
            win = (win + [x])[-n:]
            if len(win) == n and not any(math.isnan(v) for v in win):
                prev = sum(win) / n
            out.append(prev)
        else:
            prev = prev if math.isnan(x) else (x + (n - 1) * prev) / n
            out.append(prev)
    return out


def ema(xs: list[float], n: int) -> list[float]:
    a, out, prev, win = 2 / (n + 1), [], NA, []
    for x in xs:
        if math.isnan(prev):
            win = (win + [x])[-n:]
            if len(win) == n and not any(math.isnan(v) for v in win):
                prev = sum(win) / n
        else:
            prev = a * x + (1 - a) * prev
        out.append(prev)
    return out


def true_range(h, l, c, handle_na: bool) -> list[float]:
    out = []
    for i in range(len(c)):
        if i == 0:
            out.append(h[0] - l[0] if handle_na else NA)
        else:
            out.append(max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1])))
    return out


def div(a: float, b: float) -> float:
    return NA if math.isnan(a) or math.isnan(b) or b == 0 else a / b


def adx(rows: list[dict], length: int = 14, smooth: int = 14) -> list[float]:
    h = [r["high"] for r in rows]
    lo = [r["low"] for r in rows]
    c = [r["close"] for r in rows]
    pdm, mdm = [0.0], [0.0]
    for i in range(1, len(rows)):
        up, down = h[i] - h[i - 1], -(lo[i] - lo[i - 1])
        pdm.append(up if up > down and up > 0 else 0.0)
        mdm.append(down if down > up and down > 0 else 0.0)
    tr = rma(true_range(h, lo, c, False), length)
    pdi = [100 * div(a, b) for a, b in zip(rma(pdm, length), tr)]
    mdi = [100 * div(a, b) for a, b in zip(rma(mdm, length), tr)]
    dx = [100 * div(abs(p - m), p + m) for p, m in zip(pdi, mdi)]
    return rma(dx, smooth)


def rsi(rows: list[dict], length: int = 14, smooth: int = 0) -> list[float]:
    c = [r["close"] for r in rows]
    ch = [NA] + [c[i] - c[i - 1] for i in range(1, len(c))]
    up = rma([NA if math.isnan(x) else max(x, 0.0) for x in ch], length)
    dn = rma([NA if math.isnan(x) else max(-x, 0.0) for x in ch], length)
    out = []
    for u, d in zip(up, dn):
        if math.isnan(u) or math.isnan(d):
            out.append(NA)
        else:
            out.append(100.0 if d == 0 else 0.0 if u == 0 else 100 - 100 / (1 + u / d))
    return out


def ema_ind(rows, length=14, smooth=0):
    return ema([r["close"] for r in rows], length)


def atr(rows, length=14, smooth=0):
    return rma(true_range([r["high"] for r in rows], [r["low"] for r in rows], [r["close"] for r in rows], True),
               length)


INDICATORS = {"adx": adx, "rsi": rsi, "ema": ema_ind, "atr": atr}


def rel_diff(a: float, b: float) -> float:
    if math.isnan(a) or math.isnan(b):
        return math.inf if math.isnan(a) != math.isnan(b) or math.isnan(a) else 0.0
    return abs(a - b) / max(abs(a), abs(b), 1e-12)


def sweep(rows: list[dict], ind: str, bars: list[int], length: int, smooth: int) -> list[tuple[int, float]]:
    f = INDICATORS[ind]
    out = []
    for n in bars:
        if n > len(rows):
            continue
        sub = rows[-n:]
        a = f(sub, length, smooth)[-1]
        b = f(sub[n // 2:], length, smooth)[-1]
        out.append((n, rel_diff(a, b)))
    return out


def verdict(res: list[tuple[int, float]], tol: float) -> dict:
    first = next((n for n, d in res if d <= tol), None)
    stable = None
    for i in range(len(res)):
        if all(d <= tol for _, d in res[i:]):
            stable = res[i][0]
            break
    return {"first_under": first, "stable_from": stable}


def load(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        rd = csv.DictReader(f)
        cols = {k.lower().strip(): k for k in rd.fieldnames or []}
        if not {"high", "low", "close"} <= set(cols):
            raise SystemExit(f"{path}: needs high, low, close columns (has {sorted(cols)})")
        return [{k: float(r[cols[k]]) for k in ("high", "low", "close")} for r in rd]


def parse_range(s: str) -> list[int]:
    a, b, step = (int(x) for x in (s.split(":") + ["10"])[:3])
    return list(range(a, b + 1, step))


def _selftest() -> int:
    import random
    ok = {}
    rng = random.Random(7)
    px, rows = 100.0, []
    for _ in range(600):
        px *= math.exp(rng.gauss(0, 0.02))
        hi, lo = px * (1 + abs(rng.gauss(0, 0.01))), px * (1 - abs(rng.gauss(0, 0.01)))
        rows.append({"high": hi, "low": lo, "close": px})
    ok["rma seeds with the SMA of the first n values, then (x + (n-1) prev) / n"] = (
        rma([1, 2, 3, 4], 2)[1:] == [1.5, 2.25, 3.125] and math.isnan(rma([1, 2, 3, 4], 2)[0]))
    ok["ema seeds with the SMA, alpha 2/(n+1)"] = abs(ema([1, 2, 3, 4], 3)[3] - 3.0) < 1e-12
    r = rsi([{"close": float(x), "high": 0, "low": 0} for x in range(1, 40)], 14)
    ok["rsi of a rising series is 100; first 14 values are na"] = r[-1] == 100.0 and all(math.isnan(x) for x in r[:14])
    a = adx(rows, 14, 14)
    ok["adx: na until bar length+smooth-1 (27), defined after, inside 0..100"] = (
        all(math.isnan(x) for x in a[:27]) and not math.isnan(a[27]) and all(0 <= x <= 100 for x in a[27:]))
    res = sweep(rows, "adx", list(range(60, 601, 20)), 14, 14)
    ok["adx's full-vs-half difference shrinks with history (60 bars vs 600 bars)"] = res[0][1] > 100 * res[-1][1]
    v = verdict(res, 1e-4)
    ok["adx needs well over 100 bars for 1e-4 and some N <= 600 reaches it"] = (
        v["stable_from"] is not None and v["stable_from"] > 100)
    res_e = sweep(rows, "ema", list(range(40, 401, 20)), 10, 0)
    res_l = sweep(rows, "ema", list(range(40, 401, 20)), 50, 0)
    ve, vl = verdict(res_e, 1e-4), verdict(res_l, 1e-4)
    ok["a longer EMA needs more warmup than a short one (EMA50 > EMA10)"] = (
        ve["stable_from"] is not None and (vl["stable_from"] is None or vl["stable_from"] > ve["stable_from"]))
    ok["verdict: stable_from is where EVERY larger N stays under tol, not the first dip"] = verdict(
        [(10, 1e-3), (20, 1e-5), (30, 1e-3), (40, 1e-5), (50, 1e-6)], 1e-4) == {"first_under": 20, "stable_from": 40}
    ok["rel_diff: na on one side is inf, both na is inf, equal values 0"] = (
        rel_diff(NA, 1.0) == math.inf and rel_diff(NA, NA) == math.inf and rel_diff(2.0, 2.0) == 0.0)
    n = sum(ok.values())
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"SELFTEST {n}/{len(ok)} PASS")
    return 0 if n == len(ok) else 1


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 2
    if argv[0] == "--selftest":
        return _selftest()
    ind = argv[0].lower()
    if ind not in INDICATORS:
        print(f"unknown indicator {ind}; one of {sorted(INDICATORS)}")
        return 2

    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    length, smooth = int(opt("--length", 14)), int(opt("--smooth", 14))
    tol = float(opt("--tol", 1e-4))
    cfg = int(opt("--config-bars")) if opt("--config-bars") else None
    files = [Path(a) for a in argv[1:] if not a.startswith("--") and a not in {opt(x) for x in (
        "--length", "--smooth", "--tol", "--bars", "--config-bars")}]
    worst = 0
    for f in files:
        rows = load(f)
        bars = parse_range(opt("--bars", f"60:{len(rows)}:20"))
        if cfg and cfg not in bars and cfg <= len(rows):
            bars = sorted(set(bars) | {cfg})
        if len(rows) not in bars:
            bars.append(len(rows))
        res = sweep(rows, ind, bars, length, smooth)
        v = verdict(res, tol)
        name = re.sub(r"__.*", "", f.stem)
        print(f"{name} ({len(rows)} bars) {ind}({length}{', ' + str(smooth) if ind == 'adx' else ''}) tol {tol:g}")
        print("   " + "  ".join(f"{n}:{d:.1e}" for n, d in res))
        line = f"   first under tol: {v['first_under']}; STABLE_FROM {v['stable_from']}"
        if cfg:
            d = dict(res).get(cfg)
            st = "n/a (fewer bars)" if d is None else ("OK" if d <= tol else "OK_NO_VALUE (value withheld)")
            line += f"; --config-bars {cfg}: {'' if d is None else f'{d:.1e} '}{st}"
            worst |= d is not None and d > tol
        print(line)
    return 1 if worst else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
