"""Later-data deletion test. Usage: causal.py MODULE FUNC FILE COL | causal.py selftest"""
import csv, importlib.util as u, math, random, sys
def same(a, b):
    return (a is None and b is None) or (isinstance(a, float) and isinstance(b, float) and math.isnan(a) and math.isnan(b)) or (a is not None and b is not None and abs(a - b) <= 1e-9 * max(1, abs(a)))
def check(fn, x, cuts=20, seed=7):
    full, r, bad = fn(x), random.Random(seed), []
    for _ in range(cuts):
        k = r.randrange(len(x) // 2, len(x))
        part = fn(x[:k])
        bad += [i for i in range(k) if not same(part[i], full[i])]
    return sorted(set(bad))
def past_mean(x):
    return [sum(x[max(0, i - 2):i + 1]) / len(x[max(0, i - 2):i + 1]) for i in range(len(x))]
def centered(x):
    return [sum(x[max(0, i - 2):i + 3]) / len(x[max(0, i - 2):i + 3]) for i in range(len(x))]
a = sys.argv[1:]
if a == ["selftest"]:
    r = random.Random(1)
    v = [r.random() for _ in range(100)]
    assert check(past_mean, v) == [] and check(centered, v) != []
    print("selftest passed")
else:
    s = u.spec_from_file_location("m", a[0])
    m = u.module_from_spec(s)
    s.loader.exec_module(m)
    x = [float(r[a[3]]) for r in csv.DictReader(open(a[2], encoding="utf8"))]
    bad = check(getattr(m, a[1]), x)
    print("PASS: past values did not move" if not bad else f"FAIL: {len(bad)} past values moved, first at row {bad[0]}")
