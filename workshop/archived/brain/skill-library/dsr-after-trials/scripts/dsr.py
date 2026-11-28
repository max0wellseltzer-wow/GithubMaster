"""Deflated Sharpe Ratio. Usage: dsr.py SR T N SR_VAR [SKEW] [KURT] | dsr.py selftest"""
import math, sys
from statistics import NormalDist as ND
E, G = math.e, 0.5772156649
def dsr(sr, t, n, var, skew=0.0, kurt=3.0):
    z = ND().inv_cdf
    sr0 = 0.0 if n <= 1 else math.sqrt(var) * ((1 - G) * z(1 - 1 / n) + G * z(1 - 1 / (n * E)))
    den = 1 - skew * sr + (kurt - 1) / 4 * sr * sr
    return sr0, ND().cdf((sr - sr0) * math.sqrt(t - 1) / math.sqrt(den))
if sys.argv[1:] == ["selftest"]:
    a = dsr(0.1, 1000, 1, 0.001)[1]
    b = dsr(0.1, 1000, 100, 0.001)[1]
    c = dsr(0.1, 1000, 10000, 0.001)[1]
    assert a > b > c, (a, b, c)
    assert dsr(0.1, 1000, 1, 0.001)[0] == 0.0
    assert abs(a - ND().cdf(0.1 * math.sqrt(999) / math.sqrt(1 + 0.005))) < 1e-9
    print("selftest passed")
else:
    x = [float(v) for v in sys.argv[1:]]
    sr0, p = dsr(x[0], int(x[1]), int(x[2]), x[3], *x[4:])
    print(f"expected best Sharpe from luck {sr0:.4f}; DSR {p:.4f}")
