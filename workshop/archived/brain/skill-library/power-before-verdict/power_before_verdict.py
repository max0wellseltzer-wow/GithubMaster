"""Minimum detectable Sharpe, power at a Sharpe, and forward periods needed. Pure stdlib (statistics.NormalDist)."""
from __future__ import annotations

import math
import sys
from statistics import NormalDist

_N = NormalDist()
EULER = 0.5772156649015329


def z(alpha: float = 0.05, power: float = 0.8) -> float:
    return _N.inv_cdf(1 - alpha) + _N.inv_cdf(power)


def mde_sharpe(years: float, breadth: float = 1.0, alpha: float = 0.05, power: float = 0.8) -> float:
    return z(alpha, power) / math.sqrt(years * max(breadth, 1.0)) if years > 0 else math.inf


def power_at(sharpe: float, years: float, breadth: float = 1.0, alpha: float = 0.05) -> float:
    return _N.cdf(sharpe * math.sqrt(years * max(breadth, 1.0)) - _N.inv_cdf(1 - alpha))


def forward_periods(book_effect: float, n_family: int = 1, in_sample_years: float = 1.0,
                    periods_per_year: float = 52.0, alpha: float = 0.05, power: float = 0.8) -> dict[str, float]:
    """Forward periods for a BOOK Sharpe `book_effect` (one return series; breadth is already inside it), after
    subtracting the expected best of n_family luck-only book Sharpes (spread 1 / sqrt(in_sample_years))."""
    sd = 1.0 / math.sqrt(max(in_sample_years, 1e-9))
    luck = sd * ((1 - EULER) * _N.inv_cdf(1 - 1 / n_family) + EULER * _N.inv_cdf(1 - 1 / (n_family * math.e))) \
        if n_family > 1 else 0.0
    eff = max(book_effect - luck, 0.0)
    years = (z(alpha, power) / eff) ** 2 if eff > 0 else math.inf
    return {"deflated_effect": eff, "luck_haircut": luck, "years": years, "periods": years * periods_per_year}


def book_sharpe(per_market: float, breadth: float) -> float:
    """Grinold: an equal-weight book over `breadth` independent markets with per-market Sharpe s has Sharpe s*sqrt(N)."""
    return per_market * math.sqrt(max(breadth, 1.0))


def _selftest() -> int:
    ok = 0
    ok += abs(z() - 2.486) < 1e-3
    ok += abs(mde_sharpe(720 / 8766) - 8.68) < 0.02 and abs(mde_sharpe(13.0) - 0.69) < 0.01
    ok += abs(power_at(mde_sharpe(4.0), 4.0) - 0.8) < 1e-9
    f = forward_periods(0.90, n_family=6, in_sample_years=4.6)
    ok += abs(f["deflated_effect"] - 0.29) < 0.01 and 3500 < f["periods"] < 3900 and abs(book_sharpe(0.49, 20) - 2.19) < 0.01
    print(f"selftest {ok}/4")
    return 0 if ok == 4 else 1


if __name__ == "__main__":
    sys.exit(_selftest() if "--selftest" in sys.argv else print(__doc__) or 0)
