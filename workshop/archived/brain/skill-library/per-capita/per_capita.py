"""per_capita - normalize values by a denominator and report how the ranking changes (backs the per-capita skill).

For each numeric value column V and each other numeric column D as the denominator, the lens ranks the items by
V/D and compares that with the raw V ranking. It reports the Spearman rank correlation between the two, whether the
leader changes and which item moves most. A denominator with a zero or with mixed signs is skipped, because the
ratio is then meaningless, and the skip is reported. `value=` and `denom=` restrict the sweep.

    python per_capita.py <items.json|table.csv> [--opt value=sharpe] [--opt denom=drawdown] [--json]
    python per_capita.py --selftest
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, corr, load_subject, ranks, report, run_cli, view  # noqa: E402

KINDS = {"items", "table"}


def label_of(rows):
    key = next((k for k in rows[0] if isinstance(rows[0][k], str) and len({str(r[k]) for r in rows}) == len(rows)), None)
    return [str(r[key]) if key else f"#{i}" for i, r in enumerate(rows)]


def apply(subject, kind=None, value=None, denom=None, **opts) -> dict:
    k, rows = load_subject(subject, kind)
    if k not in KINDS or len(rows) < 2:
        raise ValueError(f"per-capita reads 2+ items or table rows, not {k}")
    num = [c for c in rows[0] if all(isinstance(r.get(c), (int, float)) and not isinstance(r.get(c), bool) for r in rows)]
    if len(num) < 2:
        raise ValueError("need a value column and a denominator column")
    names = label_of(rows)
    findings, skipped = [], []
    for v in ([value] if value else num):
        for d in ([denom] if denom else num):
            if d == v:
                continue
            ds = [r[d] for r in rows]
            if any(x == 0 for x in ds) or (min(ds) < 0 < max(ds)):
                skipped.append(d)
                continue
            raw = [r[v] for r in rows]
            per = [r[v] / r[d] for r in rows]
            rr, rp = ranks([-x for x in raw]), ranks([-x for x in per])          # rank 1 = largest
            rho = corr(rr, rp) if len(rows) >= 3 else (1.0 if rr == rp else -1.0)
            lead_raw, lead_per = names[rr.index(min(rr))], names[rp.index(min(rp))]
            mover = max(range(len(rows)), key=lambda i: abs(rr[i] - rp[i]))
            findings.append({"what": f"{v} per {d}: leader {lead_raw} -> {lead_per}; rank agreement {rho:+.2f}; "
                                     f"biggest mover {names[mover]} #{rr[mover]:g} -> #{rp[mover]:g}",
                             "value": v, "denom": d, "rho": round(rho, 3), "leader_raw": lead_raw,
                             "leader_per": lead_per, "mover": names[mover]})
    if not findings:
        raise ValueError("every candidate denominator had a zero or mixed signs")
    findings.sort(key=lambda f: f["rho"])
    changed = sum(f["leader_raw"] != f["leader_per"] for f in findings)
    return view("per-capita", k, findings, f"{len(findings)} value/denominator views; leader changes in {changed}; "
                                          f"lowest rank agreement {findings[0]['rho']:+.2f} ({findings[0]['value']} per "
                                          f"{findings[0]['denom']})", changed=changed, skipped=sorted(set(skipped)))


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["items"])
    ok["probe: 3 value columns x 2 denominators = 6 views"] = len(v["findings"]) == 6
    sd = next(f for f in v["findings"] if f["value"] == "sharpe" and f["denom"] == "drawdown")
    ok["probe: sharpe per drawdown keeps trend as leader (1.1/0.18 = 6.1)"] = sd["leader_per"] == "trend"
    tu = next(f for f in v["findings"] if f["value"] == "turnover" and f["denom"] == "drawdown")
    ok["probe: turnover per drawdown puts pm-calibration first (0.8/0.05 = 16)"] = (
        tu["leader_raw"] == "reversion" and tu["leader_per"] == "pm-calibration")
    big = [{"c": "big", "gdp": 1000, "pop": 500}, {"c": "mid", "gdp": 300, "pop": 50}, {"c": "small", "gdp": 40, "pop": 2}]
    p = apply(big, value="gdp", denom="pop")
    ok["planted: per-capita ranking fully reverses (rho -1, small leads)"] = (
        p["findings"][0]["rho"] == -1.0 and p["findings"][0]["leader_per"] == "small")
    q = apply([{"n": "a", "x": 1, "z": 0, "w": 2}, {"n": "b", "x": 2, "z": 3, "w": 1}, {"n": "c", "x": 3, "z": 1, "w": 4}],
              value="x")
    ok["zero denominator skipped, the other one still used"] = q["stats"]["skipped"] == ["z"] and len(q["findings"]) == 1
    try:
        apply([{"n": "a", "x": 1, "z": 0}, {"n": "b", "x": 2, "z": 3}], value="x", denom="z")
        ok["planted bad input (only a zero denominator) is refused"] = False
    except ValueError:
        ok["planted bad input (only a zero denominator) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("per-capita", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
