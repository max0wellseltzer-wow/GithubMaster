"""triangle-taste: the sensory-science triangle test, for numbers and for judges.

Tasters get three glasses, two the same, and must pick the odd one; by chance they are right 1/3 of the time.

Mode 1 - two samples of numbers (returns of variant A vs B, latencies, scores):
  the data are shuffled into DISJOINT triads (two from one sample, one from the other, alternating), the
  "taster" picks the point farthest from the other two (sum of absolute gaps), and correct picks are counted.
  Disjoint triads keep trials independent, so the exact binomial p against 1/3 is honest. Repeated over
  --reps seeded partitions: the median proportion correct is reported, the p from the first partition.
Mode 2 - results of real triangle trials (a person or an LLM judge was shown three outputs):
  --trials CORRECT,TOTAL
Both report p (one-sided, exact binomial vs 1/3), proportion correct, and Thurstonian d' for the triangle
method (pc = 2 * int_0^inf [Phi(-z sqrt3 + d sqrt(2/3)) + Phi(-z sqrt3 - d sqrt(2/3))] phi(z) dz), plus
DISTINGUISHABLE (p < --alpha) or INDISTINGUISHABLE.

python triangle_taste.py A.txt B.txt [--col N] [--reps 21] [--seed 1] [--alpha 0.05]
python triangle_taste.py --trials 23,45
python triangle_taste.py --selftest
"""
import argparse, math, random, statistics, sys, tempfile
from pathlib import Path


def phi(z):
    return math.exp(-z * z / 2) / math.sqrt(2 * math.pi)


def Phi(z):
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def pc_of_d(d, steps=2000, zmax=8.0):
    h = zmax / steps
    s = 0.0
    for i in range(steps + 1):
        z = i * h
        f = (Phi(-z * math.sqrt(3) + d * math.sqrt(2 / 3)) + Phi(-z * math.sqrt(3) - d * math.sqrt(2 / 3))) * phi(z)
        s += f * (0.5 if i in (0, steps) else 1.0)
    return 2 * s * h


def d_prime(pc):
    if pc <= 1 / 3:
        return 0.0
    lo, hi = 0.0, 10.0
    if pc >= pc_of_d(hi):
        return hi
    for _ in range(60):
        mid = (lo + hi) / 2
        if pc_of_d(mid, 600) < pc:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def binom_sf(k, n, p=1 / 3):
    """P(X >= k) for X ~ Binomial(n, p), exact binomial coefficients summed in log space.

    The 2026-10-24 survey hit OverflowError at 2000+ triads: math.comb(n, i) * p ** i turns a huge int into a float.
    Here each term is exp(log C(n,i) + i log p + (n-i) log(1-p)): log C(n,k) is anchored on the exact big-int comb
    (math.log takes it without overflow), the next coefficients follow the recurrence C(n,i+1) = C(n,i)(n-i)/(i+1)
    in log space, and the terms are summed with a log-sum-exp, so n = 5000 (and far beyond) works."""
    if k <= 0:
        return 1.0
    if k > n:
        return 0.0
    if p <= 0:
        return 0.0
    if p >= 1:
        return 1.0
    lp, lq = math.log(p), math.log1p(-p)
    lc, logs = math.log(math.comb(n, k)), []
    for i in range(k, n + 1):
        logs.append(lc + i * lp + (n - i) * lq)
        if i < n:
            lc += math.log(n - i) - math.log(i + 1)
    m = max(logs)
    return min(1.0, math.exp(m + math.log(sum(math.exp(x - m) for x in logs))))


def taste(a, b, rng):
    a, b = a[:], b[:]
    rng.shuffle(a)
    rng.shuffle(b)
    correct = total = 0
    turn = 0
    while True:
        two, one = (a, b) if turn % 2 == 0 else (b, a)
        if len(two) < 2 or len(one) < 1:
            two, one = one, two
            if len(two) < 2 or len(one) < 1:
                break
        x, y, z = two.pop(), two.pop(), one.pop()
        cup = [(x, 0), (y, 0), (z, 1)]
        rng.shuffle(cup)
        score = [sum(abs(v - w) for w, _ in cup) for v, _ in cup]
        top = max(score)
        picks = [i for i, s in enumerate(score) if s == top]
        correct += cup[rng.choice(picks)][1] == 1
        total += 1
        turn += 1
    return correct, total


