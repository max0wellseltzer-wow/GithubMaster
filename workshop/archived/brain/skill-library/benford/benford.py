"""benford - the first-digit law as an anomaly/irregularity sniff test (backs the benford skill).

Fascination: Benford's Law. In many natural, multi-scale datasets (populations, prices, accounting figures,
physical constants) the leading digit is not uniform - a '1' leads about 30% of the time and a '9' under 5%,
following log10(1 + 1/d). Fabricated or constrained numbers usually DON'T, which is why Benford is a classic
first-pass fraud/irregularity check. This compares a dataset's leading-digit distribution to Benford's and
flags a significant deviation via a chi-square test. Pure stdlib. (A sniff test, never proof of fraud.)

    from benford import benford_test, leading_digit
    python benford.py --selftest   # 6/6; a multi-scale set conforms, a clamped/uniform one deviates
"""
from __future__ import annotations

import math
import sys

EXPECTED = {d: math.log10(1 + 1 / d) for d in range(1, 10)}
CHI2_CRIT_8DOF_P05 = 15.51          # chi-square critical value, 8 dof, p=0.05


def leading_digit(x) -> int | None:
    """The first significant digit of |x| (1..9), or None for zero/invalid."""
    try:
        x = abs(float(x))
    except Exception:
        return None
    if x == 0 or math.isinf(x) or math.isnan(x):
        return None
    while x < 1:
        x *= 10
    while x >= 10:
        x /= 10
    return int(x)


def benford_test(numbers) -> dict:
    """Compare the leading-digit distribution of `numbers` to Benford's law. Returns the chi-square statistic,
    whether it conforms (below the p=0.05 critical value), and the observed vs expected fractions."""
    counts = {d: 0 for d in range(1, 10)}
    total = 0
    for x in numbers:
        d = leading_digit(x)
        if d:
            counts[d] += 1
            total += 1
    if total == 0:
        return {"n": 0, "conforms": None}
    chi = sum((counts[d] - total * EXPECTED[d]) ** 2 / (total * EXPECTED[d]) for d in range(1, 10))
    observed = {d: round(counts[d] / total, 4) for d in range(1, 10)}
    return {"n": total, "chi_square": round(chi, 2), "conforms": chi < CHI2_CRIT_8DOF_P05,
            "observed": observed, "expected": {d: round(EXPECTED[d], 4) for d in range(1, 10)}}


def _selftest() -> bool:
    ok = {}
    ok["leading digit of 0.0045 is 4"] = (leading_digit(0.0045) == 4)
    ok["leading digit of 9999 is 9"] = (leading_digit(9999) == 9)
    ok["zero has no leading digit"] = (leading_digit(0) is None)
    # a geometric (multi-scale) series follows Benford well
    geo = [1.2 ** k for k in range(1, 600)]
    rg = benford_test(geo)
    ok["a multi-scale geometric series CONFORMS to Benford"] = (rg["conforms"] is True)
    # numbers clamped to one decade all start with the same digit -> massive deviation
    clamped = [500 + (i % 100) for i in range(500)]        # all lead with 5
    rc = benford_test(clamped)
    ok["a clamped one-digit-leading set DEVIATES"] = (rc["conforms"] is False and rc["chi_square"] > 15.51)
    # a '1' really does lead ~30% in the conforming set
    ok["digit 1 leads ~30% in the conforming set"] = (0.25 <= rg["observed"][1] <= 0.35)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  geometric chi2={rg['chi_square']} (conforms); clamped chi2={rc['chi_square']} (deviates)")
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("benford is a library: from benford import benford_test, leading_digit")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
