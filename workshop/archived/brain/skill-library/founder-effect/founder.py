"""founder - does the conclusion hang on the earliest data? (backs the founder-effect skill).

A founder effect (Mayr 1942) is when the few individuals that start a population fix its traits by chance: the
sample that came first, not the process, decides what you see. In a backtest the "founders" are the first months -
one early crash or boom can set the sign of a mean return, a Sharpe or a trend slope for the whole history.

The test: recompute the statistic after dropping the first k% (k = 5, 10, 20, 30) and after dropping each of the
early blocks (the series is cut into `blocks` equal blocks; the first half of them are dropped one at a time).
That alone over-calls (dropping 30% of ANY data moves a statistic), so each early drop is compared with a null:
dropping a same-size contiguous window at every other position. Verdict:
  FOUNDER-DRIVEN      an early drop flips the sign while other-window drops rarely do (< 20%), or an early drop
                      moves the statistic more than every one of the same-size drops elsewhere (beyond the null's max)
  FRAGILE-EVERYWHERE  the sign flips for >= 20% of other-window drops too: the conclusion was never firm
  ROBUST              otherwise

    from founder import founder_check, STATS
    rep = founder_check(returns, stat="mean")          # or "sharpe", "slope", or any callable(list) -> float
    rep["verdict"], rep["baseline"], rep["trims"], rep["blocks"]
    python founder.py --csv data.csv --col ret [--stat sharpe]
    python founder.py --selftest
"""
from __future__ import annotations

import csv
import math
import random
import sys


def _mean(x):
    return sum(x) / len(x)


def _sharpe(x):
    m = _mean(x)
    sd = math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1)) if len(x) > 1 else 0.0
    return m / sd if sd > 0 else 0.0


def _slope(x):
    n = len(x)
    tm = (n - 1) / 2
    den = sum((t - tm) ** 2 for t in range(n))
    return sum((t - tm) * (v - _mean(x)) for t, v in enumerate(x)) / den if den else 0.0


STATS = {"mean": _mean, "sharpe": _sharpe, "slope": _slope}


def _sign(v, eps):
    return 0 if abs(v) <= eps else (1 if v > 0 else -1)


