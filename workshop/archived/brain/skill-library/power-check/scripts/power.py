"""Rough power. Usage: power.py sharpe SR YEARS | power.py trades MEAN SD N | power.py selftest"""
import math, sys
def sharpe(sr, y):
    return sr * math.sqrt(y), (2 / sr) ** 2
def trades(m, s, n):
    return m / s * math.sqrt(n), (2 * s / m) ** 2
a = sys.argv[1:]
if a == ["selftest"]:
    assert sharpe(0.5, 16) == (2.0, 16.0)
    assert abs(trades(0.2, 4, 1600)[0] - 2) < 1e-9
    print("selftest passed")
elif a[0] == "sharpe":
    t, need = sharpe(float(a[1]), float(a[2]))
    print(f"t about {t:.2f}; about {need:.1f} years needed for t = 2")
else:
    t, need = trades(*[float(x) for x in a[1:4]])
    print(f"t about {t:.2f}; about {need:.0f} trades needed for t = 2")
