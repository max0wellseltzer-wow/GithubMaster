"""stacking - stack many faint events to reveal the common response (backs the event-stacking skill).

Astronomers stack hundreds of faint exposures: noise averages down like 1/sqrt(N) while a real common signal stays.
An event study is the same move. Align a series (e.g. daily returns) on every time a signal fired, average the
windows [-pre, +post], cumulate after the event, and ask whether the response beats what RANDOM event dates give
(placebo stacks drawn from the same series, so autocorrelation and drift are in the null).

    from stacking import stack
    stack(series, event_indices, pre=5, post=10, placebos=500, seed=0, min_gap=None)
    # -> {n_events, dropped_edge, overlapping, mean_path[-pre..post], car_path[0..post], car, ci95, placebo_p, snr}
    python stacking.py --selftest
"""
from __future__ import annotations

import random
import statistics
import sys


def _windows(x, events, pre, post):
    return [x[e - pre:e + post + 1] for e in events]


def _car(windows, pre):
    """Cumulative average response from the event bar (offset 0) to the end."""
    m = [statistics.fmean(col) for col in zip(*windows)]
    out, s = [], 0.0
    for v in m[pre:]:
        s += v
        out.append(s)
    return m, out


def stack(series, events, pre=5, post=10, placebos=500, seed=0, min_gap=None, dedupe=False) -> dict:
    """dedupe=True keeps only events at least min_gap apart (earliest first) so no window is counted twice.
    It does NOT undo contamination: a dropped event's response is still in the data, inside its neighbours' windows.
    When `overlapping` is large, the stacked response mixes neighbouring events - prefer naturally spaced events,
    or model overlaps explicitly (a regression with one dummy per event offset)."""
    x = [float(v) for v in series]
    if pre < 0 or post < 1:
        raise ValueError("need pre >= 0 and post >= 1")
    if any(int(e) != e for e in events):
        raise ValueError("event indices must be integers into the series")
    ok_ev = sorted({int(e) for e in events if pre <= e <= len(x) - post - 1})
    dropped = len(set(events)) - len(ok_ev)
    gap = min_gap if min_gap is not None else pre + post + 1
    overlapping = sum(1 for a, b in zip(ok_ev, ok_ev[1:]) if b - a < gap)
    if dedupe:
        kept = []
        for e in ok_ev:
            if not kept or e - kept[-1] >= gap:
                kept.append(e)
        ok_ev = kept
    if len(ok_ev) < 3:
        raise ValueError(f"only {len(ok_ev)} events fit inside the series - need at least 3")
    w = _windows(x, ok_ev, pre, post)
    mean_path, car_path = _car(w, pre)
    car = car_path[-1]
    # bootstrap over events for a CI of the final CAR
    rng = random.Random(f"stacking/{seed}")
    boots = []
    for _ in range(1000):
        samp = [w[rng.randrange(len(w))] for _ in w]
        boots.append(_car(samp, pre)[1][-1])
    boots.sort()
    # placebo: same number of random event dates from the same series
    lo, hi = pre, len(x) - post - 1
    null = []
    for _ in range(placebos):
        fake = [rng.randint(lo, hi) for _ in ok_ev]
        null.append(_car(_windows(x, fake, pre, post), pre)[1][-1])
    p = (1 + sum(abs(v) >= abs(car) for v in null)) / (placebos + 1)
    sd_null = statistics.pstdev(null) or float("nan")
    return {"n_events": len(ok_ev), "dropped_edge": dropped, "overlapping": overlapping,
            "mean_path": mean_path, "car_path": car_path, "car": car,
            "ci95": (boots[25], boots[974]), "placebo_p": p, "snr": car / sd_null if sd_null == sd_null else None}


def _selftest() -> bool:
    ok = {}
    rng = random.Random("stacking/selftest")
    n = 3000
    x = [rng.gauss(0, 1) for _ in range(n)]
    events = list(range(40, n - 40, 36))[:80]          # spaced 36 bars apart: no window overlaps another
    planted = list(x)
    for e in events:
        for k in (1, 2, 3):
            planted[e + k] += 0.5                     # a faint response: half a standard deviation for 3 bars
    r = stack(planted, events, pre=5, post=10, placebos=300)
    noise_car = stack(x, events, pre=5, post=10, placebos=20)["car"]
    # independent expected value: with no overlaps the planted bumps add exactly 3 x 0.5 = 1.5 to the CAR
    ok["a planted faint response is recovered exactly: planted CAR - noise CAR = 1.5 (3 bars x 0.5)"] = (
        abs((r["car"] - noise_car) - 1.5) < 1e-9 and r["ci95"][0] > 0 and r["placebo_p"] < 0.05)
    dense = sorted(rng.sample(range(20, n - 30), 160))
    pd = list(x)
    for e in dense:
        for k in (1, 2, 3):
            pd[e + k] += 0.5
    rdn = stack(pd, dense, pre=5, post=10, placebos=20)
    ok["overlapping windows contaminate the stack: the planted part exceeds 1.5"] = (
        rdn["overlapping"] > 0 and (rdn["car"] - stack(x, dense, pre=5, post=10, placebos=20)["car"]) > 1.6)
    ok["the response sits after the event, not before it"] = abs(r["mean_path"][4]) < 0.35 and r["mean_path"][6] > 0.2
    rn = stack(x, events, pre=5, post=10, placebos=300)
    ok["no planted response -> CI covers 0 and the placebo p is not small"] = (
        rn["ci95"][0] < 0 < rn["ci95"][1] and rn["placebo_p"] > 0.05)
    few = stack(planted, events[:10], pre=5, post=10, placebos=300)
    ok["10 events are much weaker evidence than 80 (signal-to-noise grows ~ sqrt N)"] = few["placebo_p"] > r["placebo_p"]
    edge = stack(planted, events + [2, n - 3], pre=5, post=10, placebos=50)
    ok["events too near the ends are dropped and counted"] = edge["dropped_edge"] == 2
    ok["overlapping event windows are counted"] = stack(planted, [100, 105, 400, 900], pre=5, post=10,
                                                        placebos=20)["overlapping"] == 1
    try:
        stack(x, [100, 200], pre=5, post=10)
        ok["planted bad input (fewer than 3 events) is rejected"] = False
    except ValueError:
        ok["planted bad input (fewer than 3 events) is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
