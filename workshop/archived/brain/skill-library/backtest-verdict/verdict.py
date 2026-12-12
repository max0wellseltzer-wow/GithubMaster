"""verdict - one call from a backtest's gross return series to a PROMOTE TO FORWARD / REJECT verdict (backs backtest-verdict).

Combines, by importing the sibling skill tools (no copied code):
  market-impact  (market_impact.one_way_bps)       -> net-of-cost returns (flat bps or square-root-law impact)
  deflated-sharpe (deflated_sharpe.deflated_sharpe) -> DSR / PSR of the NET series against ALL trial Sharpes
  pbo-overfit    (pbo.pbo)                          -> probability of backtest overfitting, if a candidate matrix is given
  drawdown-stats (drawdown.drawdown_stats)          -> max drawdown etc. of the net equity curve
  bootstrap-ci   (bootstrap.block_ci)               -> block-bootstrap CI of the mean net return

Verdict = "PROMOTE TO FORWARD" only if DSR >= 0.95 AND net Sharpe > 0 AND (PBO < 0.5 when a matrix is given);
otherwise "REJECT" with every failing reason listed. It never says trade: the next step is always forward-score.

    from verdict import verdict
    verdict(gross_returns, trial_sharpes, turnover=..., cost_bps=10)                       # flat cost per unit turnover
    verdict(gross_returns, trial_sharpes, trade_sizes=..., adv=..., sigma_bps=..., spread_bps=4, fee_bps=1)
    verdict(gross_returns, trial_sharpes, candidates=matrix)                               # rows=time, cols=strategies
    python verdict.py --selftest

Units: returns are per-period fractions; trial_sharpes are PER-PERIOD (not annualized) Sharpes of every
configuration tried, including the chosen one. turnover[t] = fraction of capital traded in period t.
Cost per period = turnover[t] * one-way cost bps / 1e4.
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True                      # importing siblings must not leave __pycache__ in their folders
SK = Path(__file__).resolve().parents[1]
for _s in ("market-impact", "deflated-sharpe", "pbo-overfit", "drawdown-stats", "bootstrap-ci"):
    sys.path.insert(0, str(SK / _s))

from market_impact import one_way_bps                # noqa: E402
from deflated_sharpe import deflated_sharpe, moments  # noqa: E402
from pbo import pbo                                    # noqa: E402
from drawdown import equity_from_returns, drawdown_stats  # noqa: E402
from bootstrap import block_ci                         # noqa: E402

NEXT_STEP = "forward-score: log this exact config to the forward ledger and let unseen data decide"


def _per_period(v, n, name):
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return [float(v)] * n
    if len(v) != n:
        raise ValueError(f"{name} has length {len(v)}, returns have {n}")
    return [float(x) for x in v]


def net_returns(gross, turnover=None, cost_bps=None, trade_sizes=None, adv=None, sigma_bps=None,
                spread_bps=0.0, fee_bps=0.0, y=0.8):
    """Gross minus costs. Flat: turnover*cost_bps. Impact: turnover*one_way_bps(size, adv, sigma, spread, fee)."""
    n = len(gross)
    if cost_bps is not None and trade_sizes is not None:
        raise ValueError("give either cost_bps (flat) or trade_sizes/adv/sigma_bps (impact), not both")
    if trade_sizes is not None:
        sizes = _per_period(trade_sizes, n, "trade_sizes")
        advs, sig = _per_period(adv, n, "adv"), _per_period(sigma_bps, n, "sigma_bps")
        if advs is None or sig is None:
            raise ValueError("impact costs need adv and sigma_bps")
        turn = _per_period(turnover, n, "turnover") or [1.0 if s > 0 else 0.0 for s in sizes]
        cost = [t * one_way_bps(s, a, v, spread_bps, fee_bps, y)["total"] / 1e4 if t else 0.0
                for t, s, a, v in zip(turn, sizes, advs, sig)]
    elif cost_bps is not None:
        turn = _per_period(turnover, n, "turnover")
        if turn is None:
            raise ValueError("a flat cost_bps needs turnover (fraction of capital traded per period)")
        cost = [t * cost_bps / 1e4 for t in turn]
    else:
        cost = [0.0] * n
    return [g - c for g, c in zip(gross, cost)], sum(cost)


def verdict(gross_returns, trial_sharpes, *, turnover=None, cost_bps=None, trade_sizes=None, adv=None,
            sigma_bps=None, spread_bps=0.0, fee_bps=0.0, y=0.8, candidates=None, pbo_blocks=8,
            periods_per_year=252, block=10, n_boot=1000, seed=0, dsr_bar=0.95, pbo_bar=0.5) -> dict:
    gross = [float(r) for r in gross_returns]
    if len(gross) < 3 or not trial_sharpes:
        raise ValueError("need >= 3 returns and the list of ALL trial Sharpes (at least the chosen one)")
    net, total_cost = net_returns(gross, turnover, cost_bps, trade_sizes, adv, sigma_bps, spread_bps, fee_bps, y)
    warnings = []
    if max(abs(s) for s in trial_sharpes) > 1.5:
        warnings.append("a trial Sharpe > 1.5 per period - are these annualized? DSR expects per-period")
    if len(trial_sharpes) == 1:
        warnings.append("only 1 trial given - DSR equals PSR vs 0; list EVERY configuration tried")
    gross_sr = moments(gross)["sharpe"]
    ds = deflated_sharpe(net, trial_sharpes)            # deflate the NET series (conservative)
    dd = drawdown_stats(equity_from_returns(net), periods_per_year)
    bci = block_ci(net, block=min(block, len(net)), n_boot=n_boot, seed=seed)
    pb = pbo(candidates, blocks=pbo_blocks) if candidates is not None else None
    reasons = []
    if ds["dsr"] < dsr_bar:
        reasons.append(f"DSR {ds['dsr']} < {dsr_bar} (Sharpe not significant after {ds['n_trials']} trials)")
    if ds["sharpe"] <= 0:
        reasons.append(f"net Sharpe {ds['sharpe']} <= 0 after costs")
    if pb is not None and pb["pbo"] >= pbo_bar:
        reasons.append(f"PBO {pb['pbo']} >= {pbo_bar} (in-sample winner is likely overfit)")
    return {
        "verdict": "REJECT" if reasons else "PROMOTE TO FORWARD",
        "reasons": reasons,
        "next_step": NEXT_STEP if not reasons else "back to research; nothing goes forward",
        "n": len(net), "gross_sharpe": round(gross_sr, 5), "net_sharpe": ds["sharpe"],
        "net_sharpe_ann": dd["sharpe"], "total_cost": round(total_cost, 6),
        "dsr": ds["dsr"], "psr_vs_zero": ds["psr_vs_zero"], "sr0": ds["sr0"], "n_trials": ds["n_trials"],
        "pbo": pb["pbo"] if pb else None, "max_drawdown": dd["max_drawdown"],
        "mdd_recovery_periods": dd["mdd_recovery_periods"],
        "mean_ci": {k: bci[k] for k in ("estimate", "low", "high", "level", "block")},
        "warnings": warnings,
    }


def _selftest() -> bool:
    rng = random.Random("verdict.py/selftest")
    T = 500
    noise_trials = [[rng.gauss(0, 0.01) for _ in range(T)] for _ in range(100)]
    trial_srs = [moments(t)["sharpe"] for t in noise_trials]
    ok = {}

    real = [rng.gauss(0.002, 0.01) for _ in range(T)]                   # per-period SR ~0.2: a real edge
    v_real = verdict(real, trial_srs[:20] + [moments(real)["sharpe"]], n_boot=400)
    ok["a planted real edge -> PROMOTE TO FORWARD, CI of the mean above 0"] = (
        v_real["verdict"] == "PROMOTE TO FORWARD" and v_real["mean_ci"]["low"] > 0)

    best = noise_trials[max(range(100), key=lambda i: trial_srs[i])]
    v_luck = verdict(best, trial_srs, n_boot=400)
    ok["the lucky best-of-100 noise strategy -> REJECT on DSR"] = (
        v_luck["verdict"] == "REJECT" and any(r.startswith("DSR") for r in v_luck["reasons"]))

    v_cost = verdict(real, trial_srs[:20], turnover=1.0, cost_bps=30, n_boot=400)
    ok["the same real edge traded every period at 30 bps -> REJECT on net Sharpe"] = (
        v_cost["verdict"] == "REJECT" and any(r.startswith("net Sharpe") for r in v_cost["reasons"]))

    sizes = [1e5 if t % 5 == 0 else 0.0 for t in range(T)]
    net, _ = net_returns(real, trade_sizes=sizes, adv=1e7, sigma_bps=200, spread_bps=4, fee_bps=1)
    want = (4 / 2 + 1 + 0.8 * 200 * (1e5 / 1e7) ** 0.5) / 1e4                       # hand-computed one-way cost
    ok["impact costs are wired: traded periods pay exactly the square-root-law one-way cost"] = (
        abs((real[0] - net[0]) - want) < 1e-12 and net[1] == real[1])

    cols = [[rng.gauss(0, 0.01) for _ in range(10)] for _ in range(T)]
    means = [sum(c[j] for c in cols) / T for j in range(10)]
    zero_edge = [[c[j] - means[j] for j in range(10)] for c in cols]               # IS mean high <=> OOS mean low
    v_pbo = verdict(real, trial_srs[:20] + [moments(real)["sharpe"]], candidates=zero_edge, n_boot=400)
    ok["candidates with zero total edge (IS winner = OOS loser) -> PBO 1.0 -> REJECT on PBO"] = (
        v_pbo["pbo"] == 1.0 and v_pbo["verdict"] == "REJECT" and any(r.startswith("PBO") for r in v_pbo["reasons"]))

    text = repr([v_real, v_luck, v_cost, v_pbo]).lower()
    ok["never says trade it; a PROMOTE points to forward-score"] = (
        "trade it" not in text and v_real["next_step"].startswith("forward-score"))

    raised = False
    try:
        verdict(real, trial_srs, turnover=[1.0] * 3, cost_bps=5)
    except ValueError:
        raised = True
    ok["a turnover series of the wrong length is refused"] = raised

    for k, val in ok.items():
        print(("PASS " if val else "FAIL ") + k)
    print(f"  real: SR={v_real['net_sharpe']} DSR={v_real['dsr']} | luck: SR={v_luck['net_sharpe']} DSR={v_luck['dsr']} "
          f"(SR0={v_luck['sr0']}) | costed: net SR={v_cost['net_sharpe']} | PBO={v_pbo['pbo']}")
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
