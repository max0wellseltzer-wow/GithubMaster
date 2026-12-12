"""rebalance.py - compare rebalancing policies for a multi-asset portfolio.

Pure stdlib. Input is a return matrix (rows = time bars, cols = assets, simple
returns, each > -1) and target weights (long-only, summing to 1).

Policies
  never                 buy and hold from the target weights
  calendar every=N      trade back to target at the end of every N-th bar
  band b mode=abs|rel   trade when any |w_i - t_i| > b (abs) or > b*t_i (rel)
       to=target|edge   ... either all the way back to target, or the smallest
                        move along the line w -> target that puts every
                        weight back inside its band (the band edge for the
                        worst asset). Edge moves are convex combinations of
                        w and target, so weights still sum to 1.

Accounting (per bar): holdings grow by (1+r_i); weights renormalize; if the
policy trades, turnover = sum_i |w_new_i - w_old_i| (traded notional as a
fraction of wealth, both sides counted) and cost = cost_rate * turnover of
wealth is deducted pro rata (weights unchanged by the deduction - a standard
first-order approximation; the exact self-financing solution differs by
O(cost^2)).

Reference = the always-at-target, cost-free portfolio, whose bar return is
sum_i t_i r_i. Tracking error = sample stdev of (policy net bar return -
reference bar return), per bar (multiply by sqrt(periods/yr) yourself, or
pass --periods).

Usage
  python rebalance.py --selftest
  python rebalance.py --csv rets.csv --targets 0.6,0.3,0.1 --cost 0.001 \
         --every 21 --band 0.05 --mode abs --to target \
         --sweep 0,0.01,0.02,0.05,0.1 [--periods 252]
  python rebalance.py --demo [--seed 1]        synthetic 3-asset example
"""
import csv
import math
import random
import sys

TOL_SUM = 1e-9


class RebalanceError(ValueError):
    pass


# ---------------------------------------------------------------- validation
def validate(returns, targets):
    if not targets:
        raise RebalanceError("targets empty")
    for t in targets:
        if not isinstance(t, (int, float)) or math.isnan(t) or t < 0:
            raise RebalanceError("targets must be finite and >= 0, got %r" % (t,))
    s = sum(targets)
    if abs(s - 1.0) > TOL_SUM:
        raise RebalanceError("targets must sum to 1, sum=%.12g" % s)
    if not returns:
        raise RebalanceError("return matrix empty")
    n = len(targets)
    for k, row in enumerate(returns):
        if len(row) != n:
            raise RebalanceError("ragged row %d: %d cols, expected %d" % (k, len(row), n))
        for r in row:
            if not isinstance(r, (int, float)) or not math.isfinite(r) or r <= -1:
                raise RebalanceError("row %d: bad return %r (need finite, > -1)" % (k, r))


def _policy_check(policy):
    kind = policy.get("kind")
    if kind == "never":
        return
    if kind == "calendar":
        if int(policy.get("every", 0)) < 1:
            raise RebalanceError("calendar every must be >= 1")
        return
    if kind == "band":
        b = policy.get("band")
        if not isinstance(b, (int, float)) or math.isnan(b) or b < 0:
            raise RebalanceError("band must be >= 0, got %r" % (b,))
        if policy.get("mode", "abs") not in ("abs", "rel"):
            raise RebalanceError("mode must be abs or rel")
        if policy.get("to", "target") not in ("target", "edge"):
            raise RebalanceError("to must be target or edge")
        return
    raise RebalanceError("unknown policy kind %r" % (kind,))


def policy_name(p):
    if p["kind"] == "never":
        return "never"
    if p["kind"] == "calendar":
        return "calendar/%d" % p["every"]
    return "band %s %g ->%s" % (p.get("mode", "abs"), p["band"], p.get("to", "target"))


# ---------------------------------------------------------------- core
def _bands(targets, band, mode):
    return [band if mode == "abs" else band * t for t in targets]


def edge_point(w, targets, bands):
    """Smallest alpha in [0,1] with w + alpha*(t-w) inside every band."""
    alpha = 0.0
    for wi, ti, bi in zip(w, targets, bands):
        d = abs(wi - ti)
        if d > bi:
            alpha = max(alpha, 1.0 - bi / d)
    alpha = min(1.0, alpha)
    return [wi + alpha * (ti - wi) for wi, ti in zip(w, targets)]


