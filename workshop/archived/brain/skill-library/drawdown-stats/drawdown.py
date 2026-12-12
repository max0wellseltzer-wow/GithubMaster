"""drawdown - the risk numbers of an equity curve: max drawdown, time underwater, recovery, Sharpe/Sortino/Calmar.

Return alone hides how painful a strategy is to hold. This takes an equity curve (or a return series, compounded)
and reports the max drawdown (worst peak-to-trough %), when it happened, how long the longest underwater stretch
lasted, how long the max drawdown took to recover (or None if it never did), the current drawdown, CAGR,
annualized volatility, Sharpe (rf=0), Sortino (downside deviation only) and Calmar (CAGR / |max drawdown|).
Undefined ratios come back as None rather than infinity or a fake number. Pure stdlib.

    from drawdown import equity_from_returns, drawdown_stats
    drawdown_stats(equity, periods_per_year=252)
    python drawdown.py --selftest
"""
from __future__ import annotations

import math
import sys


def equity_from_returns(returns, start: float = 1.0) -> list:
    eq = [start]
    for r in returns:
        eq.append(eq[-1] * (1 + r))
    return eq


def drawdown_stats(equity, periods_per_year: int = 252) -> dict:
    if len(equity) < 2 or any(v <= 0 for v in equity):
        raise ValueError("need >= 2 strictly positive equity values")
    peak, peak_i = equity[0], 0
    mdd, mdd_peak_i, mdd_trough_i = 0.0, 0, 0
    under_start, longest_under = None, 0
    for i, v in enumerate(equity):
        if v >= peak:
            if under_start is not None:
                longest_under = max(longest_under, i - under_start)
                under_start = None
            peak, peak_i = v, i
        else:
            if under_start is None:
                under_start = peak_i
            dd = v / peak - 1
            if dd < mdd:
                mdd, mdd_peak_i, mdd_trough_i = dd, peak_i, i
    if under_start is not None:
        longest_under = max(longest_under, len(equity) - 1 - under_start)
    recovery = None
    if mdd < 0:
        for j in range(mdd_trough_i, len(equity)):
            if equity[j] >= equity[mdd_peak_i]:
                recovery = j - mdd_trough_i
                break
    rets = [equity[i] / equity[i - 1] - 1 for i in range(1, len(equity))]
    n = len(rets)
    mean = sum(rets) / n
    sd = (sum((r - mean) ** 2 for r in rets) / (n - 1)) ** 0.5 if n > 1 else 0.0
    down = [min(r, 0.0) for r in rets]
    dsd = (sum(d * d for d in down) / n) ** 0.5
    years = n / periods_per_year
    cagr = (equity[-1] / equity[0]) ** (1 / years) - 1 if years > 0 else None
    ann = math.sqrt(periods_per_year)
    return {
        "max_drawdown": round(mdd, 6), "mdd_peak_index": mdd_peak_i, "mdd_trough_index": mdd_trough_i,
        "mdd_recovery_periods": recovery, "longest_underwater_periods": longest_under,
        "current_drawdown": round(equity[-1] / max(equity) - 1, 6),
        "cagr": round(cagr, 6) if cagr is not None else None,
        "ann_vol": round(sd * ann, 6),
        "sharpe": round(mean / sd * ann, 4) if sd > 0 else None,
        "sortino": round(mean / dsd * ann, 4) if dsd > 0 else None,
        "calmar": round(cagr / abs(mdd), 4) if (mdd < 0 and cagr is not None) else None,
    }


def _selftest() -> bool:
    ok = {}
    eq = [100, 120, 90, 110, 130, 80, 100]
    s = drawdown_stats(eq, periods_per_year=6)
    ok["max drawdown is 130 -> 80 = -38.46%"] = (abs(s["max_drawdown"] - (80 / 130 - 1)) < 1e-6)
    ok["it locates the peak (4) and trough (5)"] = (s["mdd_peak_index"] == 4 and s["mdd_trough_index"] == 5)
    ok["an unrecovered max drawdown reports None, not a guess"] = (s["mdd_recovery_periods"] is None)
    rec = drawdown_stats([100, 50, 60, 100, 110], periods_per_year=4)
    ok["a recovered drawdown reports its recovery time (2 periods)"] = (rec["mdd_recovery_periods"] == 2)
    up = drawdown_stats([1, 2, 3, 4, 5], periods_per_year=4)
    ok["a rising curve has zero drawdown and no Calmar"] = (up["max_drawdown"] == 0 and up["calmar"] is None)
    ok["with no down periods Sortino is None (undefined), not infinity"] = (up["sortino"] is None)
    ok["returns compound exactly into an equity curve"] = (abs(equity_from_returns([0.1, -0.5])[-1] - 0.55) < 1e-12)
    bad = False
    try:
        drawdown_stats([100, 0, 50])
    except ValueError:
        bad = True
    ok["a non-positive equity value is rejected"] = bad
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
