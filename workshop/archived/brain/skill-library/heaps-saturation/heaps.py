"""heaps - is a stream of findings still producing NEW kinds? Heaps' law, rarefaction and Good-Turing.

Input: items in the order they were found (failure signatures, bug classes, rejected-candidate reasons, error
codes, data-break causes) - one per line, or one CSV column. Output:
  - rarefaction curve E[V(n)]: expected number of distinct kinds in a random n of the N items (exact
    hypergeometric formula, so the result does not depend on the order the items happened to arrive in)
  - Heaps fit V(n) = K * n^beta by least squares on log-log points of that curve (beta ~ 1: every item new;
    beta -> 0: saturated vocabulary)
  - Good-Turing: P(next item is a new kind) ~ f1 / N (f1 = kinds seen exactly once)
  - expected new kinds in the next M items from the Heaps fit (default M = N/4)
  - Chao1 lower-bound estimate of the total number of kinds: S_obs + f1^2 / (2 f2)
Verdict: SATURATED when Good-Turing P(new) < 0.02 and the Heaps forecast for the next M items is < 1;
STILL-DISCOVERING otherwise.

    python heaps.py items.txt [--column reason] [--next 50]
    python heaps.py --selftest
Exit 0 SATURATED, 3 STILL-DISCOVERING.
"""
from __future__ import annotations

import argparse
import csv
import math
import random
import sys
from collections import Counter
from pathlib import Path


def _lchoose(n: int, k: int) -> float:
    return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)


def rarefaction(counts: list, n: int) -> float:
    """E[distinct kinds] in a random n-subset of N items with these per-kind counts."""
    N = sum(counts)
    if n >= N:
        return float(len(counts))
    tot = 0.0
    base = _lchoose(N, n)
    for c in counts:
        tot += 1.0 - (math.exp(_lchoose(N - c, n) - base) if N - c >= n else 0.0)
    return tot


def heaps_fit(counts: list, points: int = 20) -> tuple:
    N = sum(counts)
    ns = sorted({max(1, int(round(math.exp(math.log(N) * k / (points - 1))))) for k in range(points)})
    xs = [math.log(n) for n in ns]
    ys = [math.log(rarefaction(counts, n)) for n in ns]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    beta = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx if sxx > 0 else 0.0
    return math.exp(my - beta * mx), beta


def analyse(items: list, next_m: int | None = None) -> dict:
    if len(items) < 5:
        raise ValueError("need at least 5 items")
    cnt = Counter(items)
    counts = list(cnt.values())
    N, S = len(items), len(cnt)
    f1 = sum(1 for c in counts if c == 1)
    f2 = sum(1 for c in counts if c == 2)
    K, beta = heaps_fit(counts)
    m = next_m if next_m is not None else max(1, N // 4)
    new_next = max(0.0, K * ((N + m) ** beta - N ** beta))
    p_new = f1 / N
    chao1 = S + (f1 * f1 / (2 * f2) if f2 > 0 else f1 * (f1 - 1) / 2)
    verdict = "SATURATED" if p_new < 0.02 and new_next < 1 else "STILL-DISCOVERING"
    return {"N": N, "kinds": S, "f1": f1, "f2": f2, "K": K, "beta": beta, "next_m": m, "new_next": new_next,
            "p_new": p_new, "chao1": chao1, "verdict": verdict,
            "top": cnt.most_common(5)}


def render(r: dict) -> str:
    return "\n".join([
        f"items {r['N']}  kinds {r['kinds']}  singletons {r['f1']}  doubletons {r['f2']}",
        f"Heaps fit V(n) = {r['K']:.3g} * n^{r['beta']:.3f}",
        f"Good-Turing P(next item is a new kind) = {r['p_new']:.3f}",
        f"expected new kinds in the next {r['next_m']} items: {r['new_next']:.2f}",
        f"Chao1 estimate of total kinds: {r['chao1']:.1f} (seen {r['kinds']})",
        "most common: " + ", ".join(f"{k} x{c}" for k, c in r["top"]),
        f"VERDICT: {r['verdict']}"])


def _selftest() -> int:
    ok = []

    def ck(c, what):
        ok.append(bool(c))
        print(("PASS " if c else "FAIL ") + what)

    ck(abs(rarefaction([1, 1, 1, 1], 2) - 2.0) < 1e-12, "rarefaction: 4 singletons, 2 drawn -> 2 kinds")
    ck(abs(rarefaction([2, 2], 2) - 5 / 3) < 1e-12,
       "rarefaction: kinds {2,2}, draw 2 -> 5/3 (hand count: P(same kind) = 2/6)")
    r = analyse(["a", "b", "c", "d", "d", "e", "e"])
    ck(abs(r["chao1"] - 7.25) < 1e-12 and abs(r["p_new"] - 3 / 7) < 1e-12, "hand case: Chao1 5 + 3^2/(2*2) = 7.25, P(new) 3/7")
    pairs = [f"k{i // 2}" for i in range(200)]               # every kind seen twice: no singletons, still growing
    r = analyse(pairs)
    ck(r["p_new"] == 0 and r["verdict"] == "STILL-DISCOVERING",
       f"no singletons but steady growth (Heaps forecast {r['new_next']:.1f}) is not SATURATED")
    rng = random.Random(3)
    sat =[f"bug{rng.randrange(8)}" for _ in range(400)]
    r = analyse(sat)
    ck(r["verdict"] == "SATURATED" and r["kinds"] == 8, f"400 draws from 8 kinds -> {r['verdict']} (beta {r['beta']:.3f})")
    ck(abs(r["chao1"] - 8) < 0.5, f"Chao1 recovers 8 kinds ({r['chao1']:.1f})")
    fresh = [f"x{i}" for i in range(200)]
    r = analyse(fresh)
    ck(r["verdict"] == "STILL-DISCOVERING" and abs(r["beta"] - 1.0) < 0.02, f"every item new -> beta {r['beta']:.3f}, STILL-DISCOVERING")
    zipf = [f"k{int(1 / (1 - rng.random()) ** 1.2)}" for _ in range(1000)]
    r = analyse(zipf)
    ck(0.2 < r["beta"] < 0.95 and r["verdict"] == "STILL-DISCOVERING", f"heavy-tailed kinds: sublinear beta {r['beta']:.2f}, still discovering")
    shuffled = zipf[:]
    rng.shuffle(shuffled)
    ck(abs(analyse(shuffled)["beta"] - r["beta"]) < 1e-12, "order of arrival does not change the fit (rarefaction)")
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "f.csv"
        p.write_text("id,reason\r\n" + "".join(f"{i},{s}\r\n" for i, s in enumerate(sat)), encoding="utf-8")
        ck(main([str(p), "--column", "reason"]) == 0, "CLI reads a CSV column (CRLF) and exits 0 on SATURATED")
    print(f"{sum(ok)}/{len(ok)} passed")
    return 0 if all(ok) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("file", nargs="?")
    ap.add_argument("--column")
    ap.add_argument("--next", type=int)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    if not a.file:
        ap.error("give an items file (one per line, or --column for CSV) or --selftest")
    if a.column:
        with open(a.file, newline="", encoding="utf-8-sig") as f:
            items = [r[a.column].strip() for r in csv.DictReader(f) if r[a.column].strip()]
    else:
        items = [ln.strip() for ln in Path(a.file).read_text(encoding="utf-8").splitlines() if ln.strip()]
    r = analyse(items, a.next)
    print(render(r))
    return 0 if r["verdict"] == "SATURATED" else 3


if __name__ == "__main__":
    sys.exit(main())
