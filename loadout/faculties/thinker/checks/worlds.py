#!/usr/bin/env python3
"""worlds.py: which world without any effect makes a test announce a discovery most often?

    python3 worlds.py TEST [--rounds 12]       TEST is one of: student welch ranks permute medians
                                                    or FILE.py:function, taking two lists and giving a p value
    python3 worlds.py --selftest
    Exit 0 usable when values do not hang together, 1 not to be used, 2 usage.

Not answers are bred here but worlds. In every world the two groups have the same mean and the same median, so whatever
the test finds is false. A sound test announces 5 in 100. A world has these knobs:
    n1 n2     how many values each group has
    spread    how much wider the second group is (its middle stays the same)
    tail      how wild single values are
    lumps     values come in lumps of this many that share a push (pupils of one class, runs of one night)
    drag      how much each value still holds of the one before it
    steps     values are rounded to steps this big
The best world is then drawn again with new luck, beside five worlds made by hand, and each knob is turned back alone to
show which of them does the harm.
"""
import importlib.util, json, math, os, random, statistics as st, sys

CALM = {"n1": 20, "n2": 20, "spread": 1.0, "tail": 0.0, "lumps": 1, "drag": 0.0, "steps": 0.0}
HAND = {"calm": {}, "small": {"n1": 6, "n2": 6}, "uneven and wider": {"n1": 40, "n2": 10, "spread": 2.0}, "wild values": {"tail": 1.0}, "coarse steps": {"steps": 1.0}}
RANGE = {"n1": (4, 60), "n2": (4, 60), "spread": (.2, 5.0), "tail": (0, 1.5), "lumps": (1, 10), "drag": (0, .9), "steps": (0, 2.0)}


def group(r, n, spread, w):
    out, push, last = [], 0.0, 0.0
    for i in range(n):
        if i % w["lumps"] == 0: push = r.gauss(0, 1) if w["lumps"] > 1 else 0.0
        x = r.gauss(0, 1) * math.exp(w["tail"] * r.gauss(0, 1)) + push; last = w["drag"] * last + x; v = last * spread; out.append(round(v / w["steps"]) * w["steps"] if w["steps"] > .01 else v)
    return out


def draw(w, r): return group(r, w["n1"], 1.0, w), group(r, w["n2"], w["spread"], w)


