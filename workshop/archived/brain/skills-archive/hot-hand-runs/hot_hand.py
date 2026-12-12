"""hot-hand-runs: are a forward record's hits independent, or do they come in streaks?

Sports fans believe in the hot hand; statisticians test it by counting runs. Input: a hit/miss sequence in time
order - a file of 1/0 (or true/false, hit/miss) per line, or JSONL with --field (and --time-field to sort).
Reports the Wald-Wolfowitz runs count R against its exact mean 1 + 2 n1 n0 / n and variance
2 n1 n0 (2 n1 n0 - n) / (n^2 (n - 1)), the lag-1 rates P(hit | hit) and P(hit | miss), and a seeded permutation p
for their difference (shuffling the same sequence, which also removes the finite-sample Miller-Sanjurjo bias of
the conditional rates). The lag-1 autocorrelation rho gives an effective count n (1 - rho) / (1 + rho): the number
of independent hits an SPRT or binomial test on this record is really worth.
Verdict: STREAKY (hits cluster), ALTERNATING (hits alternate), INDEPENDENT at --alpha.
Read-only. Exit 0 INDEPENDENT, 1 dependent, 2 refused (n < --min-n, one value only, a non-binary value).
"""
import argparse
import json
import math
import random
import sys
from pathlib import Path

TRUE = {"1", "true", "hit", "yes", "y", "t"}
FALSE = {"0", "false", "miss", "no", "n", "f"}


class Refused(ValueError):
    pass


def to_bit(v):
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, (int, float)) and v in (0, 1):
        return int(v)
    s = str(v).strip().lower()
    if s in TRUE:
        return 1
    if s in FALSE:
        return 0
    raise Refused(f"not a hit/miss value: {v!r}")


def runs(x):
    return 1 + sum(1 for a, b in zip(x, x[1:]) if a != b)


def cond_rates(x):
    after_hit = [b for a, b in zip(x, x[1:]) if a == 1]
    after_miss = [b for a, b in zip(x, x[1:]) if a == 0]
    ph = sum(after_hit) / len(after_hit) if after_hit else float("nan")
    pm = sum(after_miss) / len(after_miss) if after_miss else float("nan")
    return ph, pm


def diff(x):
    ph, pm = cond_rates(x)
    return (ph if ph == ph else 0.0) - (pm if pm == pm else 0.0)


def lag1_rho(x):
    n = len(x)
    m = sum(x) / n
    v = sum((a - m) ** 2 for a in x)
    return sum((x[i] - m) * (x[i - 1] - m) for i in range(1, n)) / v


def test(x, sims=4000, seed=1, alpha=0.05, min_n=10):
    n = len(x)
    if n < min_n:
        raise Refused(f"n = {n} < {min_n}")
    n1 = sum(x)
    n0 = n - n1
    if n1 == 0 or n0 == 0:
        raise Refused("only one value in the record - no runs to test")
    R = runs(x)
    ER = 1 + 2.0 * n1 * n0 / n
    VR = 2.0 * n1 * n0 * (2.0 * n1 * n0 - n) / (n * n * (n - 1))
    z = (R - ER) / math.sqrt(VR) if VR > 0 else 0.0
    d = diff(x)
    rng = random.Random(seed)
    y = list(x)
    extreme = 0
    for _ in range(sims):
        rng.shuffle(y)
        if abs(diff(y)) >= abs(d) - 1e-12:
            extreme += 1
    p = (extreme + 1) / (sims + 1)
    rho = lag1_rho(x)
    n_eff = n * (1 - rho) / (1 + rho) if rho > -1 else float("inf")
    if p < alpha:
        verdict = "STREAKY" if d > 0 else "ALTERNATING"
    else:
        verdict = "INDEPENDENT"
    ph, pm = cond_rates(x)
    return {"n": n, "hits": n1, "runs": R, "runs_expected": ER, "runs_z": z, "p_hit_after_hit": ph,
            "p_hit_after_miss": pm, "diff": d, "p": p, "rho": rho, "n_eff": n_eff, "verdict": verdict,
            "alpha": alpha}


def _tkey(v):
    try:
        return (0, float(v), "")
    except (TypeError, ValueError):
        return (1, 0.0, str(v))


