"""Portable doubt verdict for any "which order do these sets go in" ranking - the TAILS / REACH / COVERAGE part of the
tv-screener --doubt verdict, without the repo.

Input: {name: [value or None, ...]} - e.g. each layout's hits and their volume-gain values. The tool ranks the groups by
median (the default, because means of ratios are ruled by tiny bases) and by mean, and prints TRUSTED or FRAGILE with
reasons: TAILS (the mean order differs from the median order: a few extreme hits rule the mean), REACH (an adjacent step
of the order holds in under 95% of seeded bootstrap resamples - such a step is a tie, not a finding), COVERAGE (a group's
value rests on under 95% of its hits because the rest are None/undecided). It always prints the selection line ("K
groups compared; describes today's hits, not evidence of an edge"). Inside the Autotrade repo the CLI
`python -m screener.layouts ... --doubt` remains the in-repo option (it adds SEAM, CIRCULAR and ORACLE).

Usage:
    python rank_doubt.py groups.json [--by median|mean] [--resamples 1000] [--seed 7]
    python rank_doubt.py --selftest
Library:
    from rank_doubt import doubt
    v = doubt({"A": [1.2, 1.5, None], "B": [0.9, 1.1]})
"""
import json
import random
import statistics
import sys


def _stat(vals, by):
    return statistics.median(vals) if by == "median" else statistics.fmean(vals)


def doubt(groups, by="median", resamples=1000, seed=7, hold=0.95, coverage=0.95):
    rng = random.Random(seed)
    clean = {k: [float(x) for x in v if x is not None] for k, v in groups.items()}
    reasons, ties = [], []
    for k, v in groups.items():
        if not clean[k]:
            reasons.append("COVERAGE: %s has no decided values" % k)
        elif len(clean[k]) / len(v) < coverage:
            reasons.append("COVERAGE: %s rests on %d of %d hits (%.0f%%)" % (k, len(clean[k]), len(v),
                                                                           100.0 * len(clean[k]) / len(v)))
    names = [k for k in clean if clean[k]]
    order = sorted(names, key=lambda k: -_stat(clean[k], by))
    other = "mean" if by == "median" else "median"
    order_other = sorted(names, key=lambda k: -_stat(clean[k], other))
    if order != order_other:
        reasons.append("TAILS: order by %s %s != order by %s %s" % (by, order, other, order_other))
    steps = []
    for a, b in zip(order, order[1:]):
        wins = 0
        for _ in range(resamples):
            ra = [rng.choice(clean[a]) for _ in clean[a]]
            rb = [rng.choice(clean[b]) for _ in clean[b]]
            wins += _stat(ra, by) > _stat(rb, by)
        frac = wins / resamples
        steps.append((a, b, frac))
        if frac < hold:
            ties.append("%s > %s" % (a, b))
            reasons.append("REACH: %s > %s holds in %.1f%% of resamples" % (a, b, 100 * frac))
    return {"verdict": "FRAGILE" if reasons else "TRUSTED", "reasons": reasons, "order": order, "by": by,
            "values": {k: _stat(clean[k], by) for k in order}, "steps": steps, "ties": ties,
            "selection": "%d groups compared; a ranking describes today's hits, not evidence of an edge" % len(groups)}


def format_doubt(d):
    lines = ["%s (by %s): %s" % (d["verdict"], d["by"], " > ".join(d["order"]))]
    lines += ["  %s %s = %.4g" % (k, d["by"], v) for k, v in d["values"].items()]
    lines += ["  step %s > %s holds %.1f%%" % (a, b, 100 * f) for a, b, f in d["steps"]]
    lines += ["  reason: " + r for r in d["reasons"]]
    lines.append("  " + d["selection"])
    return "\n".join(lines)


def _selftest():
    ok = True

    def check(cond, desc):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + desc)
        ok = ok and bool(cond)

    clear = {"A": [10 + 0.1 * i for i in range(40)], "B": [5 + 0.1 * i for i in range(40)],
             "C": [1 + 0.1 * i for i in range(40)]}
    d = doubt(clear, resamples=200)
    check(d["verdict"] == "TRUSTED" and d["order"] == ["A", "B", "C"], "well separated groups are TRUSTED A > B > C")
    tails = {"A": [1.0] * 30 + [500.0], "B": [2.0] * 31}
    d = doubt(tails, resamples=200)
    check(any(r.startswith("TAILS") for r in d["reasons"]), "one extreme hit flips the mean order: TAILS")
    check(d["order"] == ["B", "A"], "median order resists the extreme hit")
    rng = random.Random(1)
    noise = {"A": [rng.gauss(0, 1) for _ in range(20)], "B": [rng.gauss(0, 1) for _ in range(20)]}
    d = doubt(noise, resamples=300)
    check(d["verdict"] == "FRAGILE" and d["ties"], "two draws of the same noise are a REACH tie, not a finding")
    cov = {"A": [3.0] * 10 + [None] * 5, "B": [1.0] * 15}
    d = doubt(cov, resamples=100)
    check(any(r.startswith("COVERAGE: A") for r in d["reasons"]), "a group resting on 10 of 15 hits fails COVERAGE")
    check(doubt(clear, resamples=50, seed=3)["steps"] == doubt(clear, resamples=50, seed=3)["steps"],
          "same seed gives the same bootstrap numbers")
    check("3 groups compared" in doubt(clear, resamples=20)["selection"], "selection line counts the groups compared")
    return ok


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    with open(argv[0], encoding="utf-8") as f:
        groups = json.load(f)
    by = argv[argv.index("--by") + 1] if "--by" in argv else "median"
    n = int(argv[argv.index("--resamples") + 1]) if "--resamples" in argv else 1000
    seed = int(argv[argv.index("--seed") + 1]) if "--seed" in argv else 7
    d = doubt(groups, by=by, resamples=n, seed=seed)
    print(format_doubt(d))
    return 0 if d["verdict"] == "TRUSTED" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
