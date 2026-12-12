"""hac-forward: Newey-West (HAC) t and p on a forward record's CONTINUOUS realised returns, not just hit counts.

Reads JSONL rows (or a plain file of one number per line) holding a realised return per forward step, sorts them by
time, optionally signs each return by the prediction's direction, and reports the mean, the naive t, the
Newey-West t with Bartlett weights (lag = max(auto rule floor(4(n/100)^(2/9)), horizon-1), or --lag), the two-sided
normal p, the effective sample size n*gamma0/LRV, and a verdict. NAIVE-ONLY marks a record whose naive t clears the
bar while the HAC t does not - the autocorrelation was carrying it.
Read-only. Exit 0 report, 2 refused (n < --min-n, duplicate time, non-finite value, bad input).
"""
import argparse
import json
import math
import random
import sys
import tempfile
from pathlib import Path


class Refused(ValueError):
    pass


def auto_lag(n):
    return int(math.floor(4 * (n / 100.0) ** (2.0 / 9.0)))


def autocov(x, m, k):
    n = len(x)
    return sum((x[t] - m) * (x[t - k] - m) for t in range(k, n)) / n


def nw_lrv(x, lag):
    """Bartlett-weighted long-run variance of x (the variance of sqrt(n)*mean)."""
    m = sum(x) / len(x)
    v = autocov(x, m, 0)
    for k in range(1, lag + 1):
        v += 2.0 * (1.0 - k / (lag + 1.0)) * autocov(x, m, k)
    return v


def hac(x, lag=None, horizon=1, bar=2.0, min_n=10):
    n = len(x)
    if n < min_n:
        raise Refused(f"n = {n} < {min_n}; a HAC t on so few points is not a statistic")
    if any(not math.isfinite(v) for v in x):
        raise Refused("non-finite return in the record")
    L = lag if lag is not None else max(auto_lag(n), horizon - 1)
    L = min(L, n - 1)
    m = sum(x) / n
    g0 = autocov(x, m, 0)
    lrv = nw_lrv(x, L)
    if lrv <= 0 or g0 <= 0:
        raise Refused("zero or negative long-run variance (constant series?)")
    sd = math.sqrt(sum((v - m) ** 2 for v in x) / (n - 1))
    t_naive = m / (sd / math.sqrt(n))
    t_hac = m / math.sqrt(lrv / n)
    p = math.erfc(abs(t_hac) / math.sqrt(2.0))
    if abs(t_hac) >= bar:
        verdict = "EDGE+" if t_hac > 0 else "EDGE-"
    elif abs(t_naive) >= bar:
        verdict = "NAIVE-ONLY"
    else:
        verdict = "NO EDGE"
    return {"n": n, "lag": L, "mean": m, "t_naive": t_naive, "t_hac": t_hac, "p_hac": p,
            "se_ratio": math.sqrt(lrv / n) / (sd / math.sqrt(n)), "n_eff": n * g0 / lrv, "bar": bar,
            "verdict": verdict}


def _tkey(v):
    try:
        return (0, float(v), "")
    except (TypeError, ValueError):
        return (1, 0.0, str(v))


def load(path, field=None, time_field="asof", sign_field=None, signal=None, kind=None):
    text = Path(path).read_text(encoding="utf-8")
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    if field is None:
        return [float(l) for l in lines]
    rows = []
    for l in lines:
        r = json.loads(l)
        if kind and r.get("kind") != kind:
            continue
        if signal and str(r.get("signal")) != signal:
            continue
        if r.get(field) is None:
            continue
        v = float(r[field])
        if sign_field:
            s = float(r[sign_field])
            v = v * (1 if s > 0 else -1 if s < 0 else 0)
        rows.append((r.get(time_field), v))
    times = [t for t, _ in rows]
    if len(set(map(repr, times))) != len(times):
        raise Refused("duplicate time in the record - one step logged twice?")
    rows.sort(key=lambda tv: _tkey(tv[0]))
    return [v for _, v in rows]


def render(r):
    return "\n".join([
        f"hac-forward: {r['verdict']}  (bar |t| >= {r['bar']})",
        f"  n {r['n']}  mean {r['mean']:.6g}  lag {r['lag']}",
        f"  t naive {r['t_naive']:.3f}   t HAC {r['t_hac']:.3f}   p(HAC, two-sided) {r['p_hac']:.4g}",
        f"  HAC se / naive se {r['se_ratio']:.2f}   effective n {r['n_eff']:.1f}"])