def founder_check(series, stat="mean", trims=(5, 10, 20, 30), blocks=10, flip_null=0.20):
    x = [float(v) for v in series]
    if len(x) < 4 * blocks:
        raise ValueError(f"need at least {4 * blocks} points for {blocks} blocks (got {len(x)})")
    if any(not math.isfinite(v) for v in x):
        raise ValueError("series contains NaN/inf - clean it first (data-hygiene)")
    f = STATS[stat] if isinstance(stat, str) else stat
    n = len(x)
    base = f(x)
    eps = 1e-12 * (1 + abs(base))
    s0 = _sign(base, eps)

    def null_for(w, start_from):
        """Same-length contiguous drops at every position from start_from on (the 'not early' windows)."""
        step = max(1, w // 4)
        vals = [f(x[:i] + x[i + w:]) for i in range(start_from, n - w + 1, step)]
        moves = [abs(v - base) for v in vals]
        flips = sum(_sign(v, eps) != s0 for v in vals) / len(vals) if vals else 0.0
        return moves, flips

    trim_rows = []
    for k in trims:
        w = int(round(n * k / 100))
        if w < 1:
            continue
        v = f(x[w:])
        moves, flips = null_for(w, w)
        exceed = abs(v - base) > max(moves) if moves else False
        trim_rows.append({"drop_first_pct": k, "value": v, "move": v - base, "sign_flip": _sign(v, eps) != s0,
                          "null_max_move": max(moves) if moves else None, "null_flip_rate": flips,
                          "beyond_null": exceed})
    bl = n // blocks
    block_rows = []
    for b in range(blocks // 2):
        v = f(x[:b * bl] + x[(b + 1) * bl:])
        block_rows.append({"block": b, "span": (b * bl, (b + 1) * bl), "value": v, "move": v - base,
                           "sign_flip": _sign(v, eps) != s0})
    bmoves, bflips = null_for(bl, (blocks // 2) * bl)
    for r in block_rows:
        r["beyond_null"] = abs(r["move"]) > max(bmoves)
    early = trim_rows + block_rows
    null_flip = max([r["null_flip_rate"] for r in trim_rows] + [bflips])
    early_flip = any(r["sign_flip"] for r in early)
    early_big = any(r["beyond_null"] for r in early)
    if null_flip >= flip_null:
        verdict = "FRAGILE-EVERYWHERE"
    elif (early_flip and null_flip < flip_null) or early_big:
        verdict = "FOUNDER-DRIVEN"
    else:
        verdict = "ROBUST"
    worst = max(early, key=lambda r: abs(r["move"]))
    return {"n": n, "baseline": base, "trims": trim_rows, "blocks": block_rows, "late_block_null_max": max(bmoves),
            "null_flip_rate": null_flip, "early_sign_flip": early_flip, "early_beyond_null": early_big,
            "worst_early_move": worst["move"], "verdict": verdict}


def report(rep) -> str:
    out = [f"n = {rep['n']}, baseline statistic {rep['baseline']:+.5g}"]
    for r in rep["trims"]:
        out.append(f"  drop first {r['drop_first_pct']:>2}%: {r['value']:+.5g} (move {r['move']:+.4g})"
                   f"{'  SIGN FLIP' if r['sign_flip'] else ''}{'  beyond null' if r['beyond_null'] else ''}"
                   f"   [same-size drops elsewhere: max move {r['null_max_move']:.4g}, flip rate {r['null_flip_rate']:.0%}]")
    for r in rep["blocks"]:
        out.append(f"  drop block {r['block']} {r['span']}: {r['value']:+.5g} (move {r['move']:+.4g})"
                   f"{'  SIGN FLIP' if r['sign_flip'] else ''}{'  beyond null' if r['beyond_null'] else ''}")
    out.append(f"VERDICT: {rep['verdict']}")
    return "\n".join(out)


def _selftest() -> bool:
    rng = random.Random("founder-effect/selftest")
    ok = {}
    stat = [rng.gauss(0.05, 1.0) for _ in range(600)]
    rs = founder_check(stat, "mean")
    ok["stationary series with a clear positive mean -> ROBUST"] = rs["verdict"] == "ROBUST"
    planted = [rng.gauss(-0.03, 1.0) for _ in range(600)]
    for i in range(30):
        planted[i] += 3.0                                    # an early boom: 5% of the data at +3
    rp = founder_check(planted, "mean")
    ok["planted early boom: the full-sample mean is positive"] = rp["baseline"] > 0
    ok["planted early boom: dropping the first 5% flips the sign"] = rp["trims"][0]["sign_flip"]
    ok["planted early boom -> FOUNDER-DRIVEN"] = rp["verdict"] == "FOUNDER-DRIVEN"
    late = planted[30:] + planted[:30]                      # same boom moved to the END: not a founder effect
    ok["same boom placed late is not called FOUNDER-DRIVEN"] = founder_check(late, "mean")["verdict"] != "FOUNDER-DRIVEN"
    noise = [rng.gauss(0.0, 1.0) for _ in range(600)]
    mu = _mean(noise)
    noise = [v - mu + 0.002 for v in noise]                 # baseline barely positive (0.05 standard errors)
    ok["near-zero-mean noise -> FRAGILE-EVERYWHERE (sign was never firm)"] = founder_check(noise, "mean")["verdict"] == "FRAGILE-EVERYWHERE"
    trend = [0.01 * t + rng.gauss(0, 0.5) for t in range(400)]
    ok["slope stat on a steady trend -> ROBUST"] = founder_check(trend, "slope")["verdict"] == "ROBUST"
    try:
        founder_check([1.0, 2.0, float("nan")] * 20)
        ok["planted NaN series is rejected"] = False
    except ValueError:
        ok["planted NaN series is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  early boom: full mean {rp['baseline']:+.3f} -> drop first 5% {rp['trims'][0]['value']:+.3f}; "
          f"stationary worst early move {rs['worst_early_move']:+.3f} on baseline {rs['baseline']:+.3f}")
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv[0] == "--csv" and len(argv) >= 2:
        opts = dict(zip(argv[2::2], argv[3::2]))
        with open(argv[1], newline="", encoding="utf-8") as fh:
            xs = [float(r[opts.get("--col", "y")]) for r in csv.DictReader(fh) if r[opts.get("--col", "y")] != ""]
        print(report(founder_check(xs, opts.get("--stat", "mean"))))
        return 0
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
