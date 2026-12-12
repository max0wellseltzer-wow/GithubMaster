"""vol_target.py - causal volatility targeting (pure stdlib).

Scale a return series so its realized volatility lands near a target:
    weight_t = min(cap, target_per_bar / sigma_hat_t)
where sigma_hat_t is estimated ONLY from returns r[0..t-1] (lagged one bar).
The scaled return is weight_t * r_t. Bars before the estimator has warmed up
get weight 0 and are excluded from the stats.

Usage:
    python vol_target.py --selftest
    python vol_target.py returns.txt --target 0.10 --ppy 252 --method ewma --lam 0.94 --cap 3
    (returns.txt: one return per line, or CSV whose last column is the return;
     non-numeric lines such as headers are skipped)

    from vol_target import vol_target, causality_probe
    res = vol_target(returns, target_ann=0.10, periods_per_year=252, method="ewma")
"""
import json
import math
import random
import sys


def _check_returns(r):
    if not isinstance(r, (list, tuple)) or len(r) == 0:
        raise ValueError("returns must be a non-empty list")
    for x in r:
        if not isinstance(x, (int, float)) or not math.isfinite(x):
            raise ValueError("returns must be finite numbers, got %r" % (x,))


def ewma_vol(r, lam=0.94, warmup=20):
    """Causal EWMA vol: out[t] uses r[0..t-1] only. None during warmup."""
    _check_returns(r)
    if not (0.0 < lam < 1.0):
        raise ValueError("lam must be in (0, 1)")
    if warmup < 2:
        raise ValueError("warmup must be >= 2")
    out = [None] * len(r)
    if len(r) <= warmup:
        return out
    var = sum(x * x for x in r[:warmup]) / warmup
    for t in range(warmup, len(r)):
        out[t] = math.sqrt(var)              # built from r[0..t-1]
        var = lam * var + (1.0 - lam) * r[t] * r[t]   # update AFTER use
    return out


def rolling_vol(r, window=20):
    """Causal rolling RMS vol: out[t] uses r[t-window..t-1]. None before window."""
    _check_returns(r)
    if window < 2:
        raise ValueError("window must be >= 2")
    out = [None] * len(r)
    s = sum(x * x for x in r[:window])
    for t in range(window, len(r)):
        out[t] = math.sqrt(s / window)
        s += r[t] * r[t] - r[t - window] * r[t - window]
    return out


def rolling_vol_lookahead(r, window=20):
    """DELIBERATELY WRONG (for tests): includes the same bar r[t]."""
    _check_returns(r)
    out = [None] * len(r)
    for t in range(window - 1, len(r)):
        seg = r[t - window + 1:t + 1]
        out[t] = math.sqrt(sum(x * x for x in seg) / window)
    return out


def _ann_vol(xs, ppy):
    n = len(xs)
    if n < 2:
        return None
    m = sum(xs) / n
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1)) * math.sqrt(ppy)


def vol_target(r, target_ann=0.10, periods_per_year=252, method="ewma",
               lam=0.94, window=20, cap=3.0, vol_fn=None):
    """Return dict with weights, scaled returns and a report.

    vol_fn(r) -> list of sigma (or None) overrides method (used to plant bugs).
    """
    _check_returns(r)
    if target_ann <= 0 or periods_per_year <= 0 or cap <= 0:
        raise ValueError("target_ann, periods_per_year and cap must be > 0")
    if vol_fn is not None:
        sig = vol_fn(r)
    elif method == "ewma":
        sig = ewma_vol(r, lam=lam, warmup=window)
    elif method == "rolling":
        sig = rolling_vol(r, window=window)
    else:
        raise ValueError("method must be 'ewma' or 'rolling'")
    tgt = target_ann / math.sqrt(periods_per_year)
    w = []
    for s in sig:
        if s is None:
            w.append(0.0)
        elif s <= 0:
            w.append(cap)
        else:
            w.append(min(cap, tgt / s))
    live = [t for t, s in enumerate(sig) if s is not None]
    scaled = [w[t] * r[t] for t in range(len(r))]
    scaled_live = [scaled[t] for t in live]
    raw_live = [r[t] for t in live]
    turn = [abs(w[live[i]] - w[live[i - 1]]) for i in range(1, len(live))]
    report = {
        "bars": len(r), "live_bars": len(live),
        "target_ann_vol": target_ann,
        "raw_ann_vol": _ann_vol(raw_live, periods_per_year),
        "scaled_ann_vol": _ann_vol(scaled_live, periods_per_year),
        "mean_weight": (sum(w[t] for t in live) / len(live)) if live else None,
        "max_weight": max((w[t] for t in live), default=None),
        "cap": cap,
        "share_at_cap": (sum(1 for t in live if w[t] >= cap - 1e-12) / len(live)) if live else None,
        "turnover_total": sum(turn),
        "turnover_per_bar": (sum(turn) / len(turn)) if turn else 0.0,
        "turnover_ann": (sum(turn) / len(turn) * periods_per_year) if turn else 0.0,
    }
    return {"weights": w, "scaled": scaled, "report": report}