def _selftest():
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    x = [1.0, 2.0, 3.0, 4.0, 5.0]
    m = 3.0
    g1 = ((2 - m) * (1 - m) + (3 - m) * (2 - m) + (4 - m) * (3 - m) + (5 - m) * (4 - m)) / 5
    check("lag-1 Bartlett LRV matches hand formula", abs(nw_lrv(x, 1) - (2.0 + 2 * 0.5 * g1)) < 1e-12)
    check("lag 0 LRV is the 1/n variance", abs(nw_lrv(x, 0) - 2.0) < 1e-12)
    check("auto lag rule n=100 -> 4, n=1000 -> 6", auto_lag(100) == 4 and auto_lag(1000) == 6)
    rng = random.Random(7)
    e = [rng.gauss(0, 1) for _ in range(600)]
    over = [sum(e[i:i + 20]) / 20 + 0.03 for i in range(len(e) - 20)]   # overlapping 20-step returns
    r = hac(over, horizon=20)
    check("overlapping returns -> lag >= horizon-1 and HAC se > 2x naive", r["lag"] >= 19 and r["se_ratio"] > 2)
    check("overlapping drift: naive passes, HAC does not -> NAIVE-ONLY", r["verdict"] == "NAIVE-ONLY")
    iid = [rng.gauss(0.5, 1) for _ in range(400)]
    r = hac(iid)
    check("iid strong drift -> EDGE+ and se ratio near 1", r["verdict"] == "EDGE+" and 0.8 < r["se_ratio"] < 1.2)
    check("negated -> EDGE-", hac([-v for v in iid])["verdict"] == "EDGE-")
    try:
        hac([0.1] * 5)
        check("n < min_n refused", False)
    except Refused:
        check("n < min_n refused", True)
    try:
        hac([0.1] * 20)
        check("constant series refused", False)
    except Refused:
        check("constant series refused", True)
    d = Path(tempfile.mkdtemp())
    rows = [{"kind": "score", "asof": 20 - i, "ret": 0.01 * ((i % 3) - 1) + 0.002, "value": (-1 if i % 2 else 1)}
            for i in range(20)]
    (d / "f.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    got = load(d / "f.jsonl", field="ret", time_field="asof")
    want = [r["ret"] for r in sorted(rows, key=lambda r: r["asof"])]
    check("rows sorted by time before the HAC walk", got == want)
    signed = load(d / "f.jsonl", field="ret", time_field="asof", sign_field="value")
    want_s = [r["ret"] * r["value"] for r in sorted(rows, key=lambda r: r["asof"])]
    check("--sign-field multiplies by prediction direction", all(abs(a - b) < 1e-15 for a, b in zip(signed, want_s)))
    (d / "dup.jsonl").write_text("\n".join(json.dumps(r) for r in rows + [rows[0]]), encoding="utf-8")
    try:
        load(d / "dup.jsonl", field="ret")
        check("duplicate time refused", False)
    except Refused:
        check("duplicate time refused", True)
    print("SELFTEST OK" if ok else "SELFTEST FAILED")
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("record", nargs="?", help="JSONL forward record, or one return per line if --field is omitted")
    ap.add_argument("--field", help="JSON field holding the realised return")
    ap.add_argument("--time-field", default="asof")
    ap.add_argument("--sign-field", help="multiply each return by the sign of this field (direction trades)")
    ap.add_argument("--signal")
    ap.add_argument("--kind")
    ap.add_argument("--lag", type=int)
    ap.add_argument("--horizon", type=int, default=1, help="return horizon in steps; overlapping -> lag >= h-1")
    ap.add_argument("--bar", type=float, default=2.0)
    ap.add_argument("--min-n", type=int, default=10)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if not a.record:
        ap.error("record is required")
    try:
        x = load(a.record, a.field, a.time_field, a.sign_field, a.signal, a.kind)
        r = hac(x, a.lag, a.horizon, a.bar, a.min_n)
    except (Refused, OSError, ValueError) as e:
        print(f"REFUSED: {e}")
        return 2
    print(json.dumps(r, indent=1) if a.json else render(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