def tail_p(t, df):
    """Two sided p of a t value, by adding up the curve (Simpson)."""
    t = abs(t)
    if t > 60: return 0.0
    c = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(df * math.pi); k = 60; h = t / k; f = lambda x: c * (1 + x * x / df) ** (-(df + 1) / 2)
    return max(0.0, 1 - 2 * (f(0) + f(t) + 4 * sum(f((2 * i + 1) * h) for i in range(k // 2)) + 2 * sum(f(2 * i * h) for i in range(1, k // 2))) * h / 3)


def student(a, b):
    n, m = len(a), len(b); s = ((n - 1) * st.variance(a) + (m - 1) * st.variance(b)) / (n + m - 2); return 1.0 if s <= 0 else tail_p((st.fmean(a) - st.fmean(b)) / math.sqrt(s * (1 / n + 1 / m)), n + m - 2)
def welch(a, b):
    x, y = st.variance(a) / len(a), st.variance(b) / len(b)
    return 1.0 if x + y <= 0 else tail_p((st.fmean(a) - st.fmean(b)) / math.sqrt(x + y), (x + y) ** 2 / (x * x / (len(a) - 1) + y * y / (len(b) - 1)))
def ranks(a, b):
    z = sorted([(v, 0) for v in a] + [(v, 1) for v in b]); n, m = len(a), len(b); i = 0; ra = ties = 0
    while i < len(z):
        j = i
        while j < len(z) and z[j][0] == z[i][0]: j += 1
        ra += (i + j + 1) / 2 * sum(1 for q in z[i:j] if q[1] == 0); ties += (j - i) ** 3 - (j - i); i = j
    N = n + m; s = math.sqrt(n * m / 12 * ((N + 1) - ties / (N * (N - 1)))); return 1.0 if s == 0 else math.erfc(abs(ra - n * (N + 1) / 2) / s / math.sqrt(2))
def permute(a, b, k=99):
    r = random.Random(7); z = a + b; n = len(a); T = sum(z); d = abs(sum(a) / n - (T - sum(a)) / len(b)); hit = 0
    for _ in range(k): s = sum(r.sample(z, n)); hit += abs(s / n - (T - s) / len(b)) >= d - 1e-12
    return (hit + 1) / (k + 1)
def medians(a, b):
    m = st.median(a + b); x, y = sum(v > m for v in a), sum(v > m for v in b); n, k = len(a), len(b); q = (x + y) / (n + k); s = math.sqrt(q * (1 - q) * (1 / n + 1 / k)); return 1.0 if s == 0 else math.erfc(abs(x / n - y / k) / s / math.sqrt(2))
TESTS = {f.__name__: f for f in (student, welch, ranks, permute, medians)}


def fooled(test, w, runs, seed):
    r = random.Random(f"{seed}"); hit = 0
    for _ in range(runs):
        a, b = draw(w, r); p = test(a, b); hit += p < .05
    return hit / runs


def change(w, r):
    w = dict(w)
    for k in r.sample(sorted(RANGE), r.choice([1, 1, 2])):
        lo, hi = RANGE[k]; v = w[k] + r.gauss(0, (hi - lo) / 5) if r.random() < .7 else r.uniform(lo, hi); v = min(hi, max(lo, v)); w[k] = round(v) if k in ("n1", "n2", "lumps") else round(v, 2)
    return w


def search(test, rounds=12, seed=1, fix=()):
    """Each round draws anew, so a world cannot live on one lucky draw."""
    r = random.Random(seed); pop = [{**CALM, **h} for h in HAND.values()]
    for g in range(rounds):
        kids = [{**change(r.choice(pop), r), **{k: CALM[k] for k in fix}} for _ in range(16)]; pop = sorted(pop + kids, key=lambda w: -fooled(test, w, 80, (seed, g)))[:6]
    return max(pop, key=lambda w: fooled(test, w, 400, (seed, "last")))


def report(test, rounds, runs=1500):
    best = search(test, rounds); fresh = lambda w: fooled(test, w, runs, "fresh luck"); top = fresh(best); hand = {n: fresh({**CALM, **h}) for n, h in HAND.items()}
    print(f"worst world found: {json.dumps(best)}\n  drawn again {runs} times: a false discovery in {100 * top:.0f} of 100 (5 is honest)"); print("by hand: " + ", ".join(f"{n} {100 * v:.0f}" for n, v in hand.items()))
    print("turned back one at a time: " + ", ".join(f"{k} {100 * v:.0f}" for k, v in sorted(((k, fresh({**best, k: CALM[k]})) for k in best if best[k] != CALM[k]), key=lambda t: t[1])))
    mild = search(test, rounds, 2, ("lumps", "drag")); print(f"worst world whose values do not hang together: {json.dumps({k: v for k, v in mild.items() if v != CALM[k]})}: {100 * fresh(mild):.0f} of 100"); bad = max(max(hand.values()), fresh(mild))
    print("NOT TO BE USED: it announces what isn't there even when no value hangs on another" if bad > .1 else "USABLE when the values don't hang together" + (", and only then: with values in lumps or in a row it cries out too" if top > .1 else "")); return bad > .1


def selftest():
    bad = []; luck = random.Random(5); flat = lambda a, b: luck.random()
    w = search(student, 6); top, hand = fooled(student, w, 600, "new"), max(fooled(student, {**CALM, **h}, 600, "new") for h in HAND.values()); bad += [f"the bred world must fool far more on new draws: {top} against {hand}"] * (top < 2 * hand)
    w = search(flat, 6); v = fooled(flat, w, 1500, "new"); bad += [f"a test that cannot be fooled must stay near 5 in 100: {v}"] * (not .03 < v < .075)
    bad += ["p values"] * (abs(tail_p(2.086, 20) - .05) > 1e-3 or abs(welch([1, 2, 3, 4], [2, 3, 4, 9]) - .3005) > .003); print("selftest: " + ("FAIL: " + "; ".join(bad) if bad else "PASS")); return bool(bad)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]: sys.exit(selftest())
    if not a: print(__doc__); sys.exit(2)
    if a[0] in TESTS: t = TESTS[a[0]]
    else: p, f = a[0].rsplit(":", 1); sys.path.insert(0, os.path.dirname(os.path.abspath(p))); s = importlib.util.spec_from_file_location("tested", p); m = importlib.util.module_from_spec(s); sys.modules["tested"] = m; s.loader.exec_module(m); t = getattr(m, f)
    sys.exit(report(t, int(a[a.index("--rounds") + 1]) if "--rounds" in a else 12))
