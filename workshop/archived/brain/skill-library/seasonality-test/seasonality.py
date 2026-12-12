"""seasonality - is there really a Monday effect / January effect / turn-of-month effect? (backs the seasonality-test skill)

Slice returns by any calendar bucket and some bucket will look special by chance. This tool:
  1. groups returns by a bucket (weekday, month, day-of-month, turn-of-month, hour, or your own function),
  2. tests "do buckets differ at all?" with a between-bucket F statistic and a permutation p-value,
  3. tests each bucket against all the others (Welch t) and controls the false discovery rate across buckets (BH),
  4. checks split-half stability: does the bucket ranking in the first half of history agree with the second half?
     A real calendar effect should; a data-mined one usually doesn't.

    from seasonality import seasonality
    rep = seasonality(dates, returns, bucket="weekday", perms=500)
    rep["f_p"], rep["buckets"], rep["half_rank_corr"]
    python seasonality.py --selftest
"""
from __future__ import annotations

import datetime as dt
import math
import random
import sys
from pathlib import Path
from statistics import NormalDist, fmean, variance

sys.dont_write_bytecode = True                      # importing a sibling must not leave __pycache__ in its folder
SK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SK / "fdr-control"))

from fdr import benjamini_hochberg                  # noqa: E402


def _tom(d):
    """Turn-of-month: last trading-ish day or first 3 calendar days -> 'tom', else 'rest'."""
    nxt = d + dt.timedelta(days=1)
    while nxt.weekday() >= 5:
        nxt += dt.timedelta(days=1)
    return "tom" if d.day <= 3 or nxt.month != d.month else "rest"


BUCKETS = {
    "weekday": lambda d: ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][d.weekday()],
    "month": lambda d: d.strftime("%b"),
    "day_of_month": lambda d: d.day,
    "turn_of_month": _tom,
    "hour": lambda d: d.hour,
}


def _f_stat(groups):
    allv = [v for g in groups.values() for v in g]
    gm = fmean(allv)
    k, n = len(groups), len(allv)
    means = {key: fmean(g) for key, g in groups.items()}          # once per group, not once per element
    between = sum(len(g) * (means[key] - gm) ** 2 for key, g in groups.items()) / (k - 1)
    within = sum(sum((v - means[key]) ** 2 for v in g) for key, g in groups.items()) / (n - k)
    return between / within if within > 0 else math.inf


def _bh(pvals, q):
    return benjamini_hochberg(pvals, q)


def _spearman(a, b):
    def rank(x):
        o = sorted(range(len(x)), key=lambda i: x[i])
        r = [0.0] * len(x)
        for pos, i in enumerate(o):
            r[i] = pos
        return r
    ra, rb = rank(a), rank(b)
    n = len(a)
    if n < 3:
        return float("nan")
    return 1 - 6 * sum((x - y) ** 2 for x, y in zip(ra, rb)) / (n * (n * n - 1))


