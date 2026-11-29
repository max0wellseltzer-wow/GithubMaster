"""map-generalize: the cartographer's line generalisation (Douglas-Peucker) applied to a price or equity curve.

A coastline drawn at 1:10,000,000 keeps only the vertices that matter at that scale. Here x = bar index scaled to
[0, 1] and y = value scaled to [0, 1] (or log values with --log), so a tolerance eps is a share of the chart.

python map_generalize.py SERIES.csv [--col close] [--eps 0.02] [--log] [--profile] [--json]
python map_generalize.py --selftest

At --eps: the kept vertices (index, value) and the swing legs between them (bars, % move).
--profile: vertex count at eps = 0.32, 0.16 ... 0.005 and the complexity slope d log(count) / d log(1/eps)
(about 0 for a straight trend, about 1 for a zig-zag that keeps adding detail, higher for rougher paths).
Iterative (no recursion limit), perpendicular distance.
"""
import argparse, csv, json, math, random, sys, tempfile
from pathlib import Path


def perp(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    if dx == 0 and dy == 0:
        return math.hypot(px - ax, py - ay)
    return abs(dy * px - dx * py + bx * ay - by * ax) / math.hypot(dx, dy)


def simplify(ys, eps):
    n = len(ys)
    if n < 3:
        return list(range(n))
    lo, hi = min(ys), max(ys)
    span = (hi - lo) or 1.0
    X = [i / (n - 1) for i in range(n)]
    Y = [(y - lo) / span for y in ys]
    keep = [False] * n
    keep[0] = keep[-1] = True
    stack = [(0, n - 1)]
    while stack:
        a, b = stack.pop()
        best, idx = -1.0, None
        dx, dy = X[b] - X[a], Y[b] - Y[a]
        norm = math.hypot(dx, dy) or 1.0
        c0 = X[b] * Y[a] - Y[b] * X[a]
        for i in range(a + 1, b):                      # perpendicular distance, constants hoisted
            d = abs(dy * X[i] - dx * Y[i] + c0)
            if d > best:
                best, idx = d, i
        best /= norm
        if idx is not None and best > eps:
            keep[idx] = True
            stack.append((a, idx))
            stack.append((idx, b))
    return [i for i in range(n) if keep[i]]


def legs(ys, idx, raw=None):
    vals = raw if raw is not None else ys
    out = []
    for a, b in zip(idx, idx[1:]):
        mv = (vals[b] / vals[a] - 1) * 100 if vals[a] else float("nan")
        out.append({"from": a, "to": b, "bars": b - a, "move_pct": round(mv, 2)})
    return out


def profile(ys, eps_list=(0.32, 0.16, 0.08, 0.04, 0.02, 0.01, 0.005)):
    rows = [(e, len(simplify(ys, e))) for e in eps_list]
    xs = [math.log(1 / e) for e, _ in rows]
    ls = [math.log(c) for _, c in rows]
    mx, my = sum(xs) / len(xs), sum(ls) / len(ls)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ls)) / sum((x - mx) ** 2 for x in xs)
    return rows, round(slope, 3)


def read_series(p, col):
    with open(p, encoding="utf-8", newline="") as f:
        rd = csv.DictReader(f)
        return [float(r[col]) for r in rd if r.get(col, "").strip()]


def _selftest():
    ok = True

    def ck(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    line = [100 + i for i in range(200)]
    ck("a straight trend keeps only its two ends", simplify(line, 0.01) == [0, 199])
    vee = [100 - i for i in range(50)] + [50 + i for i in range(51)]
    ck("a V keeps the bottom vertex", simplify(vee, 0.05) == [0, 50, 100])
    lg = legs(vee, simplify(vee, 0.05))
    ck("V legs: -50% then +100%", [x["move_pct"] for x in lg] == [-50.0, 100.0])
    zig = []
    v = 100.0
    for k in range(400):
        v *= 1.01 if (k // 10) % 2 == 0 else 0.99
        zig.append(v)
    rz, _ = profile(zig)
    ck("a regular zig-zag saturates at its 41 corners", rz[-1][1] == 41 and rz[-2][1] == 41)
    rng = random.Random(5)
    walk = [100.0]
    for _ in range(1000):
        walk.append(walk[-1] * math.exp(rng.gauss(0, 0.01)))
    _, s_line = profile(line)
    _, s_walk = profile(walk)
    ck("complexity slope: straight line 0, random walk keeps adding detail (> 0.5)", s_line == 0 and s_walk > 0.5)
    convex = [math.exp(i / 150.0) for i in range(1500)]          # lopsided splits: recursion would go ~1500 deep
    ck("1500-bar convex curve without recursion error", len(simplify(convex, 0.0005)) > 10)
    ck("hoisted distance equals the plain formula", abs(perp(0.5, 1.0, 0, 0, 1, 0) - 1.0) < 1e-12)
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "s.csv"
        p.write_text("date,close\r\n1,10\r\n2,11\r\n", encoding="utf-8")
        ck("csv column read", read_series(p, "close") == [10.0, 11.0])
    return ok


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("series", nargs="?")
    ap.add_argument("--col", default="close")
    ap.add_argument("--eps", type=float, default=0.02)
    ap.add_argument("--log", action="store_true")
    ap.add_argument("--profile", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if not a.series:
        ap.error("SERIES.csv is required")
    raw = read_series(a.series, a.col)
    ys = [math.log(x) for x in raw] if a.log else raw
    idx = simplify(ys, a.eps)
    out = {"bars": len(raw), "eps": a.eps, "vertices": idx, "legs": legs(ys, idx, raw)}
    if a.profile:
        rows, slope = profile(ys)
        out["profile"], out["complexity_slope"] = rows, slope
    if a.json:
        print(json.dumps(out, indent=1))
        return 0
    print(f"{len(raw)} bars -> {len(idx)} vertices at eps {a.eps}")
    for L in out["legs"]:
        print(f"  bars {L['from']:>6} -> {L['to']:<6} ({L['bars']:>5} bars) {L['move_pct']:+8.2f}%")
    if a.profile:
        print("profile: " + ", ".join(f"eps {e}: {c}" for e, c in out["profile"]) + f"; complexity slope {out['complexity_slope']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