def simulate(returns, targets, policy, cost=0.0, keep_paths=False):
    validate(returns, targets)
    _policy_check(policy)
    if not (0 <= cost < 1):
        raise RebalanceError("cost must be in [0,1)")
    kind = policy["kind"]
    bands = None
    if kind == "band":
        bands = _bands(targets, policy["band"], policy.get("mode", "abs"))
    to_edge = policy.get("to", "target") == "edge"
    w = list(targets)
    W = 1.0
    n_reb = 0
    turnover = 0.0
    total_cost = 0.0
    max_drift = 0.0
    max_sum_err = 0.0
    diffs = []
    wealth = [1.0]
    events = []  # (turnover_this, turnover_if_full_to_target)
    for k, row in enumerate(returns):
        grown = [wi * (1.0 + r) for wi, r in zip(w, row)]
        g = sum(grown)
        w = [x / g for x in grown]
        W_prev = W
        W *= g
        drift = max(abs(wi - ti) for wi, ti in zip(w, targets))
        max_drift = max(max_drift, drift)
        trade = False
        if kind == "calendar":
            trade = (k + 1) % int(policy["every"]) == 0
        elif kind == "band":
            trade = any(abs(wi - ti) > bi for wi, ti, bi in zip(w, targets, bands))
        if trade:
            new = edge_point(w, targets, bands) if to_edge else list(targets)
            to = sum(abs(a - b) for a, b in zip(new, w))
            full = sum(abs(a - b) for a, b in zip(targets, w))
            events.append((to, full))
            if to > 0:
                n_reb += 1
                turnover += to
                c = cost * to * W
                total_cost += c
                W -= c
            w = new
        max_sum_err = max(max_sum_err, abs(sum(w) - 1.0))
        ref_r = sum(ti * r for ti, r in zip(targets, row))
        diffs.append((W / W_prev - 1.0) - ref_r)
        if keep_paths:
            wealth.append(W)
    m = sum(diffs) / len(diffs)
    te = math.sqrt(sum((d - m) ** 2 for d in diffs) / (len(diffs) - 1)) if len(diffs) > 1 else 0.0
    out = {"policy": policy_name(policy), "rebalances": n_reb, "turnover": turnover,
           "cost": total_cost, "te": te, "final_wealth": W, "max_drift": max_drift,
           "max_sum_err": max_sum_err, "events": events}
    if keep_paths:
        out["wealth"] = wealth
    return out


def reference_wealth(returns, targets):
    """Always-at-target, cost-free wealth path."""
    validate(returns, targets)
    W = 1.0
    path = [W]
    for row in returns:
        W *= 1.0 + sum(t * r for t, r in zip(targets, row))
        path.append(W)
    return path


def buy_and_hold_wealth(returns, targets):
    validate(returns, targets)
    growth = [1.0] * len(targets)
    for row in returns:
        growth = [g * (1.0 + r) for g, r in zip(growth, row)]
    return sum(t * g for t, g in zip(targets, growth))


def compare(returns, targets, policies, cost=0.0):
    return [simulate(returns, targets, p, cost) for p in policies]


def sweep(returns, targets, bands, mode="abs", to="target", cost=0.0):
    return [simulate(returns, targets, {"kind": "band", "band": b, "mode": mode, "to": to}, cost)
            for b in bands]


# ---------------------------------------------------------------- io
def synthetic_returns(n_bars=1000, n_assets=3, seed=1, vol=None, drift=None, corr=0.3):
    rng = random.Random("rebalance/%s" % seed)
    vol = vol or [0.005 + 0.01 * i for i in range(n_assets)]
    drift = drift or [0.0002 + 0.0002 * i for i in range(n_assets)]
    a, b = math.sqrt(corr), math.sqrt(1 - corr)
    out = []
    for _ in range(n_bars):
        f = rng.gauss(0, 1)
        out.append([max(-0.9, drift[i] + vol[i] * (a * f + b * rng.gauss(0, 1))) for i in range(n_assets)])
    return out


def read_csv(path):
    rows = []
    with open(path, newline="") as fh:
        for k, rec in enumerate(csv.reader(fh)):
            if not rec or all(not c.strip() for c in rec):
                continue
            try:
                rows.append([float(c) for c in rec])
            except ValueError:
                if k == 0 and not rows:
                    continue  # header
                raise RebalanceError("non-numeric value in row %d" % k)
    return rows


