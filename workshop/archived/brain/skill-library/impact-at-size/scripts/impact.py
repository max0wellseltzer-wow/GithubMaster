"""Share of volume and square-root impact. Usage: impact.py SIZE ADV DAILY_VOL_PCT | impact.py selftest"""
import math, sys
def impact(size, adv, vol):
    share = size / adv
    return share, vol * math.sqrt(share)
a = sys.argv[1:]
if a == ["selftest"]:
    s, i = impact(1e6, 1e8, 2.0)
    assert s == 0.01 and abs(i - 0.2) < 1e-9
    print("selftest passed")
else:
    s, i = impact(*[float(x) for x in a[:3]])
    print(f"{s:.2%} of daily volume; about {i:.3f}% impact per trade (assumed coefficient 1)")
