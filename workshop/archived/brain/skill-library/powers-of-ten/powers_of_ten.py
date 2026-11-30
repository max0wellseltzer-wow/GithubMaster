"""powers_of_ten - re-express a quantity at per-trade, per-day, per-year and per-decade scales
(backs the powers-of-ten skill).

Text: a bps, %, or $ quantity goes on the ladder when the words after it state its period (per day, daily, per year,
annual, per trade), or when it is a bps figure or stands near a cost word with no period stated, which is read as per
trade and marked assumed. A total, a budget or a share of something is not a rate, and neither is a % or $ with no cost
word near it: those are listed as not rates and never scaled. A ladder quantity is scaled to the other three scales
with `trades_per_day` (default 10) and `days_per_year` (default 252).
For bps and %, the lens also compounds it as a cost: what share of capital would be left after a year and after a
decade. It marks the first scale where the quantity becomes material (100 bps or $1,000 by default).
Series: the mean per-step percent change is the per-trade quantity, with `steps_per_day` (default 1).

    python powers_of_ten.py <file|text|series> [--opt trades_per_day=10] [--opt days_per_year=252] [--json]
    python powers_of_ten.py --selftest
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, mean, numbers_with_units, report, run_cli, view  # noqa: E402

KINDS = {"text", "series"}
SCALES = ("trade", "day", "year", "decade")
CONTEXT = [("day", re.compile(r"^\W{0,3}(?:\w+\s){0,2}?(?:per day|a day|daily|/day|each day)", re.I)),
           ("year", re.compile(r"^\W{0,3}(?:\w+\s){0,2}?(?:per year|a year|annual|annually|/yr|p\.?a\.?|yearly)", re.I)),
           ("trade", re.compile(r"^\W{0,3}(?:\w+\s){0,2}?(?:per trade|each trade|a trade|round trip)", re.I))]
STOCK = re.compile(r"\b(?:total|budget|in all|overall|capital|account|equity|portfolio|allocation|stake|shares? of|"
                   r"of (?:(?:the|a|an|each|every|our|his|her|their|its) )?"
                   r"(?:slice|book|account|capital|portfolio|budget|equity|bankroll|pot))\b", re.I)
COST = re.compile(r"\b(?:costs?|fees?|slippage|spreads?|commissions?|charges?|pays?|paid|spends?|drag|haircut|loses?)\b", re.I)


def ladder(v: float, base: str, tpd: float, dpy: float) -> dict:
    per_trade = {"trade": v, "day": v / tpd, "year": v / (tpd * dpy), "decade": v / (tpd * dpy * 10)}[base]
    return {"trade": per_trade, "day": per_trade * tpd, "year": per_trade * tpd * dpy, "decade": per_trade * tpd * dpy * 10}


def _near(text: str, pos: int, size: int = 4) -> str:
    """The words around the number at pos: `size` each side, never across a sentence end."""
    ends = [m.end() for m in re.finditer(r"[.!?;](?=\s)|\n", text)]
    start = max((e for e in ends if e <= pos), default=0)
    stop = min((e for e in ends if e > pos), default=len(text))
    return " ".join(text[start:pos].split()[-size:] + text[pos:stop].split()[:size + 1])


def quantities(text: str) -> list:
    out = []
    for v, unit, pos in numbers_with_units(text):
        dollar = pos > 0 and text[pos - 1] == "$"
        if unit not in ("bps", "bp", "%", "$", "usd") and not dollar:
            continue
        after = text[pos:pos + 40].split(None, 1)[-1] if " " in text[pos:pos + 40] else ""
        base = next((b for b, rx in CONTEXT if rx.search(after)), None)
        bps = v if unit in ("bps", "bp") else v * 100 if unit == "%" else None
        near = _near(text, pos)
        assumed = base is None and not STOCK.search(near) and (unit in ("bps", "bp") or COST.search(near) is not None)
        out.append({"value": v, "unit": "$" if dollar or unit in ("$", "usd") else unit,
                    "base": "trade" if assumed else base, "bps": bps, "assumed": assumed})
    return out


def apply(subject, kind=None, trades_per_day=10, days_per_year=252, steps_per_day=1, material_bps=100,
          material_usd=1000, **opts) -> dict:
    k, val = load_subject(subject, kind)
    if k not in KINDS:
        raise ValueError(f"powers-of-ten reads text or a series, not {k}")
    tpd, dpy = float(trades_per_day), float(days_per_year)
    if k == "series":
        if len(val) < 2 or any(a == 0 for a in val[:-1]):
            raise ValueError("need 2+ nonzero points")
        tpd = float(steps_per_day)
        qs = [{"value": mean((b - a) / a * 1e4 for a, b in zip(val, val[1:])), "unit": "bps", "base": "trade", "bps": None,
               "assumed": False}]
        qs[0]["bps"] = qs[0]["value"]
    else:
        qs = quantities(val)
    if not qs:
        raise ValueError("no bps, % or $ quantity found")
    findings, not_rates = [], []
    for q in qs:
        label = f"${q['value']:g}" if q["unit"] == "$" else f"{q['value']:g} {q['unit']}"
        if q["base"] is None:
            not_rates.append({"what": f"{label}: no scale stated, not a rate, so not scaled", "value": q["value"],
                              "unit": q["unit"], "not_rate": True})
            continue
        lad = ladder(q["bps"] if q["bps"] is not None else q["value"], q["base"], tpd, dpy)
        unit = "bps" if q["bps"] is not None else "$"
        limit = material_bps if unit == "bps" else material_usd
        material = next((s for s in SCALES if abs(lad[s]) >= limit), None)
        shown = ", ".join(f"{lad[s]:,.4g} {unit}/{s}" for s in SCALES)
        said = f"{label} per {q['base']}" + (" (assumed)" if q["assumed"] else "")
        f = {"what": f"{said} -> {shown}; material from the "
                     f"{material or 'never (not even per decade)'} scale", "ladder": {s: round(lad[s], 6) for s in SCALES},
             "base": q["base"], "material_from": material}
        if unit == "bps":
            n_year = tpd * dpy
            keep = math.exp(n_year * math.log1p(-lad["trade"] / 1e4)) if abs(lad["trade"]) < 1e4 else 0.0
            f["keep_year"], f["keep_decade"] = round(keep, 4), round(keep ** 10, 6)
            f["what"] += f"; as a compounding cost keeps {100 * keep:.1f}% of capital per year, {100 * keep ** 10:.2g}% per decade"
        findings.append(f)
    early = sum(1 for f in findings if f["material_from"] in ("trade", "day"))
    return view("powers-of-ten", k, findings + not_rates, f"{len(findings)} quantity(ies) on the trade/day/year/decade "
                                                         f"ladder; {early} already material per day or sooner; "
                                                         f"{len(not_rates)} not rates",
                trades_per_day=tpd, days_per_year=dpy, on_ladder=len(findings), not_rates=len(not_rates))


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    f = v["findings"][0]
    ok["probe: 5 bps read as per trade and scaled to 12,600 bps a year"] = (
        f["base"] == "trade" and abs(f["ladder"]["year"] - 12600) < 1e-6)
    ok["probe: 5 bps becomes material at the year scale"] = f["material_from"] == "year"
    ok["compounding: 5 bps x 2520 trades keeps about 28% a year"] = abs(f["keep_year"] - math.exp(2520 * math.log1p(-5e-4))) < 1e-4 and 0.27 < f["keep_year"] < 0.29
    p = apply("Slippage costs 2 bps per day on the book.", kind="text")
    ok["planted per-day context sets the base (2 bps/day -> 504 bps/year)"] = (
        p["findings"][0]["base"] == "day" and abs(p["findings"][0]["ladder"]["year"] - 504) < 1e-6)
    s = apply(PROBES["series"])
    ok["series: mean step change in bps is the per-trade rung"] = abs(
        s["findings"][0]["ladder"]["trade"] - mean((b - a) / a * 1e4 for a, b in zip(PROBES["series"], PROBES["series"][1:]))) < 1e-6
    ok["dollar quantities use the $1,000 material line"] = apply("The fee is $3 per trade.", kind="text")["findings"][0]["material_from"] == "year"
    b = apply("A $100 total budget, each plan takes 10% of the slice.", kind="text")
    ok["a total budget and a share of a slice are not rates: nothing on the ladder, nothing material"] = (
        b["stats"]["on_ladder"] == 0 and b["stats"]["not_rates"] == 2 and "0 already material" in b["summary"])
    n = apply("($100 on 2026-10-21, D175)", kind="text")
    ok["a dated sum with no cost word is not read as $100 per trade"] = n["stats"]["on_ladder"] == 0
    ok["a stated period wins over a nearby stock word"] = (
        apply("The total fee is $3 per day.", kind="text")["findings"][0]["base"] == "day")
    a = apply("Costs are small, maybe 5 bps. The budget is $100 in all.", kind="text")
    ok["a cost with no period is marked assumed and sits on the ladder before the not-rate"] = (
        "(assumed)" in a["findings"][0]["what"] and a["findings"][1].get("not_rate") is True)
    try:
        apply("No quantities in here at all.", kind="text")
        ok["planted bad input (no quantity) is refused"] = False
    except ValueError:
        ok["planted bad input (no quantity) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("powers-of-ten", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
