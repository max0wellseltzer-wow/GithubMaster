"""vet - vet one or many candidate signals against forward returns in one call (backs signal-vetting).

Combines, by importing the sibling skill tools (no copied code):
  ic-decay       (ic_decay.ts_ic_curve, forward_returns) -> Spearman IC at horizons 1..H, peak and half-life
  hac-regression (hac_regression.ols)                    -> forward return at test_h on the signal, Newey-West t / p
  fdr-control    (fdr.benjamini_hochberg)                -> BH false-discovery control across ALL signals at q

Alignment (from ic-decay): signal[t] is known at the END of bar t; returns[t] is the return realised during bar t.
The test target is the CUMULATIVE forward return returns[t+1..t+test_h]; those windows overlap, so the HAC
lags are max(test_h - 1, Newey-West plug-in). test_h is fixed in advance - picking each signal's best horizon
would be a hidden extra search. A survivor is a candidate for forward-score, not a tradable edge.

    from vet import vet
    res = vet({"mom": mom, "rev": rev, ...}, returns, H=10, test_h=1, q=0.10)
    res["rows"]       # per signal: ic_by_h, peak_h, peak_ic, half_life, slope, t_hac, p_hac, survives
    res["survivors"]  # names surviving BH at q
    python vet.py --selftest
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True                      # importing siblings must not leave __pycache__ in their folders
SK = Path(__file__).resolve().parents[1]
for _s in ("ic-decay", "hac-regression", "fdr-control"):
    sys.path.insert(0, str(SK / _s))

from ic_decay import ts_ic_curve, forward_returns  # noqa: E402
from hac_regression import ols                      # noqa: E402
from fdr import benjamini_hochberg                  # noqa: E402


def _ok(v):
    return v is not None and not (isinstance(v, float) and math.isnan(v))


def vet(signals, returns, H=10, test_h=1, q=0.10, ic_kind="marginal") -> dict:
    """signals: {name: list aligned with returns}. Returns {rows, survivors, q, test_h, m}."""
    if isinstance(signals, (list, tuple)):
        signals = {f"s{i}": s for i, s in enumerate(signals)}
    if not signals:
        raise ValueError("need at least one signal")
    if not 1 <= test_h <= H:
        raise ValueError("test_h must be in 1..H")
    fwd = forward_returns(returns, test_h, "cumulative")
    rows = []
    for name, sig in signals.items():
        if len(sig) != len(returns):
            raise ValueError(f"signal {name!r} has length {len(sig)}, returns have {len(returns)}")
        cur = ts_ic_curve(sig, returns, H=H, kind=ic_kind)
        pairs = [(s, f) for s, f in zip(sig, fwd) if _ok(s) and f is not None]
        n = len(pairs)
        lags = max(test_h - 1, int(4 * (n / 100) ** (2 / 9)))
        fit = ols([f for _, f in pairs], [[s for s, _ in pairs]], lags=lags)
        rows.append({"name": name, "n": n, "ic_by_h": {r["h"]: r["ic"] for r in cur["rows"]},
                     "peak_h": cur["peak_h"], "peak_ic": cur["peak_ic"], "half_life": cur["half_life"],
                     "test_h": test_h, "lags": fit["lags"], "slope": fit["coef"][1],
                     "t_hac": fit["t_hac"][1], "p_hac": fit["p_hac"][1]})
    keep = benjamini_hochberg([r["p_hac"] for r in rows], q=q)
    for r, k in zip(rows, keep):
        r["survives"] = k
    rows.sort(key=lambda r: r["p_hac"])
    return {"rows": rows, "survivors": [r["name"] for r in rows if r["survives"]], "q": q,
            "test_h": test_h, "m": len(rows), "raw_p05": sum(r["p_hac"] < 0.05 for r in rows)}


def _selftest() -> bool:
    rng = random.Random("vet.py/selftest")
    n, m = 1200, 40
    ok = {}
    rets = [rng.gauss(0, 0.01) for _ in range(n)]
    noise = {f"noise{i}": [rng.gauss(0, 1) for _ in range(n)] for i in range(m)}

    planted = [rng.gauss(0, 1) for _ in range(n)]                        # predicts the NEXT bar only
    r_pl = [rets[0]] + [rets[t] + 0.003 * planted[t - 1] for t in range(1, n)]
    mixed = vet({**noise, "planted": planted}, r_pl, H=5, test_h=5)
    ok["a planted real signal survives BH among 40 noise signals"] = "planted" in mixed["survivors"]
    ok["...and essentially no noise signal rides along (<= 1)"] = len(mixed["survivors"]) <= 2

    only = vet(noise, rets, H=5, test_h=5)
    ok["a pure-noise set of 40 yields ~0 survivors (<= 1) at overlapping h=5 with HAC + BH"] = len(only["survivors"]) <= 1

    same_bar = vet({"same_bar": rets}, rets, H=3, test_h=1)              # look-ahead bait: signal = this bar's return
    ok["a same-bar signal on iid returns does NOT survive (forward alignment is wired)"] = not same_bar["survivors"]

    phi, x = 0.8, [0.0]                                                   # AR(1) signal: IC decays like phi^(h-1)
    for _ in range(n * 2 - 1):
        x.append(phi * x[-1] + rng.gauss(0, 1))
    r2 = [rng.gauss(0, 0.01) for _ in range(n * 2)]
    r2 = [r2[0]] + [r2[t] + 0.003 * x[t - 1] for t in range(1, n * 2)]
    dec = vet({"ar": x}, r2, H=12, test_h=1)["rows"][0]
    want = 1 + math.log(2) / math.log(1 / phi)                           # ~4.1 bars
    ok[f"a decaying AR(0.8) signal: peak at h=1, half-life ~{want:.1f}"] = (
        dec["peak_h"] == 1 and dec["half_life"] is not None and abs(dec["half_life"] - want) < 1.5)

    raised = False
    try:
        vet({"short": [0.0] * 10}, rets)
    except ValueError:
        raised = True
    ok["a signal of the wrong length is refused"] = raised

    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    pr = next(r for r in mixed["rows"] if r["name"] == "planted")
    print(f"  planted t_hac={pr['t_hac']:.2f} p={pr['p_hac']:.2g}; noise-only raw p<.05 = {only['raw_p05']}/{m}, "
          f"BH survivors = {len(only['survivors'])}; AR half-life = {dec['half_life']}")
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
