"""Profit share of the best N trades. Usage: share.py FILE [N] | share.py selftest"""
import sys
def share(x, n=5):
    s = sorted(x, reverse=True)
    top, total = sum(s[:n]), sum(x)
    return top, total, total - top, (top / total if total > 0 else float("nan"))
a = sys.argv[1:]
if a == ["selftest"]:
    assert share([10, 1, 1, -2], 1) == (10, 10, 0, 1.0)
    print("selftest passed")
else:
    x = [float(l) for l in open(a[0], encoding="utf8") if l.strip()]
    t, tot, rest, sh = share(x, int(a[1]) if len(a) > 1 else 5)
    print(f"{len(x)} trades; total {tot:.3f}; best {a[1] if len(a) > 1 else 5}: {t:.3f} ({sh:.0%}); without them: {rest:.3f}")
