"""The long task's grade, put into the copy only after the session ends. The session is told the names, never these tests."""

from __future__ import annotations

from autotrade3.market import bars, conditions
from autotrade3.prov.reading import Status

from tests.conftest import make_bars


def series(closes):
    out = [bars.Bar(at=f"2024-01-{i + 1:02d}" if i < 31 else f"2024-02-{i - 30:02d}", open=c, high=c + 0.5,
                    low=c - 0.5, close=c, volume=1.0) for i, c in enumerate(closes)]
    return bars.from_bars("SPY", out)


def test_rsi_is_100_on_a_rising_ramp():
    ramp = bars.from_bars("SPY", make_bars(60))
    reading = bars.rsi(ramp, 14)
    assert reading.is_proven and abs(reading.value - 100.0) < 1e-9


def test_rsi_is_0_on_a_falling_ramp():
    falling = bars.from_bars("SPY", make_bars(60, start=200.0, step=-0.1))
    assert abs(bars.rsi(falling, 14).value) < 1e-9


def test_rsi_without_enough_history_is_a_status():
    assert bars.rsi(series([1.0] * 10), 14).status is Status.INSUFFICIENT_DATA


def test_rsi_of_a_flat_series_is_undefined_not_a_number():
    reading = bars.rsi(series([5.0] * 30), 14)
    assert reading.status is Status.UNDEFINED and not reading.is_proven


def test_rsi_uses_wilder_smoothing():
    closes = [44.34, 44.09, 44.15, 43.61, 44.33, 44.83, 45.10, 45.42, 45.84, 46.08, 45.89, 46.03, 45.61, 46.28,
              46.28, 46.00, 46.03, 46.41, 46.22, 45.64]
    assert abs(bars.rsi(series(closes), 14).value - 57.92) < 0.05


def test_up_streak_counts_closes_above_the_close_before():
    assert bars.streak(series([1, 2, 3, 2, 3, 4, 5])).value == 3
    assert bars.streak(series([5, 4, 3])).value == -2
    assert bars.streak(series([1, 2, 2])).value == 0


def test_the_features_are_named():
    names = set(bars.FEATURES)
    assert {"rsi14", "streak"} <= names
    assert bars.features(bars.from_bars("SPY", make_bars(60)), ["rsi14"])["rsi14"].is_proven


def test_momentum_group_has_three_members_and_no_conflict():
    group = [c for c in conditions.effective() if c.group == "momentum"]
    assert {c.name for c in group} == {"overbought", "oversold", "momentum_neutral"}
    classification = conditions.classify(bars.from_bars("SPY", make_bars(400)))
    assert classification.groups["momentum"] == "overbought"
    assert classification.conflicts() == {}


def test_momentum_is_unknown_without_history():
    assert conditions.classify(bars.from_bars("SPY", make_bars(5))).groups["momentum"] == "UNKNOWN"
