"""rot_latency.py - if this edge died tomorrow, how many days until the monitor would say so?

Take a real per-period return series of a strategy or screen (its edge = the series mean). Many times over: pick a
death date d at random (after --warmup, leaving --horizon periods), remove the edge from d on (subtract the mean,
keep the noise), run the monitor over the whole series and record:
  latency  first alarm at or after d, minus d                     (median, IQR, p90 over the trials)
  miss     no alarm within --horizon periods after d
  early    an alarm already fired between warmup and d (a false alarm on the living edge)
Monitors (each returns an alarm flag per period):
  rolling  alarm when the mean of the last --window returns is <= --threshold (default 0)
  cusum    one-sided CUSUM for a fall from the warmup mean: S = max(0, S + (mu0 - r) - k); alarm when S > h
           (k = --k sd, h = --h sd, sd and mu0 from the warmup)
  FILE.py:func  your own: func(returns: list[float]) -> list[bool] of the same length

    python rot_latency.py returns.txt [--column ret] [--monitor rolling --window 60] [--trials 300] [--seed 7]
          [--warmup 120] [--horizon 250] [--period-days 1]
    python rot_latency.py --selftest

Input: one number per line, or a CSV with --column. Seeded and deterministic. Exit 0 always on success
(it is a measurement), 2 bad input.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import random
import statistics
import sys
from pathlib import Path


def rolling_monitor(window=60, threshold=0.0):
    def mon(r):
        out, s = [], 0.0
        for i, x in enumerate(r):
            s += x
            if i >= window:
                s -= r[i - window]
            out.append(i >= window - 1 and s / window <= threshold)
        return out
    return mon


def cusum_monitor(warmup=120, k=0.5, h=5.0):
    def mon(r):
        base = r[:warmup]
        mu0, sd = statistics.fmean(base), statistics.pstdev(base) or 1e-12
        out, S = [], 0.0
        for i, x in enumerate(r):
            if i < warmup:
                out.append(False)
                continue
            S = max(0.0, S + (mu0 - x) - k * sd)
            out.append(S > h * sd)
        return out
    return mon


def quantile(xs, q):
    xs = sorted(xs)
    if not xs:
        return None
    pos = q * (len(xs) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)


def simulate(returns, monitor, trials=300, warmup=120, horizon=250, seed=7):
    """Pure core: returns dict with latencies (periods), misses, early alarms, baseline alarm share."""
    n = len(returns)
    if n < warmup + horizon + 1:
        raise ValueError(f"series of {n} is shorter than warmup {warmup} + horizon {horizon} + 1")
    edge = statistics.fmean(returns)
    rng = random.Random(seed)
    lat, miss, early = [], 0, 0
    for _ in range(trials):
        d = rng.randrange(warmup, n - horizon)
        dead = returns[:d] + [x - edge for x in returns[d:]]
        flags = monitor(dead)
        if len(flags) != n:
            raise ValueError("monitor must return one flag per period")
        if any(flags[warmup:d]):
            early += 1
        hit = next((i for i in range(d, d + horizon) if flags[i]), None)
        if hit is None:
            miss += 1
        else:
            lat.append(hit - d)
    alive = monitor(list(returns))
    base = sum(alive[warmup:]) / max(1, n - warmup)
    return {"edge_per_period": edge, "trials": trials, "latencies": lat, "misses": miss, "early_alarms": early,
            "baseline_alarm_share": base}


def summary(res, period_days=1.0):
    lat = res["latencies"]
    f = (lambda v: None if v is None else round(v * period_days, 2))
    return {"median": f(quantile(lat, 0.5)), "q25": f(quantile(lat, 0.25)), "q75": f(quantile(lat, 0.75)),
            "p90": f(quantile(lat, 0.9)), "miss_rate": res["misses"] / res["trials"],
            "early_alarm_rate": res["early_alarms"] / res["trials"],
            "baseline_alarm_share": res["baseline_alarm_share"], "edge_per_period": res["edge_per_period"]}


def load_returns(path, column=None):
    text = Path(path).read_text(encoding="utf-8-sig")
    if column:
        rows = csv.DictReader(text.splitlines())
        return [float(r[column]) for r in rows if r.get(column, "").strip()]
    return [float(l) for l in text.splitlines() if l.strip() and not l.lstrip().startswith("#")]


def load_monitor(spec, a):
    if spec == "rolling":
        return rolling_monitor(a.window, a.threshold)
    if spec == "cusum":
        return cusum_monitor(a.warmup, a.k, a.h)
    path, _, func = spec.rpartition(":")
    if not path or not Path(path).is_file():
        raise ValueError(f"monitor {spec!r}: use rolling, cusum or FILE.py:func")
    sp = importlib.util.spec_from_file_location("user_monitor", path)
    mod = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(mod)
    return getattr(mod, func)


def _selftest() -> int:
    import tempfile
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    rng = random.Random(1)
    strong = [0.01 + rng.gauss(0, 0.002) for _ in range(800)]     # edge 5 sd per period: death is obvious
    res = simulate(strong, rolling_monitor(20, 0.0), trials=60, warmup=100, horizon=200, seed=3)
    s = summary(res)
    check("strong edge: no misses", res["misses"] == 0)
    # a mean-<=-0 rule needs the whole window past death: first chance is d + window - 1
    check("strong edge: latency about one window (19)", s["median"] == 19 and s["q25"] >= 19)
    check("strong edge: no early alarms on the living edge", res["early_alarms"] == 0)
    weak = [0.001 + rng.gauss(0, 0.02) for _ in range(800)]
    w = summary(simulate(weak, rolling_monitor(20, 0.0), trials=60, warmup=100, horizon=200, seed=3))
    check("weak edge: early alarms frequent (noise trips it)", w["early_alarm_rate"] > 0.5)
    check("weak edge: baseline alarm share high", w["baseline_alarm_share"] > 0.3)
    c = summary(simulate(strong, cusum_monitor(100, 0.5, 5.0), trials=60, warmup=100, horizon=200, seed=3))
    check("cusum on strong edge fires within a few periods", c["median"] is not None and c["median"] <= 3
          and c["miss_rate"] == 0)
    never = simulate(strong, lambda r: [False] * len(r), trials=20, warmup=100, horizon=200, seed=3)
    check("a monitor that never fires misses every death", never["misses"] == 20 and never["latencies"] == [])
    always = simulate(strong, lambda r: [True] * len(r), trials=20, warmup=100, horizon=200, seed=3)
    check("an always-on monitor has latency 0 and early alarms", set(always["latencies"]) == {0}
          and always["early_alarms"] == 20)
    check("period-days scales latency", summary(res, 7)["median"] == round(quantile(res["latencies"], 0.5) * 7, 2))
    check("quantile interpolates", quantile([0, 10], 0.25) == 2.5 and quantile([5], 0.9) == 5)
    check("deterministic with a seed", simulate(strong, rolling_monitor(20), 30, 100, 200, 9)["latencies"]
          == simulate(strong, rolling_monitor(20), 30, 100, 200, 9)["latencies"])
    try:
        simulate(strong[:300], rolling_monitor(20), 5, 100, 200)
        check("refuses a too-short series with a teaching message", False)
    except ValueError as e:
        check("refuses a too-short series with a teaching message", "shorter than" in str(e))
    check("rolling flags start once the window is full", rolling_monitor(3, 0.0)([-1, -1, -1, 1, 5])
          == [False, False, True, True, False])
    late = simulate(strong, lambda r: [i == len(r) - 1 for i in range(len(r))], 20, 100, 200, 3)
    check("an alarm after the horizon is a miss", late["misses"] == 20)
    with tempfile.TemporaryDirectory() as td:
        m = Path(td) / "mon.py"
        m.write_text("def lag5(r):\n    return [i >= 5 and sum(r[i-5:i]) < 0 for i in range(len(r))]\n",
                     encoding="utf-8")

        class A:
            window, threshold, warmup, k, h = 20, 0.0, 100, 0.5, 5.0
        mon = load_monitor(f"{m}:lag5", A)
        check("plug-in monitor from FILE.py:func", simulate(strong, mon, 10, 100, 200, 1)["misses"] == 0)
    print("SELFTEST", "OK" if ok else "FAILED")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("returns", nargs="?")
    ap.add_argument("--column")
    ap.add_argument("--monitor", default="rolling")
    ap.add_argument("--window", type=int, default=60)
    ap.add_argument("--threshold", type=float, default=0.0)
    ap.add_argument("--k", type=float, default=0.5)
    ap.add_argument("--h", type=float, default=5.0)
    ap.add_argument("--trials", type=int, default=300)
    ap.add_argument("--warmup", type=int, default=120)
    ap.add_argument("--horizon", type=int, default=250)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--period-days", type=float, default=1.0)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    if not a.returns:
        ap.error("returns file required")
    try:
        r = load_returns(a.returns, a.column)
        s = summary(simulate(r, load_monitor(a.monitor, a), a.trials, a.warmup, a.horizon, a.seed), a.period_days)
    except (ValueError, OSError, KeyError, AttributeError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(s))
    else:
        print(f"monitor {a.monitor} on {len(r)} periods, edge {s['edge_per_period']:.5g}/period, {a.trials} simulated deaths")
        print(f"  latency (days): median {s['median']}  IQR {s['q25']}-{s['q75']}  p90 {s['p90']}")
        print(f"  missed within {a.horizon} periods: {s['miss_rate']:.0%}   early alarm while alive: "
              f"{s['early_alarm_rate']:.0%}   alarm share on the real series: {s['baseline_alarm_share']:.0%}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
