"""ic_decay - information coefficient (Spearman rank IC) of a signal vs forward returns at horizons 1..H
(backs the ic-decay skill).

Alignment contract (the whole point): signal[t] is known at the END of bar t; returns[t] is the return
realised DURING bar t (close t-1 -> close t). The forward return at horizon h is built only from bars
strictly after t:
    kind="cumulative": fwd_h[t] = returns[t+1] + ... + returns[t+h]   (log returns add)
    kind="marginal":   fwd_h[t] = returns[t+h]                         (the bar h steps ahead only)
Use "marginal" for a clean decay curve (when does the information arrive?), "cumulative" for "what does
holding h bars earn?".

    from ic_decay import ts_ic_curve, cs_ic_curve, causality_check, spearman
    ts_ic_curve(signal, returns, H=10, kind="marginal")            # one asset, IC over time
    cs_ic_curve(signal_panel, returns_panel, H=5, nonoverlap=True)  # panel[t][i], IC per date, averaged
    causality_check(signal, returns)                                # look-ahead smell test
    python ic_decay.py --selftest
    python ic_decay.py --csv data.csv --signal SIG --ret RET [--H 10] [--marginal] [--nonoverlap]

Overlap warning: with kind="cumulative" and h>1, consecutive forward returns share h-1 bars, so the
per-date ICs are NOT independent. The naive t-stat is then overstated (roughly by sqrt(h)). This tool
reports a Newey-West t-stat (h-1 lags) next to the naive one, and nonoverlap=True samples every h-th date.
"""
from __future__ import annotations

import csv
import math
import random
import sys
from pathlib import Path


# ---------------------------------------------------------------- ranks and correlation
# rank (average ranks, 1-based), pearson and spearman (None on n < 3 or a constant input) live in the
# shared rank-stats skill; re-exported here so `from ic_decay import rank, spearman` keeps working.

sys.dont_write_bytecode = True                      # importing a sibling must not leave __pycache__ in its folder
SK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SK / "rank-stats"))

from rank_stats import pearson, rank, spearman      # noqa: E402,F401


# ---------------------------------------------------------------- forward returns

def _ok(v):
    return v is not None and not (isinstance(v, float) and math.isnan(v))


def forward_returns(returns, h, kind="cumulative"):
    """fwd[t] built from returns[t+1..t+h] only (strictly future); None where not available."""
    if h < 1:
        raise ValueError("horizon must be >= 1 (h=0 would be the same bar, not a forecast)")
    if kind not in ("cumulative", "marginal"):
        raise ValueError("kind must be 'cumulative' or 'marginal'")
    n = len(returns)
    out = [None] * n
    for t in range(n - h):
        if kind == "marginal":
            v = returns[t + h]
            out[t] = v if _ok(v) else None
        else:
            seg = returns[t + 1:t + h + 1]
            out[t] = sum(seg) if all(_ok(v) for v in seg) else None
    return out


# ---------------------------------------------------------------- summaries

def _peak_and_half_life(curve):
    """curve: list of (h, ic). Peak = largest |ic|; half-life = first h after the peak where |ic| falls to
    half the peak, linearly interpolated. None if it never falls that far within H."""
    pts = [(h, ic) for h, ic in curve if ic is not None]
    if not pts:
        return None, None, None
    hp, icp = max(pts, key=lambda p: abs(p[1]))
    half = abs(icp) / 2.0
    prev_h, prev_v = hp, abs(icp)
    for h, ic in pts:
        if h <= hp:
            continue
        v = abs(ic) if ic * icp > 0 else 0.0          # a sign flip counts as fully decayed
        if v <= half:
            if prev_v == v:
                return hp, icp, float(h)
            return hp, icp, prev_h + (prev_v - half) / (prev_v - v) * (h - prev_h)
        prev_h, prev_v = h, v
    return hp, icp, None


def _newey_west_t(xs, lags):
    n = len(xs)
    if n < 3:
        return None
    m = sum(xs) / n
    d = [x - m for x in xs]
    g0 = sum(v * v for v in d) / n
    s = g0
    for L in range(1, min(lags, n - 1) + 1):
        g = sum(d[i] * d[i - L] for i in range(L, n)) / n
        s += 2.0 * (1.0 - L / (lags + 1.0)) * g
    if s <= 0:
        return None
    return m / math.sqrt(s / n)


# ---------------------------------------------------------------- time-series IC

