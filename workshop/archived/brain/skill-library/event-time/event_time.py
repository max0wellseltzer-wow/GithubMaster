"""event-time - resample a series by units of activity instead of clock time (backs the event-time skill).

The clock is replaced by an activity meter: the absolute step changes are summed and a new bar closes every time
the sum crosses `threshold` (default 3x the mean absolute step, so about one bar per three quiet-average steps).
Busy stretches produce many short bars, quiet stretches a few long ones. The lens reports where the activity
clock ran fast and slow, how many clock steps each event bar took, and whether moves are closer to normal in
activity time (kurtosis near 3) than at the matching clock interval - the classic reason to sample by activity.
Activity here is |change| only; real volume or trade counts can be passed as the series of a second run.

    python event_time.py prices.csv --opt threshold=2.5
    python event_time.py --selftest
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, diff, mean, median  # noqa: E402

KINDS = {"series"}


def kurtosis(v):
    if len(v) < 4:
        return float("nan")
    m = mean(v)
    m2 = sum((a - m) ** 2 for a in v) / len(v)
    return float("nan") if m2 == 0 else (sum((a - m) ** 4 for a in v) / len(v)) / m2 ** 2


def event_bars(x, thr):
    bars, acc, start = [], 0.0, 0
    for i in range(1, len(x)):
        acc += abs(x[i] - x[i - 1])
        if acc >= thr:
            bars.append((start, i, x[i] - x[start]))
            acc, start = 0.0, i
    return bars


def apply(subject, kind=None, threshold=None, **opts) -> dict:
    kind, x = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"event-time reads a series, not {kind}")
    if len(x) < 6:
        raise ValueError("event-time needs at least 6 points")
    d = [abs(v) for v in diff(x)]
    if sum(d) == 0:
        raise ValueError("no activity at all - a flat series has no event clock")
    thr = float(threshold) if threshold else 3 * mean(d)
    bars = event_bars(x, thr)
    if len(bars) < 2:
        raise ValueError(f"threshold {thr:.4g} yields under 2 event bars - lower it")
    spans = [b - a for a, b, _ in bars]
    k = max(1, round(mean(spans)))
    clock = [x[i + k] - x[i] for i in range(0, len(x) - k, k)]
    ke, kc = kurtosis([r for _, _, r in bars]), kurtosis(clock)
    fast = min(bars, key=lambda b: (b[1] - b[0], -abs(b[2])))
    slow = max(bars, key=lambda b: b[1] - b[0])
    half = len(x) // 2
    first = sum(1 for a, _, _ in bars if a < half)
    findings = [
        {"what": f"{len(bars)} event bars from {len(x) - 1} clock steps (threshold {thr:.4g}); clock steps per bar "
                 f"min {min(spans)}, median {median(spans):g}, max {max(spans)}", "part": "clock"},
        {"what": f"FASTEST bar: clock steps {fast[0]}-{fast[1]} ({fast[1] - fast[0]} step(s)), move {fast[2]:+.4g}",
         "part": "fast"},
        {"what": f"SLOWEST bar: clock steps {slow[0]}-{slow[1]} ({slow[1] - slow[0]} steps), move {slow[2]:+.4g}",
         "part": "slow"},
        {"what": f"activity split: {first} bar(s) in the first half of the clock, {len(bars) - first} in the second",
         "part": "split"},
        {"what": f"kurtosis of moves: event bars {ke:.2f} vs clock every {k} step(s) {kc:.2f} (normal = 3)",
         "part": "shape"}]
    closer = abs(ke - 3) < abs(kc - 3) if ke == ke and kc == kc else None
    summary = (f"activity clock: {len(bars)} bars, {max(spans) / max(1, min(spans)):.0f}x spread in clock length; "
               f"moves {'closer to' if closer else 'no closer to'} normal in activity time "
               f"(kurtosis {ke:.2f} vs {kc:.2f})")
    return view("event-time", kind, findings, summary, bars=len(bars), threshold=round(thr, 6),
                span_min=min(spans), span_max=max(spans), first_half_bars=first, kurt_event=round(ke, 3),
                kurt_clock=round(kc, 3), closer_to_normal=closer)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["series"])
    ok["probe: the fastest bar holds the 105 -> 98.2 drop (clock step 7->8)"] = any(
        f["part"] == "fast" and "-8 " in f["what"] for f in v["findings"])
    ok["probe: bars partition the clock"] = v["stats"]["bars"] >= 2
    rng = random.Random("event-time/selftest")
    x, lvl = [], 100.0
    for t in range(600):
        lvl += rng.gauss(0, 0.1 if t < 300 else 2.0)
        x.append(lvl)
    p = apply(x)
    ok["planted quiet-then-busy: almost all event bars in the busy half"] = p["stats"]["first_half_bars"] * 10 < p["stats"]["bars"]
    ok["planted quiet-then-busy: activity time is closer to normal"] = p["stats"]["closer_to_normal"] is True
    ok["event_bars on a ramp of 1s with threshold 2 closes every 2 steps"] = [
        (a, b) for a, b, _ in event_bars([0, 1, 2, 3, 4, 5, 6], 2)] == [(0, 2), (2, 4), (4, 6)]
    ok["kurtosis of a two-point symmetric set is 1"] = abs(kurtosis([-1, 1, -1, 1]) - 1) < 1e-12
    try:
        apply([5.0] * 10)
        ok["planted bad input (flat series) refused"] = False
    except ValueError:
        ok["planted bad input (flat series) refused"] = True
    return report(ok)


def main(argv):
    return run_cli("event-time", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
