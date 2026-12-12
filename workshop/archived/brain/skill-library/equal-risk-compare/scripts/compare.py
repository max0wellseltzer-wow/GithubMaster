"""Compare two return columns at equal volatility. Usage: compare.py FILE COL_A COL_B | compare.py selftest"""
import csv, statistics as st, sys
def compare(a, b):
    k = st.pstdev(a) / st.pstdev(b)
    return dict(mean_a=st.mean(a), mean_b=st.mean(b), scale_b=k, mean_b_scaled=st.mean(b) * k, sharpe_a=st.mean(a) / st.pstdev(a), sharpe_b=st.mean(b) / st.pstdev(b))
a = sys.argv[1:]
if a == ["selftest"]:
    x = [0.01, -0.01, 0.02, 0.0]
    r = compare([3 * v for v in x], x)
    assert abs(r["scale_b"] - 3) < 1e-9 and abs(r["sharpe_a"] - r["sharpe_b"]) < 1e-9 and abs(r["mean_a"] - r["mean_b_scaled"]) < 1e-9
    print("selftest passed")
else:
    rows = list(csv.DictReader(open(a[0], encoding="utf8")))
    print({k: round(v, 5) for k, v in compare([float(r[a[1]]) for r in rows], [float(r[a[2]]) for r in rows]).items()})