def ts_ic_curve(signal, returns, H=10, kind="cumulative", nonoverlap=False):
    """One asset: Spearman IC of signal[t] vs forward return at each horizon 1..H.
    t_stat uses the effective sample size (n/h when cumulative and overlapping)."""
    if len(signal) != len(returns):
        raise ValueError(f"length mismatch: signal {len(signal)} vs returns {len(returns)}")
    if H < 1:
        raise ValueError("H must be >= 1")
    rows = []
    for h in range(1, H + 1):
        fwd = forward_returns(returns, h, kind)
        step = h if (nonoverlap and kind == "cumulative") else 1
        xs, ys = [], []
        for t in range(0, len(signal), step):
            if _ok(signal[t]) and fwd[t] is not None:
                xs.append(signal[t])
                ys.append(fwd[t])
        ic = spearman(xs, ys) if len(xs) >= 3 else None
        overlapping = kind == "cumulative" and h > 1 and not nonoverlap
        n_eff = len(xs) / h if overlapping else len(xs)
        t = None
        if ic is not None and n_eff > 2 and abs(ic) < 1:
            t = ic * math.sqrt((n_eff - 2) / (1 - ic * ic))
        rows.append({"h": h, "ic": ic, "n": len(xs), "n_eff": n_eff, "t": t, "overlapping": overlapping})
    hp, icp, hl = _peak_and_half_life([(r["h"], r["ic"]) for r in rows])
    return {"rows": rows, "peak_h": hp, "peak_ic": icp, "half_life": hl, "kind": kind}


# ---------------------------------------------------------------- cross-sectional IC

def cs_ic_curve(signal_panel, returns_panel, H=5, kind="cumulative", nonoverlap=False, min_assets=5):
    """Panel data: signal_panel[t][i], returns_panel[t][i] (None = missing). For each horizon, one Spearman
    IC across assets per date, then mean IC, its naive t-stat (mean / (sd/sqrt(dates))) and a Newey-West
    t-stat with h-1 lags. Overlapping cumulative horizons make the date ICs dependent: trust t_nw, or use
    nonoverlap=True (every h-th date)."""
    T = len(signal_panel)
    if T != len(returns_panel):
        raise ValueError(f"length mismatch: {T} signal dates vs {len(returns_panel)} return dates")
    if T == 0:
        raise ValueError("empty panel")
    width = len(signal_panel[0])
    for t in range(T):
        if len(signal_panel[t]) != width or len(returns_panel[t]) != width:
            raise ValueError(f"ragged panel at date {t}: every row needs {width} assets")
    rows = []
    for h in range(1, H + 1):
        step = h if (nonoverlap and kind == "cumulative") else 1
        ics = []
        for t in range(0, T - h, step):
            xs, ys = [], []
            for i in range(width):
                s = signal_panel[t][i]
                if not _ok(s):
                    continue
                if kind == "marginal":
                    seg = [returns_panel[t + h][i]]
                else:
                    seg = [returns_panel[k][i] for k in range(t + 1, t + h + 1)]
                if all(_ok(v) for v in seg):
                    xs.append(s)
                    ys.append(sum(seg))
            if len(xs) >= min_assets:
                ic = spearman(xs, ys)
                if ic is not None:
                    ics.append(ic)
        n = len(ics)
        mean = sum(ics) / n if n else None
        sd = math.sqrt(sum((x - mean) ** 2 for x in ics) / (n - 1)) if n > 1 else None
        t_naive = mean / (sd / math.sqrt(n)) if (sd and sd > 0) else None
        overlapping = kind == "cumulative" and h > 1 and not nonoverlap
        t_nw = _newey_west_t(ics, h - 1) if overlapping else t_naive
        rows.append({"h": h, "ic": mean, "sd": sd, "dates": n, "t": t_naive, "t_nw": t_nw,
                     "ir": (mean / sd if sd else None), "overlapping": overlapping})
    hp, icp, hl = _peak_and_half_life([(r["h"], r["ic"]) for r in rows])
    return {"rows": rows, "peak_h": hp, "peak_ic": icp, "half_life": hl, "kind": kind}


# ---------------------------------------------------------------- causality smell test

