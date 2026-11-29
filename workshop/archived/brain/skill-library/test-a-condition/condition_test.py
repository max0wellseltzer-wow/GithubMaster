"""Portable condition tester: does a trading condition beat simply buying any (filtered) day, after the luck test,
the search charge, fees, and a split in time?

Given forward returns r[t] (the return you would earn by entering on day t) and a boolean condition c[t] of the same
length, it reports: trade count, the conditional mean, the BASELINE mean over every day (the "buy any filtered day"
comparison), the gap, a seeded permutation p-value (how often a random set of the same size beats the baseline by as
much), the CHARGED p for the number of conditions tried so far (Sidak: 1-(1-p)^k), the mean after a round-trip cost,
and the edge in the first and second half of time. Verdict: TOO FEW (under min_trades), NO EDGE, or LEAD (charged
p < 0.05, positive after cost, same sign in both halves) - never "tradable". None returns are dropped from both sides.
Inside the Autotrade repo, the tool `experiments/stock_scan.py` (via tools/receipt.py) remains the in-repo option; this is
the generic core for any return series.

Usage:
    python condition_test.py data.json [--tries K] [--cost 0.016] [--perms 2000]
        (data.json = {"returns": [...], "condition": [true, false, ...]})
    python condition_test.py --selftest
Library:
    from condition_test import test_condition
    out = test_condition(returns, condition, tries=12, cost=0.016)
"""
import json
import random
import statistics
import sys


def test_condition(returns, condition, tries=1, cost=0.0, perms=2000, seed=11, min_trades=30, alpha=0.05):
    if len(returns) != len(condition):
        raise ValueError("returns and condition differ in length (%d vs %d)" % (len(returns), len(condition)))
    pairs = [(float(r), bool(c)) for r, c in zip(returns, condition) if r is not None]
    allr = [r for r, _ in pairs]
    hits = [r for r, c in pairs if c]
    out = {"trades": len(hits), "days": len(allr), "tries": tries, "cost": cost}
    if not allr:
        raise ValueError("no returns")
    base = statistics.fmean(allr)
    out["baseline_mean"] = base
    if len(hits) < min_trades:
        out.update(verdict="TOO FEW", reason="%d trades < %d" % (len(hits), min_trades))
        return out
    cm = statistics.fmean(hits)
    gap = cm - base
    rng = random.Random(seed)
    k = len(hits)
    ge = sum(statistics.fmean(rng.sample(allr, k)) - base >= gap for _ in range(perms))
    p = (ge + 1) / (perms + 1)
    charged = 1 - (1 - p) ** max(1, tries)
    half = len(pairs) // 2
    halves = []
    for part in (pairs[:half], pairs[half:]):
        h = [r for r, c in part if c]
        b = [r for r, _ in part]
        halves.append(statistics.fmean(h) - statistics.fmean(b) if h and b else None)
    after_cost = cm - cost
    out.update(cond_mean=cm, gap=gap, p=p, charged_p=charged, after_cost=after_cost, halves=halves)
    same_sign = all(x is not None and x > 0 for x in halves)
    if charged < alpha and gap > 0 and after_cost > base and same_sign:
        out.update(verdict="LEAD", reason="needs a committed written plan before one look at unseen data")
    else:
        why = []
        if charged >= alpha:
            why.append("charged p %.3g >= %.2g (raw p %.3g, %d tries)" % (charged, alpha, p, tries))
        if gap <= 0:
            why.append("no gap over baseline")
        if after_cost <= base:
            why.append("cost %.4g eats the gap" % cost)
        if not same_sign:
            why.append("edge not positive in both halves of time")
        out.update(verdict="NO EDGE", reason="; ".join(why))
    return out


def format_result(o):
    keys = ("trades", "days", "baseline_mean", "cond_mean", "gap", "p", "charged_p", "after_cost", "halves")
    lines = ["%s: %s" % (o["verdict"], o.get("reason", ""))]
    lines += ["  %s = %s" % (k, o[k]) for k in keys if k in o]
    return "\n".join(lines)


def _selftest():
    ok = True

    def check(cond, desc):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + desc)
        ok = ok and bool(cond)

    rng = random.Random(5)
    n = 1000
    rets = [rng.gauss(0.0, 0.01) for _ in range(n)]
    cond_noise = [rng.random() < 0.1 for _ in range(n)]
    o = test_condition(rets, cond_noise, perms=500)
    check(o["verdict"] == "NO EDGE", "a random condition on noise is NO EDGE")
    planted = [r + (0.01 if c else 0.0) for r, c in zip(rets, cond_noise)]
    o = test_condition(planted, cond_noise, perms=500)
    check(o["verdict"] == "LEAD" and o["p"] < 0.01, "a planted +1% conditional effect is found as a LEAD")
    o = test_condition(planted, cond_noise, perms=500, cost=0.02)
    check(o["verdict"] == "NO EDGE" and "cost" in o["reason"], "a 2% round-trip cost kills the planted 1% edge")
    weak = [r + (0.0015 if c else 0.0) for r, c in zip(rets, cond_noise)]
    o1 = test_condition(weak, cond_noise, perms=500, tries=1)
    o50 = test_condition(weak, cond_noise, perms=500, tries=50)
    check(o50["charged_p"] > o1["charged_p"] and o50["verdict"] == "NO EDGE",
          "charging for 50 tries raises p and turns a marginal result into NO EDGE")
    early = [r + (0.01 if (c and i < n // 2) else 0.0) for i, (r, c) in enumerate(zip(rets, cond_noise))]
    o = test_condition(early, cond_noise, perms=500)
    check(o["halves"][0] > 0.005 and o["halves"][1] < 0.005, "edge-over-time halves show an effect that faded")
    check(test_condition(rets[:50], cond_noise[:50])["verdict"] == "TOO FEW", "a handful of trades is TOO FEW")
    up = [abs(r) for r in rets]
    o = test_condition(up, [True] * n, perms=200)
    check(o["gap"] == 0 and o["verdict"] == "NO EDGE", "always-in condition equals the baseline (exposure, not edge)")
    try:
        test_condition([0.1, 0.2], [True])
        raised = False
    except ValueError:
        raised = True
    check(raised, "mismatched lengths are refused")
    return ok


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    with open(argv[0], encoding="utf-8") as f:
        d = json.load(f)
    tries = int(argv[argv.index("--tries") + 1]) if "--tries" in argv else 1
    cost = float(argv[argv.index("--cost") + 1]) if "--cost" in argv else 0.0
    perms = int(argv[argv.index("--perms") + 1]) if "--perms" in argv else 2000
    o = test_condition(d["returns"], d["condition"], tries=tries, cost=cost, perms=perms)
    print(format_result(o))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
