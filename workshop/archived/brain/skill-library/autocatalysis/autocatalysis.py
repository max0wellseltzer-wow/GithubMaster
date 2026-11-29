"""autocatalysis - spot a self-reinforcing loop before it runs away (backs the autocatalysis skill).

Fascination: autocatalysis. A reaction whose product catalyses its own formation doesn't grow steadily - it
accelerates, because more output means faster production. Compounding interest, viral spread, a feedback loop,
a runaway cost all share this signature: the growth RATE itself grows. This classifies a series as stable,
linear, exponential (autocatalytic, constant growth ratio > 1 - and reports the doubling time), or accelerating
(super-exponential), so you can catch a runaway while it is still small. Pure stdlib.

    from autocatalysis import classify_growth
    python autocatalysis.py --selftest   # 6/6; exponential is named with its doubling time; linear/stable are not
"""
from __future__ import annotations

import math
import sys


def _cov(a):
    m = sum(a) / len(a)
    if m == 0:
        return math.inf
    sd = (sum((v - m) ** 2 for v in a) / len(a)) ** 0.5
    return sd / abs(m)


def _r2(xs, ys) -> float:
    """R-squared of the least-squares line through (xs, ys); 1.0 when ys is constant (a perfect flat line)."""
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((a - mx) ** 2 for a in xs)
    syy = sum((b - my) ** 2 for b in ys)
    if syy == 0:
        return 1.0
    sxy = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
    return (sxy * sxy) / (sxx * syy) if sxx else 0.0


def classify_growth(series, tol: float = 0.1) -> dict:
    """Classify how a series grows. stable (barely changes), linear (constant increments), exponential /
    autocatalytic (constant ratio > 1, with a doubling time), or accelerating (increments themselves rising)."""
    x = [float(v) for v in series]
    n = len(x)
    if n < 3:
        return {"growth": "too short", "n": n}
    scale = max(abs(v) for v in x) or 1.0
    if (max(x) - min(x)) < tol * scale:
        return {"growth": "stable", "n": n}
    diffs = [x[i + 1] - x[i] for i in range(n - 1)]
    ratios = [x[i + 1] / x[i] for i in range(n - 1) if x[i] > 0]
    # Exponential means the GROWTH RATE (ratio - 1) is constant. Testing the ratio itself was the 2026-10-24 bug:
    # for 100 + 3i the ratios are 1.03 .. 1.016, a spread the ratio test could not see, so linear growth with a
    # large intercept was called autocatalytic. Fit both laws and let the better straight line decide.
    r2_lin = _r2(list(range(n)), x)
    r2_log = _r2(list(range(n)), [math.log(v) for v in x]) if all(v > 0 for v in x) else -1.0
    rates = [r - 1.0 for r in ratios]
    if len(ratios) == n - 1 and r2_log > 0.99 and r2_log > r2_lin and _cov(rates) < 3 * tol \
            and (sum(ratios) / len(ratios)) > 1.005:
        r = sum(ratios) / len(ratios)
        return {"growth": "exponential (autocatalytic)", "ratio": round(r, 4),
                "doubling": round(math.log(2) / math.log(r), 3), "n": n, "r2": round(r2_log, 4)}
    if _cov(diffs) < tol or (r2_lin > 0.99 and r2_lin >= r2_log and _cov(diffs) < 3 * tol):
        return {"growth": "linear", "slope": round(sum(diffs) / len(diffs), 4), "n": n, "r2": round(r2_lin, 4)}
    if all(diffs[i + 1] >= diffs[i] - 1e-12 for i in range(len(diffs) - 1)):
        return {"growth": "accelerating (super-linear)", "n": n}
    return {"growth": "irregular", "n": n}


def _selftest() -> bool:
    ok = {}
    exp = [1.1 ** k for k in range(30)]
    r = classify_growth(exp)
    ok["exponential growth is named autocatalytic"] = (r["growth"].startswith("exponential"))
    ok["its doubling time is reported (~7.27 for r=1.1)"] = (abs(r["doubling"] - 7.27) < 0.1)
    ok["linear growth is classified linear"] = (classify_growth([3 * k + 1 for k in range(30)])["growth"] == "linear")
    ok["a flat series is stable"] = (classify_growth([7] * 12)["growth"] == "stable")
    ok["a quadratic is accelerating (super-linear)"] = (
        classify_growth([k * k for k in range(1, 20)])["growth"].startswith("accelerating"))
    ok["too-short series is reported, not guessed"] = (classify_growth([1, 2])["growth"] == "too short")
    ok["linear with a large intercept (100 + 3i) is linear, not exponential (survey 2026-10-24)"] = (
        classify_growth([100 + 3 * k for k in range(30)])["growth"] == "linear")
    noisy = [100 + 3 * k + (0.4 if k % 3 == 0 else -0.3 if k % 3 == 1 else 0.1) for k in range(30)]
    ok["linear with small noise is still linear"] = (classify_growth(noisy)["growth"] == "linear")
    slow = classify_growth([100 * 1.02 ** k for k in range(40)])
    ok["2% compounding (100 * 1.02^i) is exponential with doubling ~35"] = (
        slow["growth"].startswith("exponential") and abs(slow["doubling"] - 35.0) < 0.5)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  exp -> {r['growth']} doubling {r.get('doubling')}")
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("autocatalysis is a library: from autocatalysis import classify_growth")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