def causality_check(signal, returns, implausible=0.3):
    """Look-ahead smell test for one asset. Reports:
      ic_same_bar  signal[t] vs returns[t]  (legit only if signal is computed AFTER the bar closes)
      ic_next      signal[t] vs returns[t+1] (the first real forecast)
      ic_delayed   signal[t-1] vs returns[t+1] (act one bar late)
    Flags: 'implausible' when |ic_next| > `implausible` (real daily ICs are ~0.01-0.1; a near-1 IC means the
    signal was built from the bar it claims to predict), and 'collapses_on_delay' when a strong next-bar IC
    nearly vanishes after a one-bar delay (typical of a leak; also of a genuinely one-bar signal, so this
    one is a prompt to inspect, not a verdict)."""
    if len(signal) != len(returns):
        raise ValueError(f"length mismatch: signal {len(signal)} vs returns {len(returns)}")
    n = len(signal)

    def ic(pairs):
        xs = [a for a, b in pairs if _ok(a) and _ok(b)]
        ys = [b for a, b in pairs if _ok(a) and _ok(b)]
        return spearman(xs, ys) if len(xs) >= 3 else None

    ic0 = ic([(signal[t], returns[t]) for t in range(n)])
    ic1 = ic([(signal[t], returns[t + 1]) for t in range(n - 1)])
    icd = ic([(signal[t - 1], returns[t + 1]) for t in range(1, n - 1)])
    flags = []
    if ic1 is not None and abs(ic1) > implausible:
        flags.append("implausible")
    if ic1 is not None and abs(ic1) > 0.2 and (icd is None or abs(icd) < 0.25 * abs(ic1)):
        flags.append("collapses_on_delay")
    return {"ic_same_bar": ic0, "ic_next": ic1, "ic_delayed": icd, "flags": flags,
            "suspect": "implausible" in flags}


# ---------------------------------------------------------------- selftest

def _decaying_world(n, phi, c, seed):
    """Latent AR(1) factor f (unit variance); returns[t] = c*f[t-1] + N(0,1). So signal f[t] predicts
    returns[t+k] with correlation c*phi^(k-1)/sqrt(1+c^2): a known geometric decay."""
    rng = random.Random(seed)
    f = [0.0] * n
    f[0] = rng.gauss(0, 1)
    s = math.sqrt(1 - phi * phi)
    for t in range(1, n):
        f[t] = phi * f[t - 1] + s * rng.gauss(0, 1)
    r = [rng.gauss(0, 1)] + [c * f[t - 1] + rng.gauss(0, 1) for t in range(1, n)]
    return f, r