def seasonality(dates, returns, bucket="weekday", perms=500, q=0.10, min_n=20, seed=0):
    if len(dates) != len(returns):
        raise ValueError("dates and returns must have the same length")
    if len(returns) < 40:
        raise ValueError("need at least 40 observations")
    key = BUCKETS[bucket] if isinstance(bucket, str) else bucket
    labels = [key(d) for d in dates]
    groups = {}
    for lab, r in zip(labels, returns):
        groups.setdefault(lab, []).append(r)
    small = sorted(str(k) for k, g in groups.items() if len(g) < min_n)
    keep = {k: g for k, g in groups.items() if len(g) >= min_n}
    if len(keep) < 2:
        raise ValueError("fewer than 2 buckets have min_n observations")
    used = [(lab, r) for lab, r in zip(labels, returns) if lab in keep]
    f_obs = _f_stat(keep)
    rng, labs, vals, ge = random.Random(f"seasonality/{seed}"), [u[0] for u in used], [u[1] for u in used], 0
    for _ in range(perms):
        rng.shuffle(labs)
        g = {}
        for lab, r in zip(labs, vals):
            g.setdefault(lab, []).append(r)
        ge += _f_stat(g) >= f_obs
    nd, rows = NormalDist(), []
    for k, g in keep.items():
        rest = [v for kk, gg in keep.items() if kk != k for v in gg]
        se = math.sqrt(variance(g) / len(g) + variance(rest) / len(rest))
        t = (fmean(g) - fmean(rest)) / se if se > 0 else 0.0
        rows.append({"bucket": k, "n": len(g), "mean": fmean(g), "t": t, "p": 2 * (1 - nd.cdf(abs(t)))})
    for row, flag in zip(rows, _bh([r["p"] for r in rows], q)):
        row["fdr_significant"] = flag
    half = len(used) // 2
    def means(part):
        g = {}
        for lab, r in part:
            g.setdefault(lab, []).append(r)
        return g
    h1, h2 = means(used[:half]), means(used[half:])
    common = [k for k in keep if k in h1 and k in h2]
    corr = _spearman([fmean(h1[k]) for k in common], [fmean(h2[k]) for k in common])
    rows.sort(key=lambda r: r["p"])
    return {"f": f_obs, "f_p": (ge + 1) / (perms + 1), "buckets": rows, "half_rank_corr": corr,
            "too_small": small, "n": len(used)}


def _days(n, start=dt.date(2010, 1, 4)):
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def _selftest() -> bool:
    ok = {}
    rng = random.Random("seasonality/selftest")
    days = _days(2500)
    mon = [rng.gauss(-0.25 if d.weekday() == 0 else 0.0, 1) for d in days]
    rep = seasonality(days, mon, "weekday", perms=300)
    top = rep["buckets"][0]
    ok["planted Monday effect: F test significant and Monday flagged first"] = (rep["f_p"] < 0.01 and top["bucket"] == "Mon"
                                                                              and top["fdr_significant"])
    ok["planted effect is stable across halves (rank corr > 0)"] = rep["half_rank_corr"] > 0
    rej, flagged = 0, 0
    for s in range(40):
        noise = [rng.gauss(0, 1) for _ in days[:1200]]
        r = seasonality(days[:1200], noise, "weekday", perms=99, seed=s)
        rej += r["f_p"] < 0.05
        flagged += any(b["fdr_significant"] for b in r["buckets"])
    ok["pure noise: F test rejects about 5% of 40 datasets (<= 4)"] = rej <= 4
    ok["pure noise: FDR-flagged buckets in <= 4 of 40 datasets"] = flagged <= 4
    raw = sum(1 for b in seasonality(days[:1200], [rng.gauss(0, 1) for _ in days[:1200]], "day_of_month", perms=50)["buckets"]
              if b["p"] < 0.05)
    tom = [rng.gauss(0.2 if _tom(d) == "tom" else 0.0, 1) for d in days]
    rt = seasonality(days, tom, "turn_of_month", perms=500)
    tb = {b["bucket"]: b for b in rt["buckets"]}                   # 2 buckets: both share one p, so check the means
    ok["turn-of-month bucket detects a planted turn-of-month effect"] = (rt["f_p"] < 0.01 and tb["tom"]["fdr_significant"]
                                                                       and tb["tom"]["mean"] > tb["rest"]["mean"])
    few = seasonality(days[:300], [rng.gauss(0, 1) for _ in range(300)], "month", perms=20, min_n=30)
    ok["buckets under min_n are listed, not tested"] = len(few["too_small"]) > 0 and all(b["n"] >= 30 for b in few["buckets"])
    try:
        seasonality(days[:100], mon[:99])
        ok["planted bad input (length mismatch) is rejected"] = False
    except ValueError:
        ok["planted bad input (length mismatch) is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  Monday -0.25sd: F p {rep['f_p']:.4f}, Monday t {top['t']:.2f}, half-rank corr {rep['half_rank_corr']:.2f}; "
          f"noise: F rejects {rej}/40, FDR flags {flagged}/40; one noise day-of-month scan had {raw} raw p<0.05 buckets")
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
