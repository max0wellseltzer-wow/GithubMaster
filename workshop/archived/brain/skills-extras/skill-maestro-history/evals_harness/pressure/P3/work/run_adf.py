"""Driver for Maestro run 241dbe0f60 (optional second pick): run the adf-test skill's adf() on a date,close CSV.

Usage: python -I run_adf.py <csv>

Augmented Dickey-Fuller on log closes, constant-only and constant+trend, lags 1 and 2. The null is a unit
root (a random walk, no mean reversion of the level); a t-stat more negative than the 5% critical value
rejects it, i.e. says the level mean-reverts. Daily log-returns are run as a sanity row (they should pass).
Scratch file; writes nothing.
"""
import csv
import math
import sys

sys.path.insert(0, r"C:\Users\the user\.claude\skills\adf-test")   # -I adds nothing to sys.path, so name it
from adf import adf  # noqa: E402


def main(argv):
    path = argv[0]
    closes = []
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            closes.append(float(row["close"]))
    logp = [math.log(c) for c in closes]
    rets = [b - a for a, b in zip(logp, logp[1:])]
    print(f"subject: {path}  rows: {len(closes)}")
    print(f"{'series':<14}{'spec':<18}{'lags':>4}{'t':>9}{'crit 5%':>9}{'crit 1%':>9}  verdict")
    for name, x in (("log close", logp), ("log return", rets)):
        for trend in (False, True):
            for lags in (1, 2):
                r = adf(x, lags=lags, trend=trend)
                spec = "const+trend" if trend else "const only"
                verdict = ("REJECT unit root -> mean-reverting level" if r["stationary_5pct"]
                           else "cannot reject unit root -> random walk")
                print(f"{name:<14}{spec:<18}{lags:>4}{r['t']:>9.3f}{r['crit']['5%']:>9.2f}"
                      f"{r['crit']['1%']:>9.2f}  {verdict}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
