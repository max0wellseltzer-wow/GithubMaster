"""list-position-bias: were the "free choices" really forced by list position?

Input JSONL, one decision per line: {"options": [...], "picked": X} (the order shown) or {"n": 5, "pos": 1}
(1-based position of the pick among n). Decisions with fewer than 2 options are skipped (no choice). Under a free
choice the picked position is uniform on 1..n. The tool reports the mean picked position against its null mean,
the share of first-position picks against the expected share, a z for position bias (sum of (pos - E) over the
root of sum of Var, Var = (n^2-1)/12), and a seeded Monte Carlo p (two-sided) that is exact for small samples.
Verdict: FORCED-TOWARD-TOP (picks sit high in the list), FORCED-TOWARD-BOTTOM, or FREE at --alpha.
Read-only. Exit 0 FREE, 1 forced, 2 refused (picked not in its options, pos outside 1..n, nothing to test).
"""
import argparse
import json
import math
import random
import sys
from pathlib import Path


class Refused(ValueError):
    pass


def positions(rows):
    out = []
    for i, r in enumerate(rows, 1):
        if "options" in r:
            opts = r["options"]
            if r.get("picked") not in opts:
                raise Refused(f"decision {i}: picked {r.get('picked')!r} is not among its options")
            n, pos = len(opts), opts.index(r["picked"]) + 1
        else:
            n, pos = int(r["n"]), int(r["pos"])
            if not 1 <= pos <= n:
                raise Refused(f"decision {i}: pos {pos} outside 1..{n}")
        if n >= 2:
            out.append((n, pos))
    if not out:
        raise Refused("no decision with at least 2 options")
    return out


def stat(pairs):
    return sum(p - (n + 1) / 2.0 for n, p in pairs)


def test(pairs, sims=5000, seed=1, alpha=0.05):
    s = stat(pairs)
    var = sum((n * n - 1) / 12.0 for n, _ in pairs)
    z = s / math.sqrt(var)
    rng = random.Random(seed)
    extreme = 0
    for _ in range(sims):
        t = sum(rng.randint(1, n) - (n + 1) / 2.0 for n, _ in pairs)
        if abs(t) >= abs(s) - 1e-12:
            extreme += 1
    p = (extreme + 1) / (sims + 1)
    k = len(pairs)
    first = sum(1 for _, p_ in pairs if p_ == 1) / k
    first_exp = sum(1.0 / n for n, _ in pairs) / k
    if p < alpha:
        verdict = "FORCED-TOWARD-TOP" if s < 0 else "FORCED-TOWARD-BOTTOM"
    else:
        verdict = "FREE"
    return {"decisions": k, "mean_pos": sum(p_ for _, p_ in pairs) / k,
            "null_mean_pos": sum((n + 1) / 2.0 for n, _ in pairs) / k, "first_share": first,
            "first_share_null": first_exp, "z": z, "p": p, "verdict": verdict, "alpha": alpha}


def render(r):
    return "\n".join([
        f"list-position-bias: {r['verdict']}  (p {r['p']:.4g} at alpha {r['alpha']})",
        f"  {r['decisions']} decisions; mean picked position {r['mean_pos']:.2f} vs {r['null_mean_pos']:.2f} if free",
        f"  first option picked {100 * r['first_share']:.0f}% vs {100 * r['first_share_null']:.0f}% if free;"
        f" position z {r['z']:+.2f}"])


def _selftest():
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    first = [{"options": list("abcd"), "picked": "a"} for _ in range(12)]
    r = test(positions(first), sims=2000)
    check("always the first of 4 -> FORCED-TOWARD-TOP", r["verdict"] == "FORCED-TOWARD-TOP" and r["first_share"] == 1)
    check("Monte Carlo p is never 0 (floor 1/(sims+1))", r["p"] >= 1 / 2001)
    last = [{"n": 4, "pos": 4} for _ in range(12)]
    check("always the last -> FORCED-TOWARD-BOTTOM", test(positions(last), sims=2000)["verdict"] == "FORCED-TOWARD-BOTTOM")
    cyc = [{"n": 4, "pos": 1 + i % 4} for i in range(40)]
    r = test(positions(cyc), sims=2000)
    check("picks spread evenly -> FREE with z 0", r["verdict"] == "FREE" and abs(r["z"]) < 1e-9)
    check("null mean of n=4 is 2.5 and first share 25%", r["null_mean_pos"] == 2.5 and abs(r["first_share_null"] - 0.25) < 1e-12)
    check("single-option decisions skipped", len(positions([{"n": 1, "pos": 1}, {"n": 3, "pos": 2}])) == 1)
    few = [{"n": 2, "pos": 1}] * 3
    check("3 of 3 firsts from 2 options is not enough (exact p ~ 0.25)", test(positions(few), sims=4000)["verdict"] == "FREE")
    check("variance (n^2-1)/12: one first pick of 3 gives z = -1/sqrt(2/3)",
          abs(test([(3, 1)], sims=10)["z"] + 1 / math.sqrt(8 / 12)) < 1e-12)
    for bad in ([{"options": ["a", "b"], "picked": "z"}], [{"n": 3, "pos": 4}], [{"n": 3, "pos": 0}], [{"n": 1, "pos": 1}]):
        try:
            positions(bad)
            check("bad decision refused", False)
        except Refused:
            check("bad decision refused", True)
    print("SELFTEST OK" if ok else "SELFTEST FAILED")
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("decisions", nargs="?", help="JSONL: {options, picked} or {n, pos}")
    ap.add_argument("--sims", type=int, default=5000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if not a.decisions:
        ap.error("decisions JSONL is required")
    try:
        rows = [json.loads(l) for l in Path(a.decisions).read_text(encoding="utf-8").splitlines() if l.strip()]
        r = test(positions(rows), a.sims, a.seed, a.alpha)
    except (Refused, OSError, ValueError, KeyError) as e:
        print(f"REFUSED: {e}")
        return 2
    print(json.dumps(r, indent=1) if a.json else render(r))
    return 0 if r["verdict"] == "FREE" else 1


if __name__ == "__main__":
    sys.exit(main())