def test_samples(a, b, reps=21, seed=1):
    rng = random.Random(seed)
    runs = [taste(a, b, random.Random(rng.random())) for _ in range(reps)]
    c, n = runs[0]
    return c, n, statistics.median(x / y for x, y in runs if y)


def verdict(c, n, alpha=0.05):
    p = binom_sf(c, n)
    pc = c / n if n else 0.0
    return {"correct": c, "trials": n, "pc": round(pc, 4), "p": round(p, 6), "d_prime": round(d_prime(pc), 3),
            "verdict": "DISTINGUISHABLE" if p < alpha else "INDISTINGUISHABLE"}


def read_col(p, col=0):
    out = []
    for ln in Path(p).read_text(encoding="utf-8", errors="replace").splitlines():
        parts = [x for x in ln.replace(",", " ").split()]
        try:
            out.append(float(parts[col]))
        except (IndexError, ValueError):
            continue
    return out


def _selftest():
    ok = True

    def ck(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    ck("d' = 0 gives pc = 1/3", abs(pc_of_d(0.0) - 1 / 3) < 1e-4)
    ck("d' round trip (d'=1.5)", abs(d_prime(pc_of_d(1.5)) - 1.5) < 0.02)
    ck("pc rises with d'", pc_of_d(2.0) > pc_of_d(1.0) > pc_of_d(0.5))
    ck("binomial tail exact: P(X>=2 | n=2) = 1/9", abs(binom_sf(2, 2) - 1 / 9) < 1e-12)
    try:
        big = binom_sf(1700, 5000)                      # mean 1666.7, sd 33.3: about one sd up
        normal = 1 - Phi((1699.5 - 5000 / 3) / math.sqrt(5000 * 2 / 9))
        ck("n = 5000 triads: no OverflowError, tail 0 < p < 1 within 0.01 of the normal approximation, "
           "P(X>=0) = 1, and 1800/5000 is DISTINGUISHABLE (survey 2026-10-24)",
           0 < big < 1 and abs(big - normal) < 0.01 and binom_sf(0, 5000) == 1.0
           and verdict(1800, 5000)["verdict"] == "DISTINGUISHABLE")
    except OverflowError as e:
        ck(f"n = 5000 triads: no OverflowError ({e})", False)
    rng = random.Random(3)
    a = [rng.gauss(0, 1) for _ in range(300)]
    b = [rng.gauss(0, 1) for _ in range(300)]
    v0 = verdict(*test_samples(a, b, reps=5)[:2])
    ck("same distribution -> INDISTINGUISHABLE, 200 disjoint triads", v0["verdict"] == "INDISTINGUISHABLE" and v0["trials"] == 200)
    c = [rng.gauss(0, 3) for _ in range(300)]
    v1 = verdict(*test_samples(a, c, reps=5)[:2])
    ck("same mean, triple spread -> DISTINGUISHABLE", v1["verdict"] == "DISTINGUISHABLE" and v1["d_prime"] > 0.5)
    m = [x + 2 for x in b]
    ck("shifted mean -> DISTINGUISHABLE", verdict(*test_samples(a, m, reps=5)[:2])["verdict"] == "DISTINGUISHABLE")
    ck("judge trials 15 of 45 = chance", verdict(15, 45)["verdict"] == "INDISTINGUISHABLE")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "a.csv"
        p.write_text("date,ret\r\n1,0.5\r\n2,-0.25\r\n", encoding="utf-8")
        ck("column read skips header", read_col(p, 1) == [0.5, -0.25])
    return ok


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("a", nargs="?")
    ap.add_argument("b", nargs="?")
    ap.add_argument("--col", type=int, default=0)
    ap.add_argument("--reps", type=int, default=21)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--trials")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if a.trials:
        c, n = (int(x) for x in a.trials.split(","))
        v = verdict(c, n, a.alpha)
        med = None
    elif a.a and a.b:
        c, n, med = test_samples(read_col(a.a, a.col), read_col(a.b, a.col), a.reps, a.seed)
        v = verdict(c, n, a.alpha)
    else:
        ap.error("give two sample files or --trials CORRECT,TOTAL")
    print(f"{v['correct']}/{v['trials']} odd-one-out correct (pc {v['pc']}, chance 0.333)"
          + (f"; median pc over {a.reps} partitions {med:.3f}" if med is not None else ""))
    print(f"p = {v['p']} (exact binomial, one-sided); Thurstonian d' = {v['d_prime']}; VERDICT {v['verdict']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
