"""small_multiples - split data into many small panels and measure sign agreement across them
(backs the small-multiples skill).

The series is cut into k consecutive panels for k = 3, 4, 6, 8, keeping only splits with 3+ points per panel. In each
panel the lens fits the least-squares slope and takes the mean step. It then counts how many panels agree with the
whole-sample sign of each. One dissenting panel in eight is a detail; four is a coin flip. The lens names the
dissenting panels with their index ranges, so you can look at exactly the slices that contradict the headline.

    python small_multiples.py <series> [--opt panels=6] [--json]
    python small_multiples.py --selftest
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, diff, load_subject, mean, report, run_cli, view  # noqa: E402

KINDS = {"series"}


def slope(y):
    t = range(len(y))
    mt, my = mean(t), mean(y)
    vt = sum((a - mt) ** 2 for a in t)
    return sum((a - mt) * (b - my) for a, b in zip(t, y)) / vt


def cut(n, k):
    edges = [round(i * n / k) for i in range(k + 1)]
    return [(edges[i], edges[i + 1]) for i in range(k)]


def apply(subject, kind=None, panels=None, **opts) -> dict:
    k, x = load_subject(subject, kind)
    if k not in KINDS or len(x) < 9:
        raise ValueError(f"small-multiples needs a series of 9+ points, got {k}")
    ks = [int(panels)] if panels else [p for p in (3, 4, 6, 8) if len(x) // p >= 3]
    whole_s, whole_m = slope(x), mean(diff(x))
    findings, agree_all = [], []
    for kk in ks:
        ps = cut(len(x), kk)
        rows = [(a, b, slope(x[a:b]), mean(diff(x[a:b]))) for a, b in ps if b - a >= 3]
        if len(rows) < 2:
            continue
        ag_s = sum(s * whole_s > 0 for _, _, s, _ in rows) / len(rows)
        ag_m = sum(m * whole_m > 0 for _, _, _, m in rows) / len(rows)
        dissent = [f"{a}-{b - 1}" for a, b, s, _ in rows if s * whole_s <= 0]
        agree_all.append(ag_s)
        findings.append({"what": f"{kk} panels: {100 * ag_s:.0f}% agree with the whole slope sign, {100 * ag_m:.0f}% with "
                                 f"the mean-step sign; dissenting panels {dissent or 'none'}",
                         "panels": kk, "agree_slope": round(ag_s, 3), "agree_mean": round(ag_m, 3), "dissent": dissent})
    if not findings:
        raise ValueError("no panel split had 3+ points per panel")
    worst = min(findings, key=lambda f: f["agree_slope"])
    return view("small-multiples", k, findings,
                f"whole-sample slope {whole_s:+.4g}/step; panel agreement {100 * min(agree_all):.0f}%-"
                f"{100 * max(agree_all):.0f}% (worst at {worst['panels']} panels)",
                whole_slope=round(whole_s, 6), min_agree=round(min(agree_all), 3))


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["series"])
    ok["probe: 24 points -> splits of 3, 4, 6, 8 panels"] = [f["panels"] for f in v["findings"]] == [3, 4, 6, 8]
    ok["probe: positive whole slope"] = v["stats"]["whole_slope"] > 0
    saw = [10.0 * p - i for p in range(6) for i in range(5)]          # each panel falls, the staircase rises
    p = apply(saw, panels=6)
    ok["planted sawtooth: whole slope up, 0% of 6 panels agree"] = p["stats"]["whole_slope"] > 0 and p["stats"]["min_agree"] == 0
    ok["planted sawtooth: all six panels named as dissent"] = len(p["findings"][0]["dissent"]) == 6
    ok["cut helper covers the series exactly"] = cut(10, 3) == [(0, 3), (3, 7), (7, 10)]
    line = [float(i) for i in range(24)]
    ok["planted clean line: every panel agrees"] = apply(line)["stats"]["min_agree"] == 1.0
    try:
        apply(PROBES["items"])
        ok["planted bad input (items) is refused"] = False
    except ValueError:
        ok["planted bad input (items) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("small-multiples", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
