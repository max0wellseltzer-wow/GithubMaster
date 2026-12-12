"""squint - blur a series heavily and name its big shape: up, down, U, cap or flat (backs the squint skill).

    python squint.py --selftest
    python squint.py <file|series> [--opt width=0.25] [--json]
Blur = centred moving average over `width` of the series; shape from the blurred thirds against a 0.25-sd tolerance.
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, mean, report, run_cli, sd, view  # noqa: E402

NAME = "squint"


def blur(x: list, w: int) -> list:
    h = w // 2
    return [mean(x[max(0, i - h):i + h + 1]) for i in range(len(x))]


def classify(b: list, tol: float) -> str:
    n = len(b)
    s1, s2, s3 = mean(b[:n // 3]), mean(b[n // 3:2 * n // 3]), mean(b[2 * n // 3:])
    if max(s1, s2, s3) - min(s1, s2, s3) < tol:
        return "flat"
    if s2 < min(s1, s3) - tol / 2 and abs(s1 - s3) < (max(s1, s3) - s2):
        return "U"
    if s2 > max(s1, s3) + tol / 2 and abs(s1 - s3) < (s2 - min(s1, s3)):
        return "cap"
    return "up" if s3 > s1 else "down"


def apply(subject, kind=None, width=0.25, **opts) -> dict:
    k, x = load_subject(subject, kind)
    if k != "series":
        raise ValueError(f"squint reads a series, not {k}")
    if len(x) < 6:
        raise ValueError("squint needs at least 6 points")
    w = max(3, int(len(x) * float(width)))
    b = blur(x, w)
    tol = 0.25 * (sd(x) or 1e-12)
    shape = classify(b, tol)
    n = len(b)
    thirds = [mean(b[:n // 3]), mean(b[n // 3:2 * n // 3]), mean(b[2 * n // 3:])]
    detail = sum(abs(a - c) for a, c in zip(x, b)) / n
    f = [{"what": f"blurred thirds {thirds[0]:.4g} | {thirds[1]:.4g} | {thirds[2]:.4g} (tolerance {tol:.3g})"},
         {"what": f"blur width {w} of {n} points erases a mean {detail:.3g} of detail per point"},
         {"what": f"big shape: {shape}"}]
    for alt in (0.5, 2.0):
        f.append({"what": f"at half/double tolerance ({tol * alt:.3g}) the shape reads {classify(b, tol * alt)}"})
    return view(NAME, "series", f, f"squinting, the series is '{shape}'", shape=shape,
                thirds=[round(t, 4) for t in thirds], width=w)


def _selftest() -> bool:
    ok = {}
    ok["probe series squints to 'up'"] = apply(PROBES["series"])["stats"]["shape"] == "up"
    ok["planted parabola x^2 squints to 'U'"] = apply([float((i - 20) ** 2) for i in range(41)])["stats"]["shape"] == "U"
    ok["planted -x^2 squints to 'cap'"] = apply([float(-(i - 20) ** 2) for i in range(41)])["stats"]["shape"] == "cap"
    ok["planted falling ramp squints to 'down'"] = apply([100.0 - i for i in range(30)])["stats"]["shape"] == "down"
    ok["planted sawtooth noise squints to 'flat'"] = apply([10.0 + (i % 2) for i in range(40)])["stats"]["shape"] == "flat"
    try:
        apply(PROBES["text"])
        ok["planted bad input (text) is refused"] = False
    except ValueError:
        ok["planted bad input (text) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
