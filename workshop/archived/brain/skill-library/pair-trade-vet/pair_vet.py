"""pair_vet - vet a pairs trade on paper: tied together, mean-reverting, and worth the costs? (backs pair-trade-vet).

Four questions, each answered by a sibling skill's tool (imported, never copied):
  1. Engle-Granger cointegration of y on x (cointegration): hedge ratio, residual ADF t vs the EG critical value,
     and the spread's mean-reversion half-life.
  2. ADF on the spread (adf-test), with a constant, as a second opinion on stationarity.
  3. How much of an entry deviation reverts within the holding window: 1 - decay_weight(hold, half_life)
     (half-life skill).
  4. Expected per-trade reversion in bps of gross notional vs the round-trip cost of one leg's notional
     (market-impact: half-spread + fee + square-root impact, paid twice; both legs pay the same bps).

    from pair_vet import vet
    vet(y, x, costs={"size": 50_000, "adv": 5e6, "sigma_bps": 150, "spread_bps": 4, "fee_bps": 1},
        entry_z=2.0, hold=None, lags=1)
    # -> {verdict: TRADEABLE-ON-PAPER | NOT COINTEGRATED | COSTS EAT IT, reasons: [...], ...numbers}
    python pair_vet.py --selftest

In-sample and paper-only: a relationship that held can break, and an entry at entry_z sd is assumed to revert
toward the mean as an exponential decay with the estimated half-life.
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True                      # importing a sibling must not leave __pycache__ in its folder
SK = Path(__file__).resolve().parents[1]
for _s in ("cointegration", "adf-test", "half-life", "market-impact"):
    sys.path.insert(0, str(SK / _s))

from cointegration import engle_granger             # noqa: E402
from adf import adf                                 # noqa: E402
from half_life import decay_weight                  # noqa: E402
from market_impact import round_trip_bps            # noqa: E402


def vet(y, x, costs: dict, entry_z=2.0, hold=None, lags=1) -> dict:
    y, x = [float(v) for v in y], [float(v) for v in x]
    eg = engle_granger(y, x, lags)
    b, a, hl = eg["hedge_ratio"], eg["intercept"], eg["half_life"]
    spread = [yi - a - b * xi for yi, xi in zip(y, x)]
    ad = adf(spread, lags=lags)
    m = sum(spread) / len(spread)
    sd = math.sqrt(sum((s - m) ** 2 for s in spread) / (len(spread) - 1))
    notional = sum(abs(v) for v in y) / len(y) + abs(b) * sum(abs(v) for v in x) / len(x)
    cost = round_trip_bps(**costs)
    out = {"hedge_ratio": b, "eg_adf_t": eg["adf_t"], "eg_crit_5pct": eg["crit_5pct"],
           "spread_adf_t": round(ad["t"], 3), "spread_adf_crit_5pct": ad["crit"]["5%"],
           "half_life": hl, "spread_sd": round(sd, 6), "round_trip_cost_bps": round(cost, 3)}
    reasons = []
    eg_txt = f"Engle-Granger ADF t {eg['adf_t']} vs 5% crit {eg['crit_5pct']}"
    ad_txt = f"spread ADF t {out['spread_adf_t']} vs DF 5% crit {ad['crit']['5%']}"
    if not eg["cointegrated"] or hl is None:
        reasons.append(eg_txt + (" - not below it" if not eg["cointegrated"] else ""))
        reasons.append(ad_txt + (" - spread looks stationary but EG's stricter bar decides" if ad["stationary_5pct"]
                                 else " - spread not stationary either"))
        if hl is None:
            reasons.append("spread shows no mean reversion (no finite half-life)")
        return {**out, "verdict": "NOT COINTEGRATED", "reasons": reasons}
    hold = 3 * hl if hold is None else hold
    captured = 1 - decay_weight(hold, hl)
    rev_bps = entry_z * sd * captured / notional * 1e4
    out.update({"hold": round(hold, 2), "captured_fraction": round(captured, 4), "expected_reversion_bps":
                round(rev_bps, 3), "net_bps": round(rev_bps - cost, 3)})
    reasons += [eg_txt + " - cointegrated", ad_txt,
                f"half-life {hl} bars; holding {out['hold']} bars captures {captured:.0%} of a {entry_z} sd entry",
                f"expected reversion {rev_bps:.2f} bps vs round-trip cost {cost:.2f} bps"]
    verdict = "COSTS EAT IT" if rev_bps <= cost else "TRADEABLE-ON-PAPER"
    return {**out, "verdict": verdict, "reasons": reasons}


# -------------------------------------------------------------------- selftest
def _pair(rng, n, phi=0.8):
    x, px, e = [], 100.0, 0.0
    y = []
    for _ in range(n):
        px += rng.gauss(0, 1)
        e = phi * e + rng.gauss(0, 1)
        x.append(px)
        y.append(10 + 1.5 * px + e)
    return y, x


def _selftest() -> bool:
    rng = random.Random("pair_vet/selftest")
    ok = {}
    cheap = {"size": 10_000, "adv": 5e6, "sigma_bps": 100, "spread_bps": 2, "fee_bps": 0.5}
    y, x = _pair(rng, 600)
    r = vet(y, x, cheap)
    ok["cointegrated pair: hedge ratio ~1.5"] = abs(r["hedge_ratio"] - 1.5) < 0.05
    ok["ADF on spread wired: stationary"] = r["spread_adf_t"] < r["spread_adf_crit_5pct"]
    ok["half-life near ln2/-ln(0.8) = 3.1"] = r["half_life"] is not None and 2.0 < r["half_life"] < 5.0
    ok["cheap costs: TRADEABLE-ON-PAPER with reasons"] = r["verdict"] == "TRADEABLE-ON-PAPER" and len(r["reasons"]) == 4
    r2 = vet(y, x, cheap, hold=r["half_life"])
    ok["hold = one half-life captures exactly half"] = abs(r2["captured_fraction"] - 0.5) < 1e-9
    w1 = [100.0]
    w2 = [100.0]
    for _ in range(599):
        w1.append(w1[-1] + rng.gauss(0, 1))
        w2.append(w2[-1] + rng.gauss(0, 1))
    ok["planted independent random walks: NOT COINTEGRATED"] = vet(w1, w2, cheap)["verdict"] == "NOT COINTEGRATED"
    dear = dict(cheap, spread_bps=300)
    r3 = vet(y, x, dear)
    ok["planted wide spread: COSTS EAT IT"] = (r3["verdict"] == "COSTS EAT IT"
                                               and r3["expected_reversion_bps"] <= r3["round_trip_cost_bps"])
    for name, passed in ok.items():
        print(("PASS " if passed else "FAIL ") + name)
    print(f"{sum(ok.values())}/{len(ok)} checks passed")
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
