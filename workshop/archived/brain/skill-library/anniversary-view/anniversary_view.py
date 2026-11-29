"""anniversary-view - compare the same calendar point across prior cycles (backs the anniversary-view skill).

Stands at one point of a cycle (default: the last bar) and looks back exactly 1, 2, 3 ... periods to the same
point in every earlier cycle. For each anniversary it reads the level, the change over the `window` bars that LED
INTO it and the change over the `window` bars that FOLLOWED it. Then it ranks this cycle's lead-in against the
earlier ones and says what followed this calendar point before (how often up, by how much on average). Few cycles
mean a thin sample - the count is always printed. The period is given, not detected (see phase-fold).

    python anniversary_view.py monthly.csv --opt period=12 --opt window=3
    python anniversary_view.py --selftest
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, mean  # noqa: E402

KINDS = {"series"}


def apply(subject, kind=None, period=None, window=None, at=None, **opts) -> dict:
    kind, x = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"anniversary-view reads a series, not {kind}")
    n = len(x)
    p = int(period) if period else next((q for q in (12, 7, 4) if n >= 3 * q), None)
    if not p or p < 2 or n < 2 * p:
        raise ValueError(f"need at least 2 cycles of the period ({p}) - the series has {n} bars")
    w = int(window) if window else max(1, p // 4)
    if w >= p:
        raise ValueError("window must be shorter than the period")
    c = int(at) if at is not None else n - 1
    lead = lambda i: x[i] - x[i - w] if i - w >= 0 else None          # noqa: E731
    follow = lambda i: x[i + w] - x[i] if i + w < n else None         # noqa: E731
    prior = [c - j * p for j in range(1, n) if c - j * p >= 0]
    if not prior:
        raise ValueError("no earlier cycle reaches this calendar point")
    findings = []
    for j, i in enumerate(prior, 1):
        ld, fw = lead(i), follow(i)
        findings.append({"what": f"{j} cycle(s) ago (bar {i}): level {x[i]:.4g}, lead-in "
                                 f"{'n/a' if ld is None else f'{ld:+.4g}'}, next {w} bar(s) "
                                 f"{'n/a' if fw is None else f'{fw:+.4g}'}; now vs then {x[c] - x[i]:+.4g}",
                         "cycles_ago": j, "lead": ld, "follow": fw})
    cur = lead(c)
    leads = [f["lead"] for f in findings if f["lead"] is not None]
    rank = 1 + sum(v > cur for v in leads) if cur is not None else None
    fol = [f["follow"] for f in findings if f["follow"] is not None]
    up = sum(v > 0 for v in fol)
    head = (f"THIS cycle (bar {c}, phase {c % p} of {p}): lead-in {cur:+.4g} ranks {rank} of {len(leads) + 1} "
            f"anniversaries" if cur is not None else f"THIS cycle (bar {c}): no lead-in window")
    if fol:
        head += f"; after this point the series rose in {up}/{len(fol)} earlier cycles (mean {mean(fol):+.4g})"
    findings.insert(0, {"what": head, "cycles_ago": 0, "lead": cur, "follow": None})
    summary = (f"{len(prior)} earlier anniversaries at period {p}, window {w}: " + head.split(": ", 1)[1])
    return view("anniversary-view", kind, findings, summary, period=p, window=w, cycles=len(prior),
                lead_rank=rank, follow_up_share=round(up / len(fol), 3) if fol else None,
                follow_mean=round(mean(fol), 6) if fol else None)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["series"])
    ok["probe: 24 bars default to period 7 with 3 earlier anniversaries"] = (
        v["stats"]["period"] == 7 and v["stats"]["cycles"] == 3)
    ok["probe: anniversaries are bars 16, 9, 2"] = [f.get("cycles_ago") for f in v["findings"]][1:] == [1, 2, 3] and \
        "bar 16" in v["findings"][1]["what"] and "bar 2" in v["findings"][3]["what"]
    season = [0, 1, 2, 3, 4, 5, 4, 3, 2, 1]
    x = [10 * k + season[t % 10] for k in range(5) for t in range(10)]
    x = [v_ + 0.1 * i for i, v_ in enumerate(x)]
    p = apply(x, period=10, window=2, at=42)
    ok["planted: from phase 2 the next 2 bars rose in every earlier cycle"] = p["stats"]["follow_up_share"] == 1.0
    ok["planted: 4 earlier cycles reach phase 2"] = p["stats"]["cycles"] == 4
    q = apply(x, period=10, window=2, at=46)
    ok["planted: from phase 6 the next 2 bars fell in every earlier cycle"] = q["stats"]["follow_up_share"] == 0.0
    ok["lead rank is within 1..cycles+1"] = 1 <= v["stats"]["lead_rank"] <= v["stats"]["cycles"] + 1
    try:
        apply([1.0, 2.0, 3.0, 4.0, 5.0], period=4)
        ok["planted bad input (under 2 cycles) refused"] = False
    except ValueError:
        ok["planted bad input (under 2 cycles) refused"] = True
    return report(ok)


def main(argv):
    return run_cli("anniversary-view", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
