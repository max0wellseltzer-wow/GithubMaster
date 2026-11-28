"""slow-motion - upsample around a series' biggest event and split it into onset, peak and decay (backs slow-motion).

Finds the largest single step (the event), then slows the clip down: ONSET is the run of same-direction steps that
led into it, PEAK is where the move stopped (the extreme), DECAY is the way back - the bars to half recovery and to
full recovery of the move. The clip is replayed at `factor` frames per bar (linear interpolation) so the report can
say which frame carried the most motion. Linear interpolation invents no new information - it only spreads it.

    python slow_motion.py prices.csv --opt factor=4
    python slow_motion.py --selftest
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, diff, median  # noqa: E402

KINDS = {"series"}


def upsample(x, factor):
    out = []
    for a, b in zip(x, x[1:]):
        out += [a + (b - a) * j / factor for j in range(factor)]
    return out + [x[-1]]


def apply(subject, kind=None, factor=4, **opts) -> dict:
    kind, x = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"slow-motion reads a series, not {kind}")
    if len(x) < 5:
        raise ValueError("slow-motion needs at least 5 points")
    factor = max(1, int(factor))
    d = diff(x)
    e = max(range(len(d)), key=lambda i: abs(d[i]))
    s = 1 if d[e] > 0 else -1
    if d[e] == 0:
        raise ValueError("flat series - no event to slow down")
    thr = 0.5 * median([abs(v) for v in d])
    onset = e
    while onset > 0 and d[onset - 1] * s > 0 and abs(d[onset - 1]) >= thr:
        onset -= 1
    peak = e + 1
    while peak < len(x) - 1 and d[peak] * s > 0:
        peak += 1
    move = x[peak] - x[onset]
    half = full = None
    for j in range(peak + 1, len(x)):
        back = (x[peak] - x[j]) * s
        if half is None and back >= abs(move) / 2:
            half = j
        if back >= abs(move):
            full = j
            break
    lo, hi = max(0, onset - 1), min(len(x) - 1, (full or half or peak) + 1)
    clip = upsample(x[lo:hi + 1], factor)
    steps = diff(clip)
    hot = max(range(len(steps)), key=lambda i: abs(steps[i]))
    word = "rise" if s > 0 else "drop"
    f = [{"what": f"ONSET  bars {onset}->{e}: {e - onset} lead-in step(s) before the big bar, "
                  f"{x[onset]:.4g} -> {x[e]:.4g}", "phase": "onset", "start": onset, "bars": e - onset},
         {"what": f"PEAK   bars {e}->{peak}: the {word} itself, {x[e]:.4g} -> {x[peak]:.4g} "
                  f"({(x[peak] - x[e]) / max(1, peak - e):+.4g} per bar)", "phase": "peak", "start": e, "bars": peak - e},
         {"what": f"DECAY  from bar {peak}: half recovery " + (f"at bar {half} ({half - peak} bars)" if half else "NEVER in sample")
                  + ", full recovery " + (f"at bar {full} ({full - peak} bars)" if full else "NEVER in sample"),
          "phase": "decay", "start": peak, "bars": ((full or half or len(x) - 1) - peak)},
         {"what": f"FRAMES {len(clip)} frames at x{factor}: the hottest frame is {hot} "
                  f"(bar {lo + hot / factor:.2f}), moving {steps[hot]:+.4g} per frame", "phase": "frames",
          "start": lo, "bars": hi - lo}]
    rise_rate = move / max(1, peak - onset)
    decay_rate = (abs(move) / 2) / (half - peak) if half else 0.0
    summary = (f"{word} of {move:+.4g} at bar {e}: onset {e - onset} bar(s), peak at bar {peak}, "
               f"half-recovery {half - peak if half else 'never'} bar(s); in {abs(rise_rate):.3g}/bar, "
               f"out {decay_rate:.3g}/bar")
    return view("slow-motion", kind, f, summary, event_bar=e, onset=onset, peak=peak, half_recovery=half,
                full_recovery=full, move=round(move, 6), frames=len(clip), asymmetry=round(abs(rise_rate) / decay_rate, 3) if decay_rate else None)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["series"])
    st = v["stats"]
    ok["probe: the event is the 105.0 -> 98.2 drop at bar 7"] = st["event_bar"] == 7 and st["move"] < 0
    ok["probe: peak at bar 9 (97.5), half recovery at bar 12, full at bar 16"] = (
        st["peak"] == 9 and st["half_recovery"] == 12 and st["full_recovery"] == 16)
    spike = [10, 10, 10, 11, 13, 20, 18, 16, 15, 14, 12, 11, 10, 10]
    p = apply(spike)
    ok["planted spike: onset 2 lead-in bars, peak at bar 5, half recovery at bar 8 (15)"] = (
        p["stats"]["onset"] == 2 and p["stats"]["peak"] == 5 and p["stats"]["half_recovery"] == 8)
    ok["upsample keeps endpoints and adds factor-1 frames per bar"] = upsample([0, 4], 4) == [0, 1, 2, 3, 4]
    ok["frames count equals clip bars * factor + 1"] = p["stats"]["frames"] % 4 == 1
    ok["never-recovered move is said plainly"] = "NEVER" in apply([1, 1, 1, 1, 5, 6, 6, 6])["findings"][2]["what"]
    try:
        apply("the quick brown fox")
        ok["planted bad input (text) refused"] = False
    except ValueError:
        ok["planted bad input (text) refused"] = True
    return report(ok)


def main(argv):
    return run_cli("slow-motion", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
