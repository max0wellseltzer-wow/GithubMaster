"""boundary_view - collect the population of items sitting near a decision threshold (backs the boundary-view skill).

A decision is value >= threshold (pass) or below it (fail). For items the value is the `field` column (default: the
first numeric column). For a series it is each point. The threshold defaults to the median, and the band to `band_sd`
(default 0.25) standard deviations. The lens collects the population inside the band, sorted by distance, and counts
how many decisions flip if the threshold slides by one band either way: that share is the decision's fragility. For
a series it also counts threshold crossings and whipsaws, meaning crossings reversed within `whip` steps (default 2).

    python boundary_view.py <items.json|series> [--opt field=sharpe] [--opt threshold=0.5] [--opt band_sd=0.25] [--json]
    python boundary_view.py --selftest
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, median, report, run_cli, sd, view  # noqa: E402

KINDS = {"items", "table", "series"}


def apply(subject, kind=None, field=None, threshold=None, band_sd=0.25, whip=2, **opts) -> dict:
    k, val = load_subject(subject, kind)
    if k not in KINDS:
        raise ValueError(f"boundary-view reads items or a series, not {k}")
    if k == "series":
        vals, labels, field = list(val), [f"#{i}" for i in range(len(val))], "value"
    else:
        num = [c for c in val[0] if all(isinstance(r.get(c), (int, float)) and not isinstance(r.get(c), bool) for r in val)]
        field = field or (num[0] if num else None)
        if field not in num:
            raise ValueError(f"no numeric field {field!r}")
        key = next((c for c in val[0] if c not in num), None)
        vals, labels = [r[field] for r in val], [str(r[key]) if key else f"#{i}" for i, r in enumerate(val)]
    if len(vals) < 3 or sd(vals) == 0:
        raise ValueError("need 3+ values with some spread")
    thr = float(threshold) if threshold is not None else median(vals)
    band = float(band_sd) * sd(vals)
    near = sorted((abs(v - thr), v, lab) for v, lab in zip(vals, labels) if abs(v - thr) <= band)
    flip_up = sum(thr <= v < thr + band for v in vals)            # pass -> fail if the bar rises by one band
    flip_dn = sum(thr - band <= v < thr for v in vals)            # fail -> pass if the bar drops by one band
    findings = [{"what": f"{lab}: {field} {v:.4g} is {d / sd(vals):.2f} sd from the line ({'pass' if v >= thr else 'fail'})",
                 "label": lab, "value": v, "distance_sd": round(d / sd(vals), 3)} for d, v, lab in near]
    findings.append({"what": f"moving the threshold {thr:.4g} up by one band ({band:.3g}) flips {flip_up} pass(es); down "
                             f"flips {flip_dn} fail(s) - {100 * max(flip_up, flip_dn) / len(vals):.0f}% of decisions at stake",
                     "flip_up": flip_up, "flip_down": flip_dn})
    stats = {"threshold": round(thr, 6), "band": round(band, 6), "near": len(near),
             "fragility": round(max(flip_up, flip_dn) / len(vals), 3)}
    if k == "series":
        side = [v >= thr for v in vals]
        cross = [i for i in range(1, len(side)) if side[i] != side[i - 1]]
        whips = sum(1 for a, b in zip(cross, cross[1:]) if b - a <= int(whip))
        findings.append({"what": f"{len(cross)} crossings of the line, {whips} reversed within {int(whip)} steps (whipsaw)",
                         "crossings": len(cross), "whipsaws": whips})
        stats.update(crossings=len(cross), whipsaws=whips)
    return view("boundary-view", k, findings, f"{len(near)} of {len(vals)} sit within {float(band_sd):g} sd of "
                                             f"{field} = {thr:.4g}; fragility {100 * stats['fragility']:.0f}%", **stats)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["items"])
    ok["probe items: median sharpe 0.8 is the line, carry sits on it"] = (
        v["stats"]["threshold"] == 0.8 and v["findings"][0]["label"] == "carry")
    s = apply(PROBES["series"], threshold=100.0)
    ok["probe series: crossings of 100 counted"] = s["stats"]["crossings"] >= 2
    rows = [{"n": f"i{i}", "score": x} for i, x in enumerate([0.1, 0.49, 0.5, 0.51, 0.9, 0.2, 0.8])]
    p = apply(rows, threshold=0.5, band_sd=0.1)
    ok["planted: the three items at 0.49/0.5/0.51 are the borderline population"] = (
        {f["label"] for f in p["findings"] if "label" in f} == {"i1", "i2", "i3"})
    ok["planted: one band up flips 0.5 and 0.51, one band down flips 0.49"] = (
        p["findings"][-1]["flip_up"] == 2 and p["findings"][-1]["flip_down"] == 1)
    w = apply([0.0, 1.0, 0.0, 1.0, 5.0, 5.0, 5.0, -5.0], threshold=0.5)
    ok["planted whipsaw: three quick crossings then one slow"] = w["stats"]["crossings"] == 4 and w["stats"]["whipsaws"] == 2
    try:
        apply([{"n": "a", "x": 1}, {"n": "b", "x": 2}], field="y")
        ok["planted bad input (missing field) is refused"] = False
    except ValueError:
        ok["planted bad input (missing field) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("boundary-view", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
