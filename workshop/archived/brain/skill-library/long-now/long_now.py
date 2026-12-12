"""long-now - project small per-step rates over 10, 100 and 1000 steps to show compounding (backs the long-now skill).

Finds the per-step rates in a subject - percents and bps in a text ("5 bps per trade", "0.3% a day"), a `rate`
opt, or a series (its mean step return if the values look like levels, its mean if they look like returns) - and
compounds each one two ways: as GROWTH, (1+r)^n, and as an EVENT chance per step, 1-(1-|r|)^n (the chance it has
happened at least once). It names the step count where the rate doubles or halves the base and where the event
becomes 50 percent and 95 percent likely. Assumes a constant, independent rate - the compounding is exact,
the constancy is not.

    python long_now.py "costs are 5 bps per trade"        python long_now.py --opt rate=0.001 x
    python long_now.py --selftest
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, numbers_with_units, mean, diff  # noqa: E402

KINDS = {"text", "series", "plan"}
HORIZONS = (10, 100, 1000)


def rates_in(kind, value):
    if kind == "series":
        if all(abs(v) < 1 for v in value):
            return [("mean of the series as a per-step rate", mean(value))]
        if min(value) <= 0:
            raise ValueError("a level series must be positive to read per-step returns")
        r = mean([b / a - 1 for a, b in zip(value, value[1:])])
        return [("mean per-step return of the series", r)]
    text = " ".join(value) if kind == "plan" else value
    out = []
    for v, unit, pos in numbers_with_units(text):
        if unit in ("%", "bps", "bp"):
            r = v / 100 if unit == "%" else v / 10000
            ctx = re.sub(r"\s+", " ", text[max(0, pos - 30):pos + 25]).strip()
            out.append((f"'{ctx}'", r))
    return out


def steps_to(target_mult, r):
    if r <= -1 or r == 0 or (target_mult > 1) != (r > 0):
        return None
    return math.log(target_mult) / math.log1p(r)


def event_steps(p, prob):
    p = abs(p)
    return None if p <= 0 or p >= 1 else math.log(1 - prob) / math.log1p(-p)


def apply(subject, kind=None, rate=None, **opts) -> dict:
    if rate is not None:
        kind, rates = "text", [("given rate", float(rate))]
    else:
        kind, value = load_subject(subject, kind)
        if kind not in KINDS:
            raise ValueError(f"long-now reads {sorted(KINDS)}, not {kind}")
        rates = rates_in(kind, value)
    if not rates:
        raise ValueError("no per-step rate found (write it as %, bps, or pass --opt rate=...)")
    findings = []
    for label, r in rates:
        grow = "  ".join(f"x{(1 + r) ** n:.4g} @ {n}" for n in HORIZONS)
        ev = "  ".join(f"{1 - (1 - min(abs(r), 1)) ** n:.1%} @ {n}" for n in HORIZONS)
        d2 = steps_to(2.0, r) or steps_to(0.5, r)
        e50, e95 = event_steps(r, 0.5), event_steps(r, 0.95)
        findings.append({"what": f"rate {r:+.4%}/step from {label}: growth {grow}; "
                                 f"{'doubles' if r > 0 else 'halves'} in {d2:.0f} steps" if d2 else
                                 f"rate {r:+.4%}/step from {label}: growth {grow}", "rate": r})
        if e50:
            findings.append({"what": f"  as an event chance: {ev}; coin-flip likely by step {e50:.0f}, "
                                     f"95% by step {e95:.0f}", "rate": r})
    r0 = max(rates, key=lambda lr: abs(lr[1]))[1]
    m1000 = (1 + r0) ** 1000
    summary = (f"{len(rates)} rate(s); the largest, {r0:+.4%}/step, compounds to x{(1 + r0) ** 100:.3g} over 100 "
               f"steps and x{m1000:.3g} over 1000 - " +
               ("negligible even at 1000 steps" if 0.9 < m1000 < 1.1 else "not negligible on a long horizon"))
    return view("long-now", kind, findings, summary, rates=[round(r, 8) for _, r in rates],
                x100=round((1 + r0) ** 100, 6), x1000=round(m1000, 6))


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    ok["probe text: '5 bps' is the one rate, 0.0005/step"] = v["stats"]["rates"] == [0.0005]
    ok["probe text: 5 bps compounds to x1.649 over 1000 steps"] = abs(v["stats"]["x1000"] - 1.0005 ** 1000) < 1e-6
    s = apply(PROBES["series"])
    ok["probe series: level series read as mean per-step return"] = s["kind"] == "series" and 0 < s["stats"]["rates"][0] < 0.01
    p = apply("x", rate=0.01)
    ok["planted 1%/step: x2.705 at 100, doubles in 70 steps"] = (abs(p["stats"]["x100"] - 1.01 ** 100) < 1e-6
                                                                 and "doubles in 70 steps" in p["findings"][0]["what"])
    ok["planted 1%/step event: 63.4% at 100 steps"] = "63.4% @ 100" in p["findings"][1]["what"]
    ok["steps_to halving for a negative rate"] = abs(steps_to(0.5, -0.01) - 68.97) < 0.01
    try:
        apply("no rates in this sentence at all")
        ok["planted bad input (no rate) refused"] = False
    except ValueError:
        ok["planted bad input (no rate) refused"] = True
    return report(ok)


def main(argv):
    return run_cli("long-now", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
