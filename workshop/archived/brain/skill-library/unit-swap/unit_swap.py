"""unit_swap - find numbers with units in a text and convert them into alternative units such as time into money
(backs the unit-swap skill).

The lens finds each number with a unit in the text. Time (ms to years) becomes hours, then dollars at `rate` per
hour (default 50), plus a share of a 40-hour week. Money ($5, 5 USD, 5 dollars, $5k) becomes hours of work at the
same rate and bps of `notional` (default $10,000). Basis points and percents become dollars on the notional. It uses
its own unit regex, with a word boundary after the unit, so "24 skills" is not read as 24 seconds and "21, D175" is not
read as 21 days. A bar size ("1h bars", "2h signal, 6h and 14h filters", "timeframes 1h, 4h") is a chart setting, not a
length of time, so it is not counted.

    python unit_swap.py <file|text> [--opt rate=50] [--opt notional=10000] [--json]
    python unit_swap.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, view  # noqa: E402

KINDS = {"text"}
HOURS = {"ms": 1 / 3.6e6, "millisecond": 1 / 3.6e6, "s": 1 / 3600, "sec": 1 / 3600, "second": 1 / 3600,
         "min": 1 / 60, "minute": 1 / 60, "h": 1, "hr": 1, "hour": 1, "d": 24, "day": 24, "wk": 168, "week": 168,
         "mo": 730, "month": 730, "y": 8766, "yr": 8766, "year": 8766}
QTY = re.compile(r"(\$\s?)?(?<![\w.])(\d+(?:,\d{3})*(?:\.\d+)?)\s*(k\b|K\b|m\b|M\b)?\s*"
                 r"(milliseconds?|ms|seconds?|secs?|s|minutes?|mins?|hours?|hrs?|h|days?|d|weeks?|wks?|months?|mo|"
                 r"years?|yrs?|y|bps|bp|%|usd|dollars?)?(?![A-Za-z0-9])", re.I)
_SIZE = r"\d+\s?(?:mins?|m|hours?|hrs?|h|days?|d|weeks?|wks?|w)"
_LIST = r"(?:,\s*(?:and\s+)?|\s+and\s+|\s+or\s+|\s*/\s*)"
BAR_AFTER = re.compile(rf"(?:{_LIST}{_SIZE})*\s*(?:bars?|candles?|charts?|timeframes?|signals?|filters?|exits?|context)\b", re.I)
BAR_BEFORE = re.compile(rf"\b(?:timeframes?|charts?|bar sizes?|candles?)(?::|\s+of|\s+on)?\s+(?:{_SIZE}{_LIST})*$", re.I)


def find(text: str) -> list:
    out = []
    for m in QTY.finditer(text):
        dollar, num, mult, unit = m.group(1), m.group(2), (m.group(3) or "").lower(), (m.group(4) or "").lower()
        v = float(num.replace(",", "")) * {"k": 1e3, "m": 1e6}.get(mult, 1)
        if dollar or unit in ("usd", "dollar", "dollars"):
            out.append(("money", v, m.group(0).strip()))
        elif unit in ("bps", "bp"):
            out.append(("bps", v, m.group(0).strip()))
        elif unit == "%":
            out.append(("bps", v * 100, m.group(0).strip()))
        elif unit:
            base = unit.rstrip("s") if unit not in ("s", "ms") else unit
            bar_size = BAR_AFTER.match(text, m.end()) or BAR_BEFORE.search(text[:m.start()])
            if base in HOURS and not bar_size:
                out.append(("time", v * HOURS[base], m.group(0).strip()))
    return out


def apply(subject, kind=None, rate=50, notional=10000, **opts) -> dict:
    k, text = load_subject(subject, kind or "text")
    if k not in KINDS:
        raise ValueError(f"unit-swap reads text, not {k}")
    rate, notional = float(rate), float(notional)
    qs = find(text)
    if not qs:
        raise ValueError("no number with a time, money, bps or % unit found")
    findings, totals = [], {"hours": 0.0, "usd": 0.0}
    for typ, v, raw in qs:
        if typ == "time":
            usd = v * rate
            what = f"{raw} = {v:.4g} h = ${usd:,.2f} at ${rate:g}/h = {100 * v / 40:.3g}% of a 40-hour week"
            totals["hours"] += v
            totals["usd"] += usd
            findings.append({"what": what, "type": typ, "hours": round(v, 6), "usd": round(usd, 4)})
        elif typ == "money":
            what = f"{raw} = {v / rate:.3g} h of work at ${rate:g}/h = {1e4 * v / notional:,.4g} bps of ${notional:,.0f}"
            totals["usd"] += v
            findings.append({"what": what, "type": typ, "usd": v, "hours": round(v / rate, 6),
                             "bps": round(1e4 * v / notional, 6)})
        else:
            usd = v / 1e4 * notional
            what = f"{raw} = ${usd:,.2f} on ${notional:,.0f} = {usd / rate:.3g} h of work at ${rate:g}/h"
            findings.append({"what": what, "type": typ, "bps": v, "usd": round(usd, 6), "hours": round(usd / rate, 6)})
    return view("unit-swap", k, findings, f"{len(findings)} quantity(ies) swapped; time found adds up to "
                                         f"{totals['hours']:.3g} h = ${totals['hours'] * rate:,.0f}",
                rate=rate, notional=notional, total_hours=round(totals["hours"], 6))


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    ok["probe: 5 bps found and worth $5 on $10,000"] = any(f["type"] == "bps" and f["usd"] == 5 for f in v["findings"])
    ok["probe: 'next week' has no number, so no time quantity"] = not any(f["type"] == "time" for f in v["findings"])
    p = apply("The rebuild takes 3 hours and the review 90 min. The fee is $200 and 24 skills ran.")
    by = [(f["type"], f["hours"]) for f in p["findings"]]
    ok["planted: 3 hours -> $150 and 90 min -> 1.5 h"] = ("time", 3.0) in by and ("time", 1.5) in by and p["findings"][0]["usd"] == 150
    ok["planted: $200 -> 4 hours of work"] = ("money", 4.0) in by
    ok["'24 skills' is not read as 24 seconds"] = len(p["findings"]) == 3
    ok["percent and $k parse (2% -> $200, $1.5k -> 30 h)"] = (
        apply("Costs 2% and $1.5k.")["findings"][0]["usd"] == 200 and apply("Costs $1.5k.")["findings"][0]["hours"] == 30)
    b = apply("GT251 ran on 1h bars and 4h bars for 3 hours.")
    ok["bar sizes are not hours of work"] = b["stats"]["total_hours"] == 3
    ok["a bar-size list with roles is not hours of work"] = (
        apply("It reads 2h signal, 6h and 14h filters, 1d context for 90 min.")["stats"]["total_hours"] == 1.5)
    ok["'timeframes 1h, 4h and 1d' is not hours of work"] = (
        apply("Use timeframes 1h, 4h and 1d for 3 hours.")["stats"]["total_hours"] == 3)
    ok["'3 hours of bars' is still 3 hours"] = apply("It took 3 hours of bars.")["stats"]["total_hours"] == 3
    d = apply("($100 on 2026-10-21, D175)")
    ok["a date and a ruling id are not 21 days: one sum of money and no time"] = (
        [f["type"] for f in d["findings"]] == ["money"] and d["stats"]["total_hours"] == 0)
    ok["a thousands comma still parses (1,000 h)"] = apply("It took 1,000 h.")["stats"]["total_hours"] == 1000
    try:
        apply("Nothing measurable is said here.")
        ok["planted bad input (no units) is refused"] = False
    except ValueError:
        ok["planted bad input (no units) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("unit-swap", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
