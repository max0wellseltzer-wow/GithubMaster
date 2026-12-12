"""sizer - one position size (fraction of capital) from a strategy's return history (backs position-sizer).

Four candidate sizes, the final size is the smallest:
  * vol      - causal vol-targeting weight for the NEXT bar (vol-targeting: sigma from past returns only)
  * kelly    - fractional Kelly mu/sigma^2 * fraction (kelly-sizing; 0 when there is no edge)
  * tail     - max_loss / ES_q, so the EVT expected shortfall of the sized position stays inside the
               per-bar loss budget (evt-tail: peaks-over-threshold GPD fit on the losses)
  * leverage - hard cap
It reports which constraint bound and every candidate. Imports the sibling skills' tools; copies none.
Paper-only research tool. Pure stdlib + sibling skills.

    from sizer import size_position
    r = size_position(returns, target_ann=0.10, ppy=252, kelly_fraction=0.5, max_loss=0.02, lev_cap=2.0)
    r["size"], r["binding"], r["candidates"]
    python sizer.py --selftest
    python sizer.py returns.txt [--target 0.10 --ppy 252 --max-loss 0.02 --lev-cap 2 --kelly-frac 0.5]
"""
from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path
from statistics import fmean, stdev

SK = Path(__file__).resolve().parents[1]
for _s in ("vol-targeting", "kelly-sizing", "evt-tail"):
    sys.path.insert(0, str(SK / _s))

from vol_target import vol_target          # noqa: E402
from kelly import kelly_continuous, fractional   # noqa: E402
from evt_tail import pot                   # noqa: E402

sys.path.insert(0, str(SK / "monte-carlo-paths"))
from mc_paths import resample             # noqa: E402


def _max_drawdown(rets, f):
    w = peak = 1.0
    mdd = 0.0
    for r in rets:
        w *= max(0.0, 1.0 + f * r)
        if w > peak:
            peak = w
        elif peak > 0:
            mdd = max(mdd, 1.0 - w / peak)
    return mdd


def size_from_ruin(returns, max_drawdown=0.20, prob=0.05, horizon=252, n_paths=400, method="block", block=20,
                   f_max=10.0, tol=1e-3, seed=0):
    """INVERSE of size_position: the largest position fraction f such that P(max drawdown of the f-scaled path
    exceeds max_drawdown within `horizon` bars) <= prob, over bootstrap paths from monte-carlo-paths' resampler.
    The same paths are reused for every f (common random numbers), then f is found by bisection.
    -> {size, prob_at_size, size_above (smallest f found to breach, within tol), prob_above, binding ('ruin' or
    'f_max'), n_paths, horizon}."""
    r = list(returns)
    if len(r) < 20 or not all(isinstance(x, (int, float)) and math.isfinite(x) for x in r):
        raise ValueError("need >= 20 finite returns")
    if not (0 < max_drawdown < 1 and 0 < prob < 1 and f_max > 0):
        raise ValueError("need 0 < max_drawdown < 1, 0 < prob < 1, f_max > 0")
    rng = random.Random(seed)
    paths = [resample(r, horizon, method, block, rng) for _ in range(n_paths)]

    def p_dd(f):
        return sum(_max_drawdown(p, f) > max_drawdown for p in paths) / n_paths
    lo, hi = 0.0, f_max
    if p_dd(f_max) <= prob:
        lo, hi, binding = f_max, None, "f_max"
    else:
        binding = "ruin"
        while hi - lo > tol * max(lo, tol):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if p_dd(mid) <= prob else (lo, mid)
    return {"size": lo, "prob_at_size": p_dd(lo), "size_above": hi, "prob_above": None if hi is None else p_dd(hi),
            "binding": binding, "n_paths": n_paths, "horizon": horizon}


def size_position(returns, target_ann=0.10, ppy=252, kelly_fraction=0.5, max_loss=0.02, es_q=0.99,
                  threshold_q=0.95, lev_cap=2.0, method="ewma", lam=0.94, window=20):
    """-> {size, binding, candidates{vol,kelly,tail,leverage}, stats{...}}. max_loss is the per-bar
    expected-shortfall budget as a fraction of capital (0.02 = lose at most 2% on an average bad-1% bar)."""
    r = list(returns)
    if len(r) < max(window + 2, 200):
        raise ValueError("need at least max(window+2, 200) returns for vol + tail estimates")
    if not all(isinstance(x, (int, float)) and math.isfinite(x) for x in r):
        raise ValueError("returns must be finite numbers")
    if min(max_loss, lev_cap, kelly_fraction) <= 0:
        raise ValueError("max_loss, lev_cap and kelly_fraction must be > 0")
    # vol: weight at bar t uses r[0..t-1]; appending a placeholder bar gives the next-bar weight from ALL history
    w_vol = vol_target(r + [0.0], target_ann, ppy, method=method, lam=lam, window=window, cap=1e12)["weights"][-1]
    mu, sd = fmean(r), stdev(r)
    w_kelly = fractional(kelly_continuous(mu, sd), kelly_fraction)
    fit = pot([-x for x in r], threshold_q=threshold_q)
    es = fit["es"](es_q)
    w_tail = 0.0 if not math.isfinite(es) else (max_loss / es if es > 0 else math.inf)
    cands = {"vol": w_vol, "kelly": w_kelly, "tail": w_tail, "leverage": lev_cap}
    binding = min(cands, key=lambda k: cands[k])
    size = cands[binding]
    return {"size": size, "binding": binding, "candidates": cands,
            "stats": {"n": len(r), "mean": mu, "sd": sd, "tail_xi": fit["xi"], "es": es, "es_q": es_q,
                      "sized_es": size * es if math.isfinite(es) else math.inf, "max_loss": max_loss}}


