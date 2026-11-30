"""Mechanical versions of the doubt-mind moves that can be computed: p-floor, magnitude, exploding means, mutants, verdict word.

Move 6: `p_floor` computes the smallest p a permutation/shuffle test can ever report (1/(n+1)) and compares it with
the multiple-testing threshold (alpha / n_tests); if the floor is above the threshold the verdict is UNDERPOWERED,
not "no edge". Move 2: `magnitude_check` compounds a per-period ratio over a year and says IMPOSSIBLE when the
implied annual factor is beyond a plausible bound (2.4x volume per week = 2.4**52). Move 12 (and the move-2 fix):
`mean_check` compares the mean with the median and the log2 (geometric) mean of ratios and flags a mean ruled by a
few tiny-denominator values. Move 4: `mutant_survivors` runs a test against planted-bug variants and returns the
ones the test fails to kill. Move 9: `verdict_problems` refuses a report with no verdict word (TRUSTED / FRAGILE /
UNDERPOWERED / NOT VERIFIED), or FRAGILE without reasons. The judgment moves (1, 3, 5, 7, 8, 10, 11, 13, 14) stay
in your head; this only removes the arithmetic excuses.

Usage:
    from doubt_checks import p_floor, magnitude_check, mean_check, mutant_survivors, verdict_problems
    p_floor(49, 10)             -> {"floor": 0.02, "threshold": 0.005, "verdict": "UNDERPOWERED", ...}
    magnitude_check(2.4, 52)    -> {"verdict": "IMPOSSIBLE", ...}
    python doubt_checks.py --selftest
"""
import math
import re
import statistics
import sys

VERDICT_WORDS = ("TRUSTED", "FRAGILE", "UNDERPOWERED", "NOT VERIFIED")


def p_floor(n_permutations, n_tests=1, alpha=0.05):
    """Smallest reachable permutation p vs the Bonferroni threshold; and permutations needed to make it reachable."""
    if n_permutations < 1 or n_tests < 1:
        raise ValueError("need n_permutations >= 1 and n_tests >= 1")
    floor = 1.0 / (n_permutations + 1)
    threshold = alpha / n_tests
    needed = max(1, math.floor(1.0 / threshold) - 2)  # start just below; step up to smallest n with 1/(n+1) < threshold
    while 1.0 / (needed + 1) >= threshold:
        needed += 1
    return {"floor": floor, "threshold": threshold, "reachable": floor < threshold,
            "verdict": "OK" if floor < threshold else "UNDERPOWERED", "permutations_needed": needed}


def magnitude_check(ratio_per_period, periods_per_year, max_annual_factor=100.0):
    """Compound a per-period growth ratio over a year; a factor beyond max_annual_factor cannot be the world."""
    if ratio_per_period <= 0:
        return {"annual_factor": None, "verdict": "IMPOSSIBLE", "why": "non-positive ratio"}
    log_annual = periods_per_year * math.log(ratio_per_period)
    annual = math.exp(log_annual) if log_annual < 700 else float("inf")
    bad = annual > max_annual_factor or annual < 1.0 / max_annual_factor
    return {"annual_factor": annual, "verdict": "IMPOSSIBLE" if bad else "PLAUSIBLE",
            "why": "x%.3g per year: suspect the STATISTIC, not the world" % annual if bad else "within bounds"}


def mean_check(values, ratios=False, blowup=3.0):
    """Flag a mean ruled by a few values. For ratios, compare with the log2 (geometric) mean."""
    vals = [float(v) for v in values]
    if not vals:
        raise ValueError("empty")
    mean, med = statistics.fmean(vals), statistics.median(vals)
    out = {"mean": mean, "median": med}
    spread = statistics.median([abs(v - med) for v in vals]) or (abs(med) * 0.01) or 1e-12
    explodes = abs(mean - med) > blowup * spread * max(1.0, math.sqrt(len(vals)) / 3)
    if ratios:
        if min(vals) <= 0:
            raise ValueError("ratios must be positive")
        g = 2 ** statistics.fmean(math.log2(v) for v in vals)
        out["log2_mean_as_ratio"] = g
        explodes = explodes or (mean / g > 1.5)
    out["verdict"] = "EXPLODES: report the median (or log2 mean); print the mean only with a warning" if explodes else "OK"
    return out