def _selftest() -> bool:
    ok = {}
    note = {}

    # 1 decaying signal -> decaying curve, half-life near theory
    phi, c = 0.8, 0.25
    f, r = _decaying_world(20000, phi, c, seed=7)
    cur = ts_ic_curve(f, r, H=10, kind="marginal")
    ics = [row["ic"] for row in cur["rows"]]
    theory_hl = 1 + math.log(0.5) / math.log(phi)
    mono = all(ics[k] > ics[k + 2] for k in range(len(ics) - 2))
    ok["decaying signal recovers a decaying IC curve"] = cur["peak_h"] == 1 and mono and ics[0] > 0.15
    note["decaying signal recovers a decaying IC curve"] = (
        "IC h1..5 = " + ", ".join(f"{v:.3f}" for v in ics[:5]) + f", peak h={cur['peak_h']}")
    hl = cur["half_life"]
    ok["half-life near theory"] = hl is not None and abs(hl - theory_hl) < 1.0
    note["half-life near theory"] = f"half-life {hl if hl is None else round(hl, 2)} vs theory {theory_hl:.2f}"

    # 2 forward returns are strictly future
    rr = [0.01 * k for k in range(10)]
    fm = forward_returns(rr, 1, "marginal")
    fc = forward_returns(rr, 3, "cumulative")
    ok["forward returns use bars t+1..t+h only"] = (
        fm[0] == rr[1] and abs(fc[2] - (rr[3] + rr[4] + rr[5])) < 1e-12 and fc[7] is None and fm[9] is None)
    note["forward returns use bars t+1..t+h only"] = f"fwd1[0]={fm[0]}, fwd3[2]={fc[2]:.2f}"

    # 3 planted look-ahead: signal[t] = the very return it predicts (returns[t+1])
    rng = random.Random(3)
    r2 = [rng.gauss(0, 1) for _ in range(3000)]
    leak = r2[1:] + [0.0]
    cc = causality_check(leak, r2)
    honest = causality_check(f, r)
    ok["planted look-ahead signal is flagged"] = cc["suspect"] and not honest["suspect"]
    note["planted look-ahead signal is flagged"] = (
        f"leak IC_next={cc['ic_next']:.3f} delayed={cc['ic_delayed']:.3f} flags={cc['flags']}; "
        f"honest IC_next={honest['ic_next']:.3f} flags={honest['flags']}")

    # 4 pure noise, cross-sectional: IC ~ 0, not significant
    rng = random.Random(11)
    T, N = 300, 50
    sig = [[rng.gauss(0, 1) for _ in range(N)] for _ in range(T)]
    ret = [[rng.gauss(0, 1) for _ in range(N)] for _ in range(T)]
    cn = cs_ic_curve(sig, ret, H=3)
    r1 = cn["rows"][0]
    ok["noise signal: IC ~ 0 and not significant"] = abs(r1["ic"]) < 0.02 and abs(r1["t"]) < 2.58
    note["noise signal: IC ~ 0 and not significant"] = f"mean IC {r1['ic']:+.4f}, t {r1['t']:+.2f}, {r1['dates']} dates"

    # 5 real cross-sectional signal is significant; nonoverlap thins the dates
    ret2 = [[0.0] * N] + [[0.3 * sig[t - 1][i] + rng.gauss(0, 1) for i in range(N)] for t in range(1, T)]
    cs = cs_ic_curve(sig, ret2, H=3)
    csn = cs_ic_curve(sig, ret2, H=3, nonoverlap=True)
    ok["cross-sectional signal significant; nonoverlap samples every h-th date"] = (
        cs["rows"][0]["t"] > 5 and csn["rows"][2]["dates"] <= cs["rows"][2]["dates"] // 3 + 1
        and cs["rows"][2]["overlapping"] and not csn["rows"][2]["overlapping"])
    note["cross-sectional signal significant; nonoverlap samples every h-th date"] = (
        f"h1 IC {cs['rows'][0]['ic']:.3f} t {cs['rows'][0]['t']:.1f}; h3 dates {cs['rows'][2]['dates']} -> "
        f"{csn['rows'][2]['dates']}, h3 t naive {cs['rows'][2]['t']:.1f} vs NW {cs['rows'][2]['t_nw']:.1f}")

    # 6 ties in Spearman ranks
    rk = rank([1, 2, 2, 3])
    rho = spearman([1, 2, 2, 3], [1, 2, 3, 4])
    ok["ties get average ranks in Spearman"] = (rk == [1.0, 2.5, 2.5, 4.0] and abs(rho - 4.5 / math.sqrt(22.5)) < 1e-12
                                                and spearman([5, 5, 5, 5], [1, 2, 3, 4]) is None)
    note["ties get average ranks in Spearman"] = f"ranks {rk}, rho {rho:.4f}, constant -> None"

    # 7 bad input rejected
    rejected = 0
    for bad in (lambda: ts_ic_curve([1, 2, 3], [1, 2]), lambda: spearman([1, 2], [1]),
                lambda: cs_ic_curve([[1, 2]], [[1, 2], [3, 4]]), lambda: forward_returns([1, 2], 0)):
        try:
            bad()
        except ValueError:
            rejected += 1
    ok["planted bad input (length mismatch, h=0) is rejected"] = rejected == 4
    note["planted bad input (length mismatch, h=0) is rejected"] = f"{rejected}/4 raised ValueError"

    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k + "  (" + note[k] + ")")
    print(f"  {sum(ok.values())}/{len(ok)} checks passed")
    return all(ok.values())


# ---------------------------------------------------------------- CLI

def _print_curve(cur):
    print(f"kind={cur['kind']}  peak h={cur['peak_h']}  peak IC={cur['peak_ic']}  half-life={cur['half_life']}")
    for row in cur["rows"]:
        ic = "None" if row["ic"] is None else f"{row['ic']:+.4f}"
        t = "None" if row["t"] is None else f"{row['t']:+.2f}"
        print(f"  h={row['h']:>3}  IC={ic}  t={t}  n={row['n']}" + ("  (overlapping)" if row["overlapping"] else ""))


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    args = {"--H": "10"}
    flags = set()
    i = 0
    while i < len(argv):
        if argv[i] in ("--marginal", "--nonoverlap"):
            flags.add(argv[i])
            i += 1
        elif argv[i] in ("--csv", "--signal", "--ret", "--H") and i + 1 < len(argv):
            args[argv[i]] = argv[i + 1]
            i += 2
        else:
            print(__doc__)
            return 2
    if not all(k in args for k in ("--csv", "--signal", "--ret")):
        print(__doc__)
        return 2
    sig, ret = [], []
    with open(args["--csv"], newline="") as fh:
        for row in csv.DictReader(fh):
            def num(v):
                try:
                    return float(v)
                except (TypeError, ValueError):
                    return None
            sig.append(num(row.get(args["--signal"])))
            ret.append(num(row.get(args["--ret"])))
    kind = "marginal" if "--marginal" in flags else "cumulative"
    _print_curve(ts_ic_curve(sig, ret, int(args["--H"]), kind, "--nonoverlap" in flags))
    cc = causality_check(sig, ret)
    print(f"causality: same-bar {cc['ic_same_bar']}, next {cc['ic_next']}, delayed {cc['ic_delayed']}, flags {cc['flags']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