def _selftest() -> bool:
    ok = {}
    rng = random.Random("sizer/selftest")
    n, sd = 3000, 0.01
    normal = [0.0004 + rng.gauss(0, sd) for _ in range(n)]
    t_scale = sd / math.sqrt(3.0)                              # Student-t(3) has variance 3 -> same vol as normal
    fat = [0.0004 + t_scale * rng.gauss(0, 1) / math.sqrt(sum(rng.gauss(0, 1) ** 2 for _ in range(3)) / 3)
           for _ in range(n)]
    kw = dict(target_ann=0.10, ppy=252, max_loss=0.020, method="rolling", window=500)
    a, b = size_position(normal, **kw), size_position(fat, **kw)
    w_th = 0.10 / math.sqrt(252) / sd
    ok["normal series: vol-target binds near target/sigma (0.63)"] = (a["binding"] == "vol"
                                                                     and abs(a["size"] / w_th - 1) < 0.15)
    ok["planted fat tail (equal vol): sized smaller, tail cap binding"] = (b["binding"] == "tail"
                                                                         and b["size"] < 0.95 * a["size"])
    ok["tail-bound size keeps EVT ES at the loss budget"] = abs(b["stats"]["sized_es"] - 0.020) < 1e-9
    half = size_position(fat, **{**kw, "max_loss": 0.010})
    ok["halving the loss budget halves the tail cap"] = abs(half["candidates"]["tail"] / b["candidates"]["tail"]
                                                            - 0.5) < 1e-9
    loser = [x - 0.002 for x in normal]
    c = size_position(loser, **kw)
    ok["no edge (mu < 0): Kelly binds at size 0"] = c["binding"] == "kelly" and c["size"] == 0.0
    quiet = [0.0002 + rng.gauss(0, 0.001) for _ in range(n)]
    d = size_position(quiet, **{**kw, "lev_cap": 1.5})
    ok["very low vol: hard leverage cap binds"] = d["binding"] == "leverage" and d["size"] == 1.5
    ok["final size = min of the reported candidates"] = all(x["size"] == min(x["candidates"].values())
                                                            for x in (a, b, c, d))
    bad = 0
    for args in (normal[:50], normal[:-1] + [float("nan")]):
        try:
            size_position(args)
        except ValueError:
            bad += 1
    ok["planted bad input (too short / NaN) rejected"] = bad == 2
    sr = size_from_ruin(normal[:1000], max_drawdown=0.20, prob=0.05, horizon=126, n_paths=200)
    sr2 = size_from_ruin(fat[:1000], max_drawdown=0.10, prob=0.05, horizon=126, n_paths=200)
    ok["size_from_ruin: P(DD > 20%) <= 5% at the size, breached just above it; a tighter budget sizes smaller"] = (
        sr["binding"] == "ruin" and sr["prob_at_size"] <= 0.05 < sr["prob_above"]
        and sr["size_above"] <= sr["size"] * 1.002 and sr2["size"] < sr["size"])
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  normal: size {a['size']:.3f} ({a['binding']}) ES99 {a['stats']['es']:.4f}; fat t(3): size "
          f"{b['size']:.3f} ({b['binding']}) ES99 {b['stats']['es']:.4f} xi {b['stats']['tail_xi']:.2f}")
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    import argparse
    p = argparse.ArgumentParser(description="position size from a return history (paper-only)")
    p.add_argument("file")
    p.add_argument("--target", type=float, default=0.10)
    p.add_argument("--ppy", type=float, default=252)
    p.add_argument("--max-loss", type=float, default=0.02)
    p.add_argument("--lev-cap", type=float, default=2.0)
    p.add_argument("--kelly-frac", type=float, default=0.5)
    a = p.parse_args(argv)
    xs = []
    with open(a.file, encoding="utf-8") as f:
        for line in f:
            try:
                xs.append(float(line.strip().split(",")[-1]))
            except ValueError:
                continue
    res = size_position(xs, a.target, a.ppy, a.kelly_frac, a.max_loss, lev_cap=a.lev_cap)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
