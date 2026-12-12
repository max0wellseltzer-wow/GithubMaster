"""time-lapse - compress a long history into N frames and report the trend visible only when compressed (backs time-lapse).

The series is cut into N equal frames and each frame is its mean (a long exposure). The lens then compares two
viewers: one watching step by step (share of up steps, step noise) and one watching the time-lapse (share of up
frame-to-frame moves, the longest monotone run of frames, the frame slope per bar). A trend that the frames agree
on (>= 80 percent one way) while the steps look like a coin flip (< 65 percent) is VISIBLE ONLY WHEN COMPRESSED.
Bucket means hide anything shorter than a frame.

    python time_lapse.py prices.csv --opt frames=10
    python time_lapse.py --selftest
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, diff, mean, sd  # noqa: E402

KINDS = {"series"}


def frames_of(x, n):
    edges = [round(i * len(x) / n) for i in range(n + 1)]
    return [(edges[i], edges[i + 1], mean(x[edges[i]:edges[i + 1]])) for i in range(n)]


def _slope(xs, ys):
    mx, my = mean(xs), mean(ys)
    den = sum((a - mx) ** 2 for a in xs)
    return 0.0 if den == 0 else sum((a - mx) * (b - my) for a, b in zip(xs, ys)) / den


def apply(subject, kind=None, frames=8, **opts) -> dict:
    kind, x = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"time-lapse reads a series, not {kind}")
    n = max(3, min(int(frames), len(x) // 3))
    if len(x) < 9:
        raise ValueError("time-lapse needs at least 9 points (3 frames of 3)")
    fr = frames_of(x, n)
    fm = [m for _, _, m in fr]
    d, fd = diff(x), diff(fm)
    sign = 1 if fm[-1] >= fm[0] else -1
    step_agree = sum(v * sign > 0 for v in d) / len(d)
    frame_agree = sum(v * sign > 0 for v in fd) / len(fd)
    run = best = 1
    for a, b in zip(fd, fd[1:]):
        run = run + 1 if a * b > 0 else 1
        best = max(best, run)
    best = best + 1 if fd and fd[0] != 0 else best          # a run of k moves spans k+1 frames
    slope = _slope([(a + b - 1) / 2 for a, b, _ in fr], fm)
    snr = abs(slope) / sd(d) if sd(d) else float("inf")
    hidden = frame_agree >= 0.8 and step_agree < 0.65
    word = "up" if sign > 0 else "down"
    findings = [{"what": f"frame {i + 1}: bars {a}-{b - 1} mean {m:.4g}" + (f" ({fd[i - 1]:+.3g})" if i else ""),
                 "frame": i + 1, "mean": round(m, 6)} for i, (a, b, m) in enumerate(fr)]
    findings.insert(0, {"what": f"VERDICT {'trend VISIBLE ONLY WHEN COMPRESSED' if hidden else 'compression adds little'}: "
                                f"{frame_agree:.0%} of frame moves go {word} vs {step_agree:.0%} of single steps; "
                                f"longest monotone run {best} frames; slope {slope:+.3g}/bar = {snr:.2f} step-sd",
                        "frame": 0, "mean": None})
    summary = (f"{n} frames of ~{len(x) / n:.1f} bars: net {word} {fm[-1] - fm[0]:+.4g}; frames agree {frame_agree:.0%}, "
               f"steps agree {step_agree:.0%}" + ("; the trend is invisible bar by bar" if hidden else ""))
    return view("time-lapse", kind, findings, summary, frames=n, frame_agree=round(frame_agree, 3),
                step_agree=round(step_agree, 3), slope_per_bar=round(slope, 6), hidden_trend=hidden, monotone_run=best)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["series"])
    ok["probe: net up and frames mostly up"] = v["stats"]["slope_per_bar"] > 0 and v["stats"]["frame_agree"] >= 0.6
    ok["probe: frames = min(8, n//3) = 8"] = v["stats"]["frames"] == 8
    rng = random.Random("time-lapse/selftest")
    noisy = [100.0 + 0.02 * t + rng.gauss(0, 1.0) for t in range(400)]      # slow drift under loud noise
    p = apply(noisy, frames=8)
    ok["planted drift+noise: trend visible only when compressed"] = p["stats"]["hidden_trend"] is True
    q = apply([float(i) for i in range(30)])
    ok["planted clean ramp: steps already agree, so not hidden"] = q["stats"]["hidden_trend"] is False and q["stats"]["step_agree"] == 1.0
    ok["frames_of covers every bar exactly once"] = sum(b - a for a, b, _ in frames_of(list(range(23)), 5)) == 23
    ok["slope of a ramp is 1 per bar"] = abs(q["stats"]["slope_per_bar"] - 1.0) < 1e-9
    try:
        apply([1.0, 2.0, 3.0])
        ok["planted bad input (too short) refused"] = False
    except ValueError:
        ok["planted bad input (too short) refused"] = True
    return report(ok)


def main(argv):
    return run_cli("time-lapse", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