def causality_probe(vol_fn, r, bumps=(5.0, -5.0), at=None):
    """Return True if vol_fn is causal: changing r[t] must not change sigma[t].

    Bumps bar t (default: last bar) and compares sigma at t.
    """
    t = len(r) - 1 if at is None else at
    base = vol_fn(list(r))[t]
    for b in bumps:
        rr = list(r)
        rr[t] = r[t] * b + 0.05
        s = vol_fn(rr)[t]
        if (base is None) != (s is None):
            return False
        if base is not None and abs(base - s) > 1e-15:
            return False
    return True


def regime_series(n_blocks=8, block_len=250, lo=0.005, hi=0.02, seed=7):
    rng = random.Random(seed)
    out = []
    for b in range(n_blocks):
        sd = lo if b % 2 == 0 else hi
        out.extend(rng.gauss(0.0, sd) for _ in range(block_len))
    return out


def _selftest():
    ok_all = True

    def check(name, cond, detail=""):
        nonlocal ok_all
        print(("PASS " if cond else "FAIL ") + name + (("  " + detail) if detail else ""))
        ok_all = ok_all and bool(cond)

    r = regime_series()
    res = vol_target(r, 0.10, 252, method="ewma", lam=0.94, cap=3.0)
    rep = res["report"]
    check("ewma_hits_target_on_regime_switch",
          abs(rep["scaled_ann_vol"] - 0.10) < 0.015 and abs(rep["raw_ann_vol"] - 0.10) > 0.05,
          "raw %.4f -> scaled %.4f (target 0.10)" % (rep["raw_ann_vol"], rep["scaled_ann_vol"]))

    res2 = vol_target(r, 0.10, 252, method="rolling", window=20, cap=3.0)
    check("rolling_hits_target_on_regime_switch",
          abs(res2["report"]["scaled_ann_vol"] - 0.10) < 0.015,
          "scaled %.4f" % res2["report"]["scaled_ann_vol"])

    causal_ok = causality_probe(lambda x: ewma_vol(x), r) and causality_probe(lambda x: rolling_vol(x), r)
    check("causal_estimators_pass_probe", causal_ok)

    look_flag = not causality_probe(lambda x: rolling_vol_lookahead(x), r)
    resL = vol_target(r, 0.10, 252, vol_fn=lambda x: rolling_vol_lookahead(x, 20), cap=3.0)
    diff = sum(abs(a - b) for a, b in zip(resL["weights"], res2["weights"]))
    check("planted_lookahead_detected_and_differs",
          look_flag and diff > 1.0,
          "probe flagged=%s, sum|dw|=%.2f, lookahead scaled vol %.4f vs causal %.4f"
          % (look_flag, diff, resL["report"]["scaled_ann_vol"], res2["report"]["scaled_ann_vol"]))

    resC = vol_target(r, 0.40, 252, method="ewma", cap=2.0)
    mx = max(resC["weights"])
    check("leverage_cap_respected",
          mx <= 2.0 + 1e-12 and resC["report"]["share_at_cap"] > 0.2,
          "max weight %.4f, share at cap %.3f" % (mx, resC["report"]["share_at_cap"]))

    flat = [0.01 if i % 2 == 0 else -0.01 for i in range(400)]
    resT = vol_target(flat, 0.10, 252, method="ewma", cap=3.0)
    check("constant_vol_gives_zero_turnover",
          resT["report"]["turnover_total"] < 1e-9 and res["report"]["turnover_total"] > 0,
          "flat turnover %.2e, regime turnover/bar %.4f"
          % (resT["report"]["turnover_total"], res["report"]["turnover_per_bar"]))

    bad = 0
    for args in ([], [0.01, float("nan"), 0.02]):
        try:
            vol_target(args)
        except ValueError:
            bad += 1
    try:
        ewma_vol(r, lam=1.5)
    except ValueError:
        bad += 1
    check("planted_bad_input_rejected", bad == 3, "%d/3 raised" % bad)

    warm = vol_target(r, 0.10, 252, method="ewma", window=20)
    check("warmup_bars_zero_weight",
          all(w == 0.0 for w in warm["weights"][:20]) and warm["weights"][20] > 0)

    return ok_all


def _load(path):
    xs = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                xs.append(float(line.split(",")[-1]))
            except ValueError:
                continue
    return xs


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    import argparse
    p = argparse.ArgumentParser(description="causal vol targeting")
    p.add_argument("file")
    p.add_argument("--target", type=float, default=0.10)
    p.add_argument("--ppy", type=float, default=252)
    p.add_argument("--method", choices=["ewma", "rolling"], default="ewma")
    p.add_argument("--lam", type=float, default=0.94)
    p.add_argument("--window", type=int, default=20)
    p.add_argument("--cap", type=float, default=3.0)
    a = p.parse_args(argv)
    res = vol_target(_load(a.file), a.target, a.ppy, a.method, a.lam, a.window, a.cap)
    print(json.dumps(res["report"], indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
