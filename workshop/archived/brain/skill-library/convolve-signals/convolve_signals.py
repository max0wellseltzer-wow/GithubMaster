"""convolve-signals: one consensus series from two independent feeds, with each feed's idiosyncratic prints removed.

a.csv / b.csv: ts,value  (or name the columns with --ts-col / --val-col). Timestamps are matched exactly.

1. align on common timestamps; d_t = a_t - b_t; robust scale s = 1.4826 * MAD(d)
2. a print is DISPUTED when |d_t - median(d)| > k*s (default k = 5)
3. the guilty feed is the one further from its own local median (t-1, t+1 neighbours); its print is suppressed
4. consensus_t = triangular-kernel (half-width w) weighted mean of every surviving print of BOTH feeds in the window

python convolve_signals.py a.csv b.csv [--k 5] [--w 2] [--series]
python convolve_signals.py --selftest
"""
import argparse, csv, statistics, sys, tempfile
from pathlib import Path


def read(p, ts_col="ts", val_col="value"):
    with open(p, encoding="utf-8", newline="") as f:
        return {r[ts_col].strip(): float(r[val_col]) for r in csv.DictReader(f) if r[val_col].strip()}


def local_median(xs, i):
    nb = [xs[j] for j in (i - 1, i + 1) if 0 <= j < len(xs)]
    return statistics.median(nb) if nb else xs[i]


def convolve(a, b, k=5.0, w=2):
    ts = sorted(set(a) & set(b))
    A = [a[t] for t in ts]
    B = [b[t] for t in ts]
    d = [x - y for x, y in zip(A, B)]
    if not d:
        return {"n": 0, "consensus": [], "suppressed": [], "bias": None}
    md = statistics.median(d)
    s = 1.4826 * statistics.median([abs(x - md) for x in d]) or 1e-12
    keepA, keepB, sup = [True] * len(ts), [True] * len(ts), []
    for i, x in enumerate(d):
        if abs(x - md) > k * s:
            ea, eb = abs(A[i] - local_median(A, i)), abs(B[i] - local_median(B, i))
            if ea >= eb:
                keepA[i] = False
                sup.append((ts[i], "a", A[i], round(B[i] + md, 6)))
            else:
                keepB[i] = False
                sup.append((ts[i], "b", B[i], round(A[i] - md, 6)))
    cons = []
    for i in range(len(ts)):
        num = den = 0.0
        for j in range(max(0, i - w), min(len(ts), i + w + 1)):
            wt = w + 1 - abs(i - j)
            if keepA[j]:
                num += wt * A[j]
                den += wt
            if keepB[j]:
                num += wt * B[j]
                den += wt
        cons.append((ts[i], num / den if den else None))
    clean = [x for x, ka, kb in zip(d, keepA, keepB) if ka and kb]
    return {"n": len(ts), "only_a": len(set(a) - set(b)), "only_b": len(set(b) - set(a)),
            "bias": round(statistics.mean(clean), 8) if clean else None, "scale": s,
            "suppressed": sup, "consensus": cons}


def _selftest():
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    truth = {f"{i:03d}": 100 + 0.1 * i for i in range(100)}
    a = {t: v + (0.01 if int(t) % 2 else -0.01) for t, v in truth.items()}
    b = {t: v + 0.05 for t, v in truth.items()}                      # constant offset feed
    a["050"] = 150.0                                                  # bad print in a
    b["070"] = 50.0                                                   # bad print in b
    del b["099"]
    r = convolve(a, b, k=5, w=2)
    sup = {(t, f) for t, f, _, _ in r["suppressed"]}
    check("spike in a at 050 suppressed in a only", ("050", "a") in sup and ("050", "b") not in sup)
    check("spike in b at 070 suppressed in b only", ("070", "b") in sup)
    check("nothing else suppressed", len(sup) == 2)
    c = dict(r["consensus"])
    check("consensus near truth at the spike", abs(c["050"] - (truth["050"] + 0.025)) < 0.1)
    check("constant bias a-b ~ -0.05 measured", abs(r["bias"] + 0.05) < 0.005)
    check("unmatched timestamp counted", r["only_a"] == 1)
    check("clean feeds suppress nothing", convolve(truth, {t: v + 0.05 for t, v in truth.items()})["suppressed"] == [])
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "a.csv"
        p.write_text("ts,value\r\n1,2.5\r\n2,\r\n", encoding="utf-8")
        check("csv read skips blanks", read(p) == {"1": 2.5})
    return ok


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("a", nargs="?")
    ap.add_argument("b", nargs="?")
    ap.add_argument("--ts-col", default="ts")
    ap.add_argument("--val-col", default="value")
    ap.add_argument("--k", type=float, default=5.0)
    ap.add_argument("--w", type=int, default=2)
    ap.add_argument("--series", action="store_true", help="print the consensus series as ts,value")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if not (a.a and a.b):
        ap.error("two feed files are required")
    r = convolve(read(a.a, a.ts_col, a.val_col), read(a.b, a.ts_col, a.val_col), a.k, a.w)
    if a.series:
        print("ts,value")
        for t, v in r["consensus"]:
            print(f"{t},{'' if v is None else round(v, 8)}")
        return 0
    print(f"aligned {r['n']} (only in a {r.get('only_a', 0)}, only in b {r.get('only_b', 0)}); bias a-b {r['bias']}")
    for t, f, v, other in r["suppressed"]:
        print(f"  SUPPRESSED feed {f} at {t}: {v} (the other feed implies {other})")
    print(f"{len(r['suppressed'])} idiosyncratic print(s) removed; use --series for the consensus")
    return 0


if __name__ == "__main__":
    sys.exit(main())
