"""PBO by combinatorially symmetric cross-validation. Usage: pbo.py FILE.csv [BLOCKS=10] | pbo.py selftest"""
import csv, itertools, math, random, statistics as st, sys
def sharpe(x):
    s = st.pstdev(x)
    return st.mean(x) / s if s else 0.0
def pbo(rows, blocks=10):
    t, n = len(rows), len(rows[0])
    size = t // blocks
    parts = [rows[i * size:(i + 1) * size] for i in range(blocks)]
    below = total = 0
    for pick in itertools.combinations(range(blocks), blocks // 2):
        ins = [r for i in pick for r in parts[i]]
        out = [r for i in range(blocks) if i not in pick for r in parts[i]]
        a = [sharpe([r[j] for r in ins]) for j in range(n)]
        b = [sharpe([r[j] for r in out]) for j in range(n)]
        best = a.index(max(a))
        rank = (sum(v < b[best] for v in b) + 0.5) / n
        below += math.log(rank / (1 - rank)) <= 0
        total += 1
    return below / total
if sys.argv[1:] == ["selftest"]:
    r = random.Random(7)
    noise = [[r.gauss(0, 1) for _ in range(20)] for _ in range(400)]
    good = [[r.gauss(0, 1) + (0.8 if j == 3 else 0) for j in range(20)] for _ in range(400)]
    a, b = pbo(noise, 8), pbo(good, 8)
    assert 0.3 < a < 0.7, a
    assert b < 0.05, b
    print(f"selftest passed: noise {a:.2f}, real signal {b:.2f}")
else:
    rows = [[float(v) for v in x] for x in list(csv.reader(open(sys.argv[1], encoding="utf8")))[1:]]
    print(f"PBO {pbo(rows, int(sys.argv[2]) if len(sys.argv) > 2 else 10):.3f} over {len(rows[0])} trials, {len(rows)} periods")
