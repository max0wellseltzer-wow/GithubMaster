"""Net after fees both ways. Usage: fee.py GROSS FEE [TRADES_PER_MONTH] | fee.py selftest"""
import sys
def net(g, f):
    return g - 2 * f
a = sys.argv[1:]
if a == ["selftest"]:
    assert abs(net(0.9, 0.8) + 0.7) < 1e-9
    assert abs(net(0.35, 0.8) + 1.25) < 1e-9
    print("selftest passed")
else:
    g, f = float(a[0]), float(a[1])
    print(f"net {net(g, f):.3f}% per round trip; break-even gross {2 * f:.3f}%")
    if len(a) > 2:
        t = float(a[2])
        print(f"monthly: gross {g * t:.2f}%, fees {2 * f * t:.2f}%, net {net(g, f) * t:.2f}%")