def format_table(rows, periods=None):
    scale = math.sqrt(periods) if periods else 1.0
    hdr = "%-26s %6s %9s %9s %10s %11s %9s" % ("policy", "rebal", "turnover", "cost", "TE" + ("(ann)" if periods else "/bar"), "final_W", "maxdrift")
    lines = [hdr, "-" * len(hdr)]
    for r in rows:
        lines.append("%-26s %6d %9.4f %9.5f %10.6f %11.6f %9.4f" % (
            r["policy"], r["rebalances"], r["turnover"], r["cost"], r["te"] * scale, r["final_wealth"], r["max_drift"]))
    return "\n".join(lines)


# ---------------------------------------------------------------- selftest
def _selftest():
    results = []

    def check(name, ok, detail):
        results.append(ok)
        print("%s %s  %s" % ("PASS" if ok else "FAIL", name, detail))

    targets = [0.5, 0.3, 0.2]
    R = synthetic_returns(1000, 3, seed="selftest")

    # 1 zero band, zero cost == continuously rebalanced
    sim = simulate(R, targets, {"kind": "band", "band": 0.0}, 0.0, keep_paths=True)
    ref = reference_wealth(R, targets)
    err = max(abs(a / b - 1) for a, b in zip(sim["wealth"], ref))
    check("zero_band_equals_continuous", err < 1e-12, "max rel wealth err %.2e over %d bars, %d rebalances" % (err, len(R), sim["rebalances"]))

    # 2 never == buy and hold computed directly
    nev = simulate(R, targets, {"kind": "never"}, 0.003)
    bh = buy_and_hold_wealth(R, targets)
    e2 = abs(nev["final_wealth"] / bh - 1)
    check("never_equals_buy_and_hold", e2 < 1e-12 and nev["rebalances"] == 0 and nev["cost"] == 0,
          "final %.9f vs direct %.9f (rel err %.1e), 0 trades" % (nev["final_wealth"], bh, e2))

    # 3 sweep monotone: wider band -> fewer rebalances, lower turnover
    bands = [0.0, 0.002, 0.005, 0.01, 0.02, 0.03, 0.05, 0.08, 0.12, 0.2]
    mono_ok = True
    worst = ""
    for mode in ("abs", "rel"):
        for to in ("target", "edge"):
            sw = sweep(R, targets, bands, mode, to, 0.001)
            for a, b in zip(sw, sw[1:]):
                if b["rebalances"] > a["rebalances"] or b["turnover"] > a["turnover"] + 1e-12:
                    mono_ok = False
                    worst = "%s/%s %s -> %s" % (mode, to, a["policy"], b["policy"])
    sw = sweep(R, targets, bands, "abs", "target", 0.001)
    check("sweep_monotone", mono_ok, ("abs->target rebalances %s turnover %.3f->%.3f (4 mode/to combos)" % (
        [r["rebalances"] for r in sw], sw[0]["turnover"], sw[-1]["turnover"])) + (" VIOLATION " + worst if worst else ""))

    # 4 with costs, moderate band vs calendar every bar (net wealth), over many seeds
    wins = 0
    n_seeds = 20
    margins = []
    for s in range(n_seeds):
        Rs = synthetic_returns(500, 3, seed="cmp%d" % s)
        cal = simulate(Rs, targets, {"kind": "calendar", "every": 1}, 0.002)
        bd = simulate(Rs, targets, {"kind": "band", "band": 0.03}, 0.002)
        margins.append(bd["final_wealth"] / cal["final_wealth"] - 1)
        wins += bd["final_wealth"] > cal["final_wealth"]
    margins.sort()
    check("moderate_band_beats_every_bar_with_cost", wins >= 0.8 * n_seeds,
          "band 0.03 beat calendar/1 on net wealth in %d/%d seeds @20bp, median margin %+.4f" % (wins, n_seeds, margins[n_seeds // 2]))

    # 5 edge turnover <= target turnover (per event, and path total)
    ev_ok = True
    n_ev = 0
    tot_edge = tot_tgt = 0.0
    for b in (0.01, 0.03, 0.05):
        e = simulate(R, targets, {"kind": "band", "band": b, "to": "edge"}, 0.001)
        t = simulate(R, targets, {"kind": "band", "band": b, "to": "target"}, 0.001)
        for to, full in e["events"]:
            n_ev += 1
            ev_ok &= to <= full + 1e-15
        tot_edge += e["turnover"]
        tot_tgt += t["turnover"]
    check("edge_turnover_le_target", ev_ok and tot_edge <= tot_tgt,
          "%d edge events each <= full move; path totals edge %.4f vs target %.4f" % (n_ev, tot_edge, tot_tgt))

    # 6 weights always sum to 1
    worst_sum = 0.0
    for p in ({"kind": "never"}, {"kind": "calendar", "every": 7},
              {"kind": "band", "band": 0.02, "to": "edge"}, {"kind": "band", "band": 0.2, "mode": "rel"}):
        worst_sum = max(worst_sum, simulate(R, targets, p, 0.005)["max_sum_err"])
    check("weights_sum_to_one", worst_sum < 1e-12, "max |sum(w)-1| = %.1e across 4 policies x 1000 bars" % worst_sum)

    # 7 planted bad inputs rejected
    bad = [
        ("targets_sum", lambda: simulate(R, [0.5, 0.3, 0.3], {"kind": "never"})),
        ("negative_band", lambda: simulate(R, targets, {"kind": "band", "band": -0.01})),
        ("ragged_row", lambda: simulate(R[:5] + [[0.01, 0.02]] + R[5:10], targets, {"kind": "never"})),
        ("return_le_-1", lambda: simulate([[0.0, -1.0, 0.0]], targets, {"kind": "never"})),
        ("negative_target", lambda: simulate(R, [1.2, -0.2, 0.0], {"kind": "never"})),
        ("calendar_0", lambda: simulate(R, targets, {"kind": "calendar", "every": 0})),
    ]
    rejected = []
    for name, fn in bad:
        try:
            fn()
        except RebalanceError:
            rejected.append(name)
    check("bad_input_rejected", len(rejected) == len(bad), "%d/%d rejected: %s" % (len(rejected), len(bad), ",".join(rejected)))

    # 8 tracking error ordering: zero band TE ~ 0, never has the largest drift
    nev0 = simulate(R, targets, {"kind": "never"}, 0.0)
    z = simulate(R, targets, {"kind": "band", "band": 0.0}, 0.0)
    b5 = simulate(R, targets, {"kind": "band", "band": 0.05}, 0.0)
    check("te_and_drift_ordering", z["te"] < 1e-14 and z["te"] <= b5["te"] <= nev0["te"] and b5["max_drift"] <= nev0["max_drift"],
          "TE/bar zero-band %.1e <= band0.05 %.2e <= never %.2e; maxdrift band %.3f vs never %.3f" % (
              z["te"], b5["te"], nev0["te"], b5["max_drift"], nev0["max_drift"]))

    n_ok = sum(results)
    print("selftest %d/%d" % (n_ok, len(results)))
    return n_ok == len(results)


# ---------------------------------------------------------------- cli
def main(argv):
    if not argv or "--selftest" in argv:
        return 0 if _selftest() else 1
    args = {}
    flags = set()
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("--demo",):
            flags.add(a)
            i += 1
        elif a.startswith("--") and i + 1 < len(argv):
            args[a] = argv[i + 1]
            i += 2
        else:
            print("bad argument %r" % a)
            return 2
    try:
        if "--demo" in flags:
            R = synthetic_returns(1000, 3, seed=args.get("--seed", 1))
            targets = [float(x) for x in args.get("--targets", "0.5,0.3,0.2").split(",")]
        else:
            if "--csv" not in args or "--targets" not in args:
                print(__doc__)
                return 2
            R = read_csv(args["--csv"])
            targets = [float(x) for x in args["--targets"].split(",")]
        cost = float(args.get("--cost", 0.0))
        mode = args.get("--mode", "abs")
        to = args.get("--to", "target")
        periods = float(args["--periods"]) if "--periods" in args else None
        pols = [{"kind": "never"}, {"kind": "calendar", "every": 1}]
        if "--every" in args:
            pols.append({"kind": "calendar", "every": int(args["--every"])})
        band = float(args.get("--band", 0.05))
        pols.append({"kind": "band", "band": band, "mode": mode, "to": "target"})
        pols.append({"kind": "band", "band": band, "mode": mode, "to": "edge"})
        print("%d bars x %d assets, targets %s, cost %g per unit turnover" % (len(R), len(targets), targets, cost))
        print(format_table(compare(R, targets, pols, cost), periods))
        bands = [float(x) for x in args.get("--sweep", "0,0.005,0.01,0.02,0.03,0.05,0.08,0.12").split(",")]
        print("\nband sweep (%s, to %s): cost vs tracking error" % (mode, to))
        print(format_table(sweep(R, targets, bands, mode, to, cost), periods))
    except RebalanceError as e:
        print("error: %s" % e)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