def load(path, field=None, time_field=None):
    lines = [l.strip() for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]
    if field is None:
        return [to_bit(l) for l in lines]
    rows = [json.loads(l) for l in lines]
    rows = [r for r in rows if r.get(field) is not None]
    if time_field:
        rows.sort(key=lambda r: _tkey(r.get(time_field)))
    return [to_bit(r[field]) for r in rows]


def render(r):
    return "\n".join([
        f"hot-hand-runs: {r['verdict']}  (permutation p {r['p']:.4g} at alpha {r['alpha']})",
        f"  {r['n']} outcomes, {r['hits']} hits; runs {r['runs']} vs {r['runs_expected']:.1f} expected (z {r['runs_z']:+.2f})",
        f"  P(hit | hit) {r['p_hit_after_hit']:.2f}   P(hit | miss) {r['p_hit_after_miss']:.2f}",
        f"  lag-1 rho {r['rho']:+.2f} -> worth about {r['n_eff']:.0f} independent outcomes for an SPRT or binomial test"])


def _selftest():
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    check("runs of 110010 = 4", runs([1, 1, 0, 0, 1, 0]) == 4)
    r = test([1, 1, 0, 0, 1, 0, 1, 0, 0, 1], sims=200)
    check("runs mean 1 + 2*5*5/10 = 6", abs(r["runs_expected"] - 6.0) < 1e-12)
    VR = 2 * 5 * 5 * (2 * 5 * 5 - 10) / (100 * 9)
    check("runs z uses the exact variance", abs(r["runs_z"] - (r["runs"] - 6.0) / math.sqrt(VR)) < 1e-12)
    blocks = [1] * 10 + [0] * 10 + [1] * 10 + [0] * 10
    r = test(blocks, sims=2000)
    check("long blocks -> STREAKY, few runs, positive rho, smaller n_eff",
          r["verdict"] == "STREAKY" and r["runs_z"] < -3 and r["rho"] > 0.5 and r["n_eff"] < 15)
    alt = [1, 0] * 20
    r = test(alt, sims=2000)
    check("strict alternation -> ALTERNATING", r["verdict"] == "ALTERNATING" and r["runs_z"] > 3)
    rng = random.Random(11)
    iid = [1 if rng.random() < 0.55 else 0 for _ in range(200)]
    check("seeded iid hits -> INDEPENDENT", test(iid, sims=1000)["verdict"] == "INDEPENDENT")
    check("P(hit|hit) and P(hit|miss) on 1101: 1/2 and 1", cond_rates([1, 1, 0, 1]) == (0.5, 1.0))
    check("hit/miss words and booleans read", [to_bit(v) for v in ("hit", "MISS", True, 0, "1")] == [1, 0, 1, 0, 1])
    import tempfile
    d = Path(tempfile.mkdtemp())
    rows = [{"t": 10, "hit": 0}, {"t": 9, "hit": 1}, {"t": 9.5, "hit": True}, {"kind": "register"}]
    (d / "h.jsonl").write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    check("JSONL sorted by numeric time (9 < 9.5 < 10), rows without the field skipped",
          load(d / "h.jsonl", "hit", "t") == [1, 1, 0])
    for bad in (lambda: test([1] * 12), lambda: test([1, 0] * 3), lambda: to_bit(2)):
        try:
            bad()
            check("bad input refused", False)
        except Refused:
            check("bad input refused", True)
    print("SELFTEST OK" if ok else "SELFTEST FAILED")
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("record", nargs="?", help="1/0 per line, or JSONL with --field")
    ap.add_argument("--field")
    ap.add_argument("--time-field")
    ap.add_argument("--sims", type=int, default=4000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--min-n", type=int, default=10)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if not a.record:
        ap.error("record is required")
    try:
        r = test(load(a.record, a.field, a.time_field), a.sims, a.seed, a.alpha, a.min_n)
    except (Refused, OSError, ValueError, KeyError) as e:
        print(f"REFUSED: {e}")
        return 2
    print(json.dumps(r, indent=1) if a.json else render(r))
    return 0 if r["verdict"] == "INDEPENDENT" else 1


if __name__ == "__main__":
    sys.exit(main())
