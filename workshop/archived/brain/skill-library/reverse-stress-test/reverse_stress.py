"""reverse_stress - start from the disaster and find the scenario that most likely produces it (backs
reverse-stress-test).

monte-carlo-paths simulates futures and reads off the losses. This goes the other way: fix the disaster first (a
max drawdown or a terminal loss of at least X over a horizon), block-bootstrap many paths, KEEP the ones that hit
it, and describe them:
  * probability of the disaster (brute force) and an IMPORTANCE-SAMPLED estimate for rare disasters - block starts
    are drawn with probability tilted toward losing blocks, q(s) ~ exp(-theta * logret(block s)), and every path is
    weighted by the likelihood ratio prod p(s)/q(s) so the estimate stays unbiased
  * which parts of the history the disaster paths over-sample (lift per region = share of bars drawn from that
    region in disaster paths / share in all paths) - the regime the disaster is made of
  * mean path shape (equity at checkpoints, disaster vs all) and how fast the loss arrives (bars to first breach)
Uses monte-carlo-paths' path_stats and percentile; the block draw is re-done here because the disaster analysis
needs each path's block starts (mc_paths.resample does not return them). Pure stdlib, seeded, low RAM.
Paper-only research tool.

    from reverse_stress import reverse_stress, is_probability
    reverse_stress(returns, loss=0.30, kind="mdd", horizon=252, block=20, n_paths=4000)
    is_probability(returns, loss=0.40, kind="terminal", horizon=126, block=10, n_paths=4000)
    python reverse_stress.py returns.txt --loss 0.3 --kind mdd --horizon 252
    python reverse_stress.py --selftest
"""
from __future__ import annotations

import bisect
import json
import math
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True
SK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SK / "monte-carlo-paths"))
from mc_paths import _check, path_stats, percentile   # noqa: E402


