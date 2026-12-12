"""market_impact - what a trade really costs, and how big a strategy can get before costs eat the edge (backs the market-impact skill).

Cost of one trade in basis points = half-spread + fees + square-root-law impact, where impact is
    impact_bps = y * sigma_daily_bps * sqrt(order_size / daily_volume)
(the "square-root law": impact grows with the square root of participation, not linearly; y ~ 0.5-1 is
the empirical range, default 0.8). A round trip pays all of it twice. Given a gross edge per trade, the
tool returns the net edge and the capacity - the order size at which net edge hits zero.

    from market_impact import one_way_bps, round_trip_bps, net_edge_bps, capacity
    one_way_bps(size=50_000, adv=5_000_000, sigma_bps=200, spread_bps=4, fee_bps=1)
    capacity(gross_edge_bps=30, adv=5_000_000, sigma_bps=200, spread_bps=4, fee_bps=1)
    python market_impact.py --selftest

Units: size and adv in the same units (shares or dollars), sigma_bps is DAILY volatility in bps (2% = 200).
"""
from __future__ import annotations

import math
import sys


def _check(size, adv, sigma_bps, spread_bps, fee_bps, y):
    if adv <= 0:
        raise ValueError("adv (average daily volume) must be > 0")
    if size < 0 or sigma_bps < 0 or spread_bps < 0 or fee_bps < 0 or y < 0:
        raise ValueError("size, sigma, spread, fee and y must be non-negative")


def impact_bps(size, adv, sigma_bps, y=0.8):
    """Square-root-law temporary impact of one order, in bps."""
    _check(size, adv, sigma_bps, 0, 0, y)
    return y * sigma_bps * math.sqrt(size / adv)


def size_for_cost(cost_budget_bps, adv, sigma_bps, y=0.8):
    """Inverse of impact_bps (added 2026-10-16): the largest order size whose modelled impact stays at or below
    `cost_budget_bps`. Closed-form inverse of the square-root law: size = adv * (budget / (y * sigma))^2.
    Impact only - to budget a whole one-way cost, pass budget - spread/2 - fee. Returns inf when no impact is modelled."""
    _check(0, adv, sigma_bps, 0, 0, y)
    if cost_budget_bps < 0:
        raise ValueError("cost_budget_bps must be non-negative")
    if y * sigma_bps == 0:
        return math.inf
    return adv * (cost_budget_bps / (y * sigma_bps)) ** 2


def one_way_bps(size, adv, sigma_bps, spread_bps=0.0, fee_bps=0.0, y=0.8) -> dict:
    _check(size, adv, sigma_bps, spread_bps, fee_bps, y)
    imp = impact_bps(size, adv, sigma_bps, y)
    return {"half_spread": spread_bps / 2, "fee": fee_bps, "impact": imp,
            "total": spread_bps / 2 + fee_bps + imp, "participation": size / adv}


def round_trip_bps(size, adv, sigma_bps, spread_bps=0.0, fee_bps=0.0, y=0.8) -> float:
    return 2 * one_way_bps(size, adv, sigma_bps, spread_bps, fee_bps, y)["total"]


def net_edge_bps(gross_edge_bps, size, adv, sigma_bps, spread_bps=0.0, fee_bps=0.0, y=0.8) -> dict:
    cost = round_trip_bps(size, adv, sigma_bps, spread_bps, fee_bps, y)
    net = gross_edge_bps - cost
    return {"gross": gross_edge_bps, "cost": cost, "net": net, "profitable": net > 0}


def capacity(gross_edge_bps, adv, sigma_bps, spread_bps=0.0, fee_bps=0.0, y=0.8) -> dict:
    """Largest order size whose round trip still leaves net edge >= 0.
    Solves gross = 2*(spread/2 + fee + y*sigma*sqrt(Q/adv)) for Q. Returns size 0 when fixed costs alone
    (spread + fees) already exceed the edge, and size inf when impact is zero."""
    _check(0, adv, sigma_bps, spread_bps, fee_bps, y)
    room = gross_edge_bps / 2 - spread_bps / 2 - fee_bps        # bps left for impact on each leg
    if room <= 0:
        return {"size": 0.0, "participation": 0.0, "reason": "spread + fees alone exceed the edge"}
    if y * sigma_bps == 0:
        return {"size": math.inf, "participation": math.inf, "reason": "no impact modelled"}
    part = (room / (y * sigma_bps)) ** 2
    return {"size": part * adv, "participation": part, "reason": "impact uses up the remaining edge"}


def _selftest() -> bool:
    ok = {}
    a = impact_bps(10_000, 1_000_000, 200)
    b = impact_bps(40_000, 1_000_000, 200)
    ok["4x the size costs 2x the impact (square-root law)"] = abs(b / a - 2.0) < 1e-12
    ok["zero size has zero impact"] = impact_bps(0, 1_000_000, 200) == 0
    ok["higher volatility means more impact"] = impact_bps(10_000, 1e6, 300) > impact_bps(10_000, 1e6, 200)
    ow = one_way_bps(50_000, 5e6, 200, spread_bps=4, fee_bps=1)
    ok["a round trip is exactly twice one way"] = abs(round_trip_bps(50_000, 5e6, 200, 4, 1) - 2 * ow["total"]) < 1e-12
    cap = capacity(30, 5e6, 200, spread_bps=4, fee_bps=1)
    at_cap = net_edge_bps(30, cap["size"], 5e6, 200, 4, 1)["net"]
    bigger = net_edge_bps(30, cap["size"] * 1.5, 5e6, 200, 4, 1)
    ok["capacity is where net edge hits zero (plugged back in)"] = abs(at_cap) < 1e-9 and not bigger["profitable"]
    thin = capacity(3, 5e6, 200, spread_bps=4, fee_bps=0)
    ok["an edge smaller than the spread has zero capacity"] = (thin["size"] == 0.0 and
                                                             not net_edge_bps(3, 1, 5e6, 200, 4, 0)["profitable"])
    try:
        impact_bps(1000, -5, 200)
        ok["planted bad input (negative volume) is rejected"] = False
    except ValueError:
        ok["planted bad input (negative volume) is rejected"] = True
    q = size_for_cost(12, 5e6, 200)
    ok["size_for_cost: impact at the returned size equals the budget, 1% more size exceeds it"] = (
        abs(impact_bps(q, 5e6, 200) - 12) < 1e-9 and impact_bps(q * 1.01, 5e6, 200) > 12)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  example: $50k into $5M ADV, 2% daily vol, 4bp spread, 1bp fee -> one way {ow['total']:.2f} bps, "
          f"capacity at a 30bp edge = ${cap['size']:,.0f} ({cap['participation']:.2%} of ADV)")
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
