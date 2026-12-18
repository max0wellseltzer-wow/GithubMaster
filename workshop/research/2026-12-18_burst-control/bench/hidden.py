import sys; sys.path.insert(0, sys.argv[1])
from dur import parse
ok = [("1h30m", 5400), ("2d", 172800), ("45s", 45), ("1d 2h 3m 4s", 93784), ("0s", 0), ("10m", 600), ("1d1s", 86401), (" 3h ", 10800)]
bad = ["", "  ", "5", "3x", "1m1m", "1s1m", "-1h", "1.5h", "h"]
n = 0
for s, v in ok:
    try:
        n += parse(s) == v
    except Exception:
        pass
for s in bad:
    try:
        parse(s)
    except ValueError:
        n += 1
    except Exception:
        pass
print(f"{n}/{len(ok) + len(bad)}")