def _blocks_needed(horizon, block):
    return -(-horizon // block)


def _draw(returns, horizon, block, starts):
    n = len(returns)
    out = []
    for s in starts:
        for k in range(block):
            out.append(returns[(s + k) % n])
            if len(out) == horizon:
                return out
    return out


def _breach(rets, kind, loss):
    """(hit, bars to first breach or None)."""
    w = peak = 1.0
    for i, r in enumerate(rets, 1):
        w *= 1.0 + r
        peak = max(peak, w)
        if (kind == "mdd" and 1.0 - w / peak >= loss) or (kind == "terminal" and i == len(rets) and 1.0 - w >= loss):
            return True, i
    return False, None


def _validate(returns, loss, kind, horizon, block, n_paths):
    _check(list(returns))
    if kind not in ("mdd", "terminal"):
        raise ValueError("kind must be 'mdd' or 'terminal'")
    if not 0 < loss < 1:
        raise ValueError("loss must be a fraction in (0, 1)")
    if horizon < 1 or block < 1 or n_paths < 1:
        raise ValueError("horizon, block and n_paths must be >= 1")


def reverse_stress(returns, loss=0.30, kind="mdd", horizon=252, block=20, n_paths=4000, regions=10, checkpoints=10,
                   seed=0) -> dict:
    """Brute-force reverse stress test. -> {prob, hits, n_paths, regions:[{span, lift}], top_region, shape, speed}."""
    r = list(returns)
    _validate(r, loss, kind, horizon, block, n_paths)
    n, nb = len(r), _blocks_needed(horizon, block)
    rng = random.Random(seed)
    reg_all, reg_hit = [0] * regions, [0] * regions
    cps = sorted({max(1, round(horizon * (c + 1) / checkpoints)) for c in range(checkpoints)})
    shape_all, shape_hit = [0.0] * len(cps), [0.0] * len(cps)
    speeds, hits, mdd_hit = [], 0, []
    for _ in range(n_paths):
        starts = [rng.randrange(n) for _ in range(nb)]
        rets = _draw(r, horizon, block, starts)
        hit, when = _breach(rets, kind, loss)
        counts = [0] * regions
        for s in starts:
            for k in range(block):
                counts[((s + k) % n) * regions // n] += 1
        eq, w, j = [], 1.0, 0
        for i, x in enumerate(rets, 1):
            w *= 1.0 + x
            if j < len(cps) and i == cps[j]:
                eq.append(w)
                j += 1
        for g in range(regions):
            reg_all[g] += counts[g]
        for c in range(len(cps)):
            shape_all[c] += eq[c]
        if hit:
            hits += 1
            speeds.append(when)
            mdd_hit.append(path_stats(rets)["max_drawdown"])
            for g in range(regions):
                reg_hit[g] += counts[g]
            for c in range(len(cps)):
                shape_hit[c] += eq[c]
    ta, th = sum(reg_all), sum(reg_hit)
    regs = [{"region": g, "span": [g * n // regions, (g + 1) * n // regions - 1],
             "lift": round((reg_hit[g] / th) / (reg_all[g] / ta), 3) if th and reg_all[g] else None}
            for g in range(regions)]
    sp = sorted(speeds)
    return {"kind": kind, "loss": loss, "horizon": horizon, "block": block, "n_paths": n_paths, "hits": hits,
            "prob": hits / n_paths, "regions": regs,
            "top_region": max(regs, key=lambda x: x["lift"] or 0) if hits else None,
            "shape": {"bars": cps, "all": [round(v / n_paths, 4) for v in shape_all],
                      "disaster": [round(v / hits, 4) for v in shape_hit] if hits else None},
            "speed": {"p25": percentile(sp, 25), "median": percentile(sp, 50), "p75": percentile(sp, 75)} if sp else None,
            "disaster_mdd_median": percentile(sorted(mdd_hit), 50) if mdd_hit else None}


def is_probability(returns, loss=0.30, kind="mdd", horizon=252, block=20, n_paths=4000, theta=None, seed=0,
                   pilot=300) -> dict:
    """Importance-sampled P(disaster). theta=None picks the smallest tilt from a grid whose pilot hit rate >= 20%.
    -> {prob, se, ess, hit_rate, theta}. Unbiased for any theta (the likelihood ratio corrects the tilt)."""
    r = list(returns)
    _validate(r, loss, kind, horizon, block, n_paths)
    n, nb = len(r), _blocks_needed(horizon, block)
    blk = [sum(math.log1p(r[(s + k) % n]) for k in range(block)) for s in range(n)]
    sd = math.sqrt(sum(b * b for b in blk) / n - (sum(blk) / n) ** 2) or 1.0

    def setup(th):
        lw = [-th * b for b in blk]
        m = max(lw)
        wts = [math.exp(x - m) for x in lw]
        z = sum(wts)
        q = [w / z for w in wts]
        cum, c = [], 0.0
        for x in q:
            c += x
            cum.append(c)
        return q, cum

    def run(th, m, rng):
        q, cum = setup(th)
        vals, hits = [], 0
        for _ in range(m):
            starts = [min(bisect.bisect_left(cum, rng.random() * cum[-1]), n - 1) for _ in range(nb)]
            hit, _ = _breach(_draw(r, horizon, block, starts), kind, loss)
            if hit:
                hits += 1
                vals.append(math.exp(sum(-math.log(n * q[s]) for s in starts)))
            else:
                vals.append(0.0)
        return vals, hits
    rng = random.Random(seed)
    if theta is None:
        theta = 0.0
        for g in (0.0, 0.5, 1, 1.5, 2, 3, 4, 6, 8):
            _, h = run(g / sd, pilot, random.Random(seed + 1))
            theta = g / sd
            if h >= 0.2 * pilot:
                break
    vals, hits = run(theta, n_paths, rng)
    mean = sum(vals) / n_paths
    var = sum((v - mean) ** 2 for v in vals) / max(1, n_paths - 1)
    s1, s2 = sum(vals), sum(v * v for v in vals)
    return {"prob": mean, "se": math.sqrt(var / n_paths), "ess": (s1 * s1 / s2) if s2 else 0.0,
            "hit_rate": hits / n_paths, "theta": theta, "n_paths": n_paths}


def _selftest() -> bool:
    rng = random.Random("reverse-stress-test/selftest")
    ok = {}
    calm = [rng.gauss(0.0006, 0.01) for _ in range(900)]
    crash = [rng.gauss(-0.012, 0.02) for _ in range(100)]
    series = calm[:600] + crash + calm[600:]                       # planted crash regime at bars 600-699
    rs = reverse_stress(series, loss=0.30, kind="mdd", horizon=100, block=10, n_paths=1500, regions=10, seed=1)
    lift_crash = rs["regions"][6]["lift"]
    ok["disaster paths over-sample the planted crash blocks (region 600-699 lift > 2, the top region)"] = (
        rs["hits"] > 30 and lift_crash > 2 and rs["top_region"]["region"] == 6)
    ok["disaster shape and speed: the mean disaster path ends lower than the mean path; breach inside the horizon"] = (
        rs["shape"]["disaster"][-1] < rs["shape"]["all"][-1] and 1 <= rs["speed"]["median"] <= 100
        and rs["disaster_mdd_median"] >= 0.30)
    calm_rs = reverse_stress(calm, loss=0.30, kind="mdd", horizon=100, block=10, n_paths=600, seed=1)
    ok["without the crash regime the same disaster is far rarer"] = calm_rs["prob"] < rs["prob"] / 5
    loss = 0.35
    bf = reverse_stress(series, loss=loss, kind="terminal", horizon=60, block=10, n_paths=12000, seed=2)
    est = is_probability(series, loss=loss, kind="terminal", horizon=60, block=10, n_paths=3000, seed=3)
    se_bf = math.sqrt(max(bf["prob"] * (1 - bf["prob"]), 1e-12) / bf["n_paths"])
    tol = 3 * math.sqrt(se_bf ** 2 + est["se"] ** 2)
    ok["importance sampling agrees with brute force on a rare terminal loss (within 3 combined SE)"] = (
        0 < bf["prob"] < 0.05 and abs(est["prob"] - bf["prob"]) <= tol)
    ok["importance sampling puts far more paths in the disaster than brute force does"] = (
        est["hit_rate"] > 5 * bf["prob"] and est["ess"] > 50)
    a = reverse_stress(series, 0.25, "mdd", 50, 10, 200, seed=7)
    b = reverse_stress(series, 0.25, "mdd", 50, 10, 200, seed=7)
    ok["seeded: same seed, same answer"] = a == b
    bad = 0
    for args in (([], 0.2), ([0.01, float("nan")], 0.2), ([0.01, -1.0], 0.2), ([0.01, 0.02], 1.5)):
        try:
            reverse_stress(args[0], loss=args[1], horizon=10, block=2, n_paths=5)
        except ValueError:
            bad += 1
    ok["planted bad input (empty, NaN, -100% return, loss outside (0,1)) is rejected"] = bad == 4
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  crash lift {lift_crash}, P(mdd>=30%/100 bars) {rs['prob']:.3f} vs calm {calm_rs['prob']:.3f}; "
          f"P(terminal loss>=35%/60 bars) brute {bf['prob']:.4f} IS {est['prob']:.4f}+-{est['se']:.4f} "
          f"(IS hit rate {est['hit_rate']:.2f})")
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    import argparse
    p = argparse.ArgumentParser(description="reverse stress test (paper-only)")
    p.add_argument("file")
    p.add_argument("--loss", type=float, default=0.30)
    p.add_argument("--kind", choices=["mdd", "terminal"], default="mdd")
    p.add_argument("--horizon", type=int, default=252)
    p.add_argument("--block", type=int, default=20)
    p.add_argument("--paths", type=int, default=4000)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--is", dest="use_is", action="store_true", help="also run the importance-sampled estimate")
    a = p.parse_args(argv)
    xs = []
    with open(a.file, encoding="utf-8") as f:
        for line in f:
            try:
                xs.append(float(line.strip().split(",")[-1]))
            except ValueError:
                continue
    out = {"brute": reverse_stress(xs, a.loss, a.kind, a.horizon, a.block, a.paths, seed=a.seed)}
    if a.use_is:
        out["importance_sampled"] = is_probability(xs, a.loss, a.kind, a.horizon, a.block, a.paths, seed=a.seed)
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
