"""Charged p and Holm. Usage: charge.py P TRIES | charge.py holm P1 P2 ... | charge.py selftest"""
import sys
def charge(p, n):
    return 1 - (1 - p) ** n
def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    out, top = [0] * len(ps), 0
    for k, i in enumerate(order):
        top = max(top, min(1, ps[i] * (len(ps) - k)))
        out[i] = top
    return out
a = sys.argv[1:]
if a == ["selftest"]:
    assert abs(charge(0.03, 6) - 0.167) < 0.001
    assert abs(charge(0.008, 120) - 0.619) < 0.001
    assert holm([0.01, 0.04, 0.03]) == [0.03, 0.06, 0.06]
    print("selftest passed")
elif a[0] == "holm":
    print([round(x, 4) for x in holm([float(x) for x in a[1:]])])
else:
    print(f"charged p {charge(float(a[0]), int(a[1])):.4f}")
