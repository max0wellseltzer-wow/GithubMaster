"""Rotation null for a 0/1 signal. Usage: rot.py FILE SIGNAL RETURN | rot.py selftest"""
import csv, random, sys
def mean_on(s, r):
    v = [b for a, b in zip(s, r) if a]
    return sum(v) / len(v) if v else 0.0
def rot(s, r):
    obs, n = mean_on(s, r), len(s)
    hit = sum(mean_on(s[k:] + s[:k], r) >= obs for k in range(1, n))
    return obs, (hit + 1) / n
a = sys.argv[1:]
if a == ["selftest"]:
    g = random.Random(3)
    s = [int(g.random() < .2) for _ in range(800)]
    assert rot(s, [g.gauss(0.02 if x else 0, 0.01) for x in s])[1] < 0.01
    assert rot(s, [g.gauss(0, 0.01) for _ in s])[1] > 0.01
    print("selftest passed")
else:
    rows = list(csv.DictReader(open(a[0], encoding="utf8")))
    print("mean on signal %.5f, one-sided p %.4f" % rot([float(x[a[1]]) != 0 for x in rows], [float(x[a[2]]) for x in rows]))
