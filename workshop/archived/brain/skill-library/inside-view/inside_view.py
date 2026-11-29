"""inside_view - a bottom-up estimate of a plan from its own steps (backs the inside-view skill). EPISTEMIC lens of
the point-of-view family; the twin of outside-view (which corrects this number from a reference class).

Each step's duration is parsed as a low-likely-high triple ("2-3-6h"), a range ("1-2 days" -> likely = midpoint) or
a single figure ("30 min" -> low 0.75x, high 1.5x). Units: min, h, d (= 8 working hours), w (= 40). Items may give
low / likely / high columns (or optimistic / most_likely / pessimistic, or one hours / estimate column). Steps with
no figure are IMPUTED at the median estimated step and flagged. PERT per step: mean (a + 4m + b) / 6, sd (b - a) / 6;
the plan total is the sum of means with sd = sqrt(sum of variances) (steps assumed independent - real plans
correlate, so the true spread is wider). Reported: the total, P80 (mean + 0.84 sd), the steps that drive the
variance and the share of the total that is imputed rather than estimated.

    python inside_view.py --selftest
    python inside_view.py <file|text> [--json]
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, label_of, load_subject, median, report, run_cli, sentences, view  # noqa: E402

NAME = "inside-view"
KINDS = {"plan", "text", "items", "table"}
UNIT = {"min": 1 / 60, "mins": 1 / 60, "minutes": 1 / 60, "m": 1 / 60, "h": 1, "hr": 1, "hrs": 1, "hours": 1,
        "hour": 1, "d": 8, "day": 8, "days": 8, "w": 40, "week": 40, "weeks": 40}
U = r"(minutes|mins?|m|hours?|hrs?|hr|h|days?|d|weeks?|w)\b"
N = r"(\d+(?:\.\d+)?)"


def parse(s: str):
    for pat, kind in ((rf"{N}\s*-\s*{N}\s*-\s*{N}\s*{U}", 3), (rf"{N}\s*(?:-|to)\s*{N}\s*{U}", 2), (rf"{N}\s*{U}", 1)):
        m = re.search(pat, s, re.I)
        if m:
            k = UNIT[m.group(kind + 1).lower()]
            v = [float(x) * k for x in m.groups()[:kind]]
            return tuple(v) if kind == 3 else (v[0], (v[0] + v[1]) / 2, v[1]) if kind == 2 else (0.75 * v[0], v[0], 1.5 * v[0])
    return None


def from_items(val):
    rows = []
    for i, it in enumerate(val):
        g = {k.lower(): v for k, v in it.items()}
        a = g.get("low", g.get("optimistic"))
        m = g.get("likely", g.get("most_likely", g.get("hours", g.get("estimate"))))
        b = g.get("high", g.get("pessimistic"))
        if m is None and a is None:
            rows.append((label_of(it, i), None))
        else:
            m = float(m if m is not None else (a + b) / 2)
            rows.append((label_of(it, i), (float(a if a is not None else 0.75 * m), m, float(b if b is not None else 1.5 * m))))
    return rows


def apply(subject, kind=None, **opts) -> dict:
    kd, val = load_subject(subject, kind)
    if kd not in KINDS:
        raise ValueError(f"inside-view decomposes plans or items, not {kd}")
    rows = from_items(val) if kd in ("items", "table") else [(s, parse(s)) for s in (val if kd == "plan" else sentences(val))]
    known = [t for _, t in rows if t]
    if len(rows) < 2:
        raise ValueError("inside-view needs at least 2 steps")
    if not known:
        raise ValueError("no step carries a duration to build from")
    mid = median([t[1] for t in known])
    imp = (median([t[0] for t in known]), mid, median([t[2] for t in known]))
    pert, f = [], []
    for name, t in rows:
        a, m, b = t or imp
        pert.append((name, (a + 4 * m + b) / 6, ((b - a) / 6) ** 2, t is None))
    total = sum(p[1] for p in pert)
    sdv = math.sqrt(sum(p[2] for p in pert))
    var = sum(p[2] for p in pert) or 1.0
    imputed = sum(p[1] for p in pert if p[3]) / total if total else 0.0
    for name, mu, v, im in sorted(pert, key=lambda p: -p[2]):
        f.append({"what": f"{mu:.2f}h +/- {math.sqrt(v):.2f} ({v / var:.0%} of variance){' IMPUTED' if im else ''} | {name[:60]}",
                  "step": name[:60], "mean_h": round(mu, 4), "var_share": round(v / var, 4), "imputed": im})
    p80 = total + 0.8416 * sdv
    return view(NAME, kd, f, f"bottom-up {total:.1f}h (sd {sdv:.1f}, P80 {p80:.1f}h) over {len(rows)} steps; "
                f"{sum(p[3] for p in pert)} imputed ({imputed:.0%} of the total); spread driver: {f[0]['step'][:40]}",
                total_h=round(total, 4), sd_h=round(sdv, 4), p80_h=round(p80, 4), imputed_share=round(imputed, 4))


def _selftest() -> bool:
    ok = {}
    try:
        apply(PROBES["plan"])
        ok["probe plan (no durations) is refused, not guessed"] = False
    except ValueError:
        ok["probe plan (no durations) is refused, not guessed"] = True
    ok["parse: triple, range, single and units"] = (
        parse("rebuild 2-3-6h") == (2, 3, 6) and parse("download 1-2 days") == (8, 12, 16)
        and parse("score 30 min") == (0.375, 0.5, 0.75))
    plan = ["download the stock bars 1-2-3h", "rebuild the cache 2-4-12h", "run the screener 30 min",
            "score the forward record", "land the change on main 1h", "tell Max the result"]
    p = apply(plan)
    ok["planted plan: the 2-4-12h cache rebuild drives the most variance"] = p["findings"][0]["step"].startswith("rebuild the cache")
    ok["planted plan: two steps imputed at the median step"] = sum(x["imputed"] for x in p["findings"]) == 2
    ok["planted plan: P80 above the mean total"] = p["stats"]["p80_h"] > p["stats"]["total_h"]
    it = apply([{"name": "a", "low": 1, "likely": 2, "high": 9}, {"name": "b", "low": 1, "likely": 1, "high": 1}])
    ok["planted items: PERT mean (1+8+9)/6 + 1 = 4, sd 8/6"] = (
        abs(it["stats"]["total_h"] - 4.0) < 1e-9 and abs(it["stats"]["sd_h"] - 8 / 6) < 1e-4)
    for label, bad in (("series", PROBES["series"]), ("one step", ["only step 2h"])):
        try:
            apply(bad)
            ok[f"planted bad input ({label}) is refused"] = False
        except ValueError:
            ok[f"planted bad input ({label}) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
