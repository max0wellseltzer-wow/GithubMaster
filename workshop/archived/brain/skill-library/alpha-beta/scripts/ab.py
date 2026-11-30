"""OLS alpha and beta. Usage: ab.py FILE STRAT BENCH [PERIODS] | ab.py selftest"""
import csv, math, statistics as st, sys
def ab(y, x):
    mx, my = st.mean(x), st.mean(y)
    sxx = sum((v - mx) ** 2 for v in x)
    beta = sum((u - mx) * (v - my) for u, v in zip(x, y)) / sxx
    alpha = my - beta * mx
    res = [v - alpha - beta * u for u, v in zip(x, y)]
    s2 = sum(e * e for e in res) / (len(y) - 2)
    se = math.sqrt(s2 * (1 / len(y) + mx * mx / sxx)) if s2 > 0 else 0.0
    return alpha, beta, (alpha / se if se else 0.0)
a = sys.argv[1:]
if a == ["selftest"]:
    x = [0.01, -0.02, 0.03, 0.0, 0.02, -0.01]
    al, be, _ = ab([0.001 + 1.6 * v for v in x], x)
    assert abs(be - 1.6) < 1e-9 and abs(al - 0.001) < 1e-9
    print("selftest passed")
else:
    rows = list(csv.DictReader(open(a[0], encoding="utf8")))
    al, be, t = ab([float(r[a[1]]) for r in rows], [float(r[a[2]]) for r in rows])
    n = float(a[3]) if len(a) > 3 else 252
    print(f"beta {be:.3f}; alpha {al * n:.4%} a year; t {t:.2f}; n {len(rows)}")