def mutant_survivors(test, good, mutants):
    """test(impl) -> bool (True = test passed). Returns names of mutants the test failed to kill.
    Raises if the test fails on the good implementation (a red test on good code proves nothing)."""
    if not test(good):
        raise AssertionError("test fails on the good implementation")
    return [name for name, impl in mutants.items() if _passes(test, impl)]


def _passes(test, impl):
    try:
        return bool(test(impl))
    except Exception:
        return False


def verdict_problems(report):
    """[] if the report ends with a named verdict; otherwise what is missing."""
    found = [w for w in VERDICT_WORDS if re.search(r"\b" + w + r"\b", report)]
    if not found:
        return ["no verdict word (one of: %s)" % ", ".join(VERDICT_WORDS)]
    if "FRAGILE" in found and not re.search(r"FRAGILE\b[^\n]*?(because|:|-|—)\s*\S", report):
        return ["FRAGILE without its failing reasons"]
    return []


def _selftest():
    ok = True

    def check(cond, desc):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + desc)
        ok = ok and bool(cond)

    r = p_floor(49, 10)
    check(abs(r["floor"] - 0.02) < 1e-12 and r["verdict"] == "UNDERPOWERED", "49 shuffles charged for 10 tests is UNDERPOWERED (floor 0.02 > 0.005)")
    check(p_floor(r["permutations_needed"], 10)["reachable"] and not p_floor(r["permutations_needed"] - 1, 10)["reachable"],
          "permutations_needed is the exact smallest count that makes the verdict reachable (%d)" % r["permutations_needed"])
    check(magnitude_check(2.4, 52)["verdict"] == "IMPOSSIBLE" and magnitude_check(1.002, 52)["verdict"] == "PLAUSIBLE",
          "2.4x/week compounds to impossible; 0.2%/week is plausible")

    ratios = [1.0, 1.05, 0.95, 1.02, 0.98, 1.01, 0.99, 1.03, 0.97, 60.0]  # one illiquid name with a tiny denominator
    mc = mean_check(ratios, ratios=True)
    check(mc["verdict"].startswith("EXPLODES") and mc["log2_mean_as_ratio"] < 1.6 and mc["mean"] > 6,
          "a mean ruled by one tiny-denominator ratio is flagged; log2 mean stays sane")
    check(mean_check([1.0, 1.02, 0.98, 1.01, 0.99, 1.0], ratios=True)["verdict"] == "OK", "a well-behaved set is not flagged")

    good = lambda xs: sorted(xs)
    weak_test = lambda f: f([1, 2, 3]) == [1, 2, 3]
    strong_test = lambda f: f([3, 1, 2]) == [1, 2, 3] and f([]) == []
    mutants = {"identity": lambda xs: list(xs), "reverse": lambda xs: sorted(xs, reverse=True)}
    check(mutant_survivors(weak_test, good, mutants) == ["identity"], "a first-run-green weak test lets a planted mutant SURVIVE (caught)")
    check(mutant_survivors(strong_test, good, mutants) == [], "a real test kills every planted mutant")
    try:
        mutant_survivors(strong_test, lambda xs: xs, mutants)
        check(False, "test that is red on 'good' code is refused")
    except AssertionError:
        check(True, "test that is red on 'good' code is refused")

    check(verdict_problems("Hit rate 54%. Looks good.") != [] and verdict_problems("Verdict: TRUSTED") == []
          and verdict_problems("Verdict: FRAGILE") != [] and verdict_problems("FRAGILE: fails on 2025 holdout") == [],
          "missing verdict and reasonless FRAGILE are refused; named verdicts pass")
    return ok


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
