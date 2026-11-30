"""Block-bootstrap Sharpe CI. Usage: ci.py FILE COL [BLOCK] [PERIODS] | ci.py selftest"""
import csv, math, random, statistics as st, sys
def sr(x, per):
    s = st.pstdev(x)
    return st.mean(x) / s * math.sqrt(per) if s else 0.0
def ci(x, block=20, per=252, n=2000, seed=7):
    r, out, m = random.Random(seed), [], len(x)
    for _ in range(n):
        s = []
        while len(s) < m:
            i = r.randrange(m)
            s += [x[(i + j) % m] for j in range(block)]
        out.append(sr(s[:m], per))
    out.sort()
    return sr(x, per), out[int(n * .025)], out[int(n * .975)]
a = sys.argv[1:]
if a == ["selftest"]:
    r = random.Random(1)
    v = [r.gauss(0.001, 0.01) for _ in range(500)]
    s, lo, hi = ci(v, n=400)
    assert lo < s < hi and hi - lo > 0.5
    print("selftest passed")
else:
    x = [float(r[a[1]]) for r in csv.DictReader(open(a[0], encoding="utf8"))]
    print("Sharpe %.3f, 95%% CI [%.3f, %.3f]" % ci(x, int(a[2]) if len(a) > 2 else 20, int(a[3]) if len(a) > 3 else 252))
