"""outside_view - regress a case estimate toward its reference class (backs the outside-view skill). EPISTEMIC lens
of the point-of-view family. Kahneman and Tversky's correction: adjusted = base + r x (estimate - base).

Reference class: a series of past outcomes, or items. When items carry a predicted column (predicted / estimate /
forecast / expected) and an actual column (actual / outcome / realized / result), r is the measured correlation of
predicted with actual over the class and the base rate is the mean actual; otherwise the base is the mean of the
first numeric column (or --opt column=) and r is --opt r= (default 0.5, reported as ASSUMED). The case estimate is
--opt estimate=X or the item labelled 'case' (its predicted value). Reported: the base rate, where the estimate sits
in the class (percentile, z), the share of the class that reached it, the shrunk estimate and the shrinkage share
(1 - r). Paper-only for trading: it adjusts a forecast, it does not make one.

    python outside_view.py --selftest
    python outside_view.py <file|values> --opt estimate=2.0 [--opt r=0.4] [--opt column=sharpe] [--json]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import as_path, PROBES, corr, label_of, load_subject, mean, report, run_cli, sd, view  # noqa: E402

NAME = "outside-view"
KINDS = {"series", "items", "table"}
PRED = ("predicted", "estimate", "forecast", "expected")
ACT = ("actual", "outcome", "realized", "result")


def _numbers(subject, kind=None):
    """CLI values or a file of numbers split by spaces and/or commas -> list[float], else None (survey 2026-10-24:
    '1.1,0.4,0.8,0.9,0.1' was read as the one-value series [0.1], so a file was required). A rectangular label,value
    (or wider) CSV is left to the loader, which reads a series from its last column."""
    if kind not in (None, "series") or not isinstance(subject, str):
        return None
    text = subject
    if (p := as_path(subject)) is not None and p.is_file():
        text = p.read_text(encoding="utf-8", errors="replace")
    lines = [ln for ln in text.strip().splitlines() if ln.strip()]
    if len(lines) > 1 and lines[0].count(",") >= 1 and len({ln.count(",") for ln in lines}) == 1:
        return None
    try:
        vals = [float(t) for t in re.split(r"[,\s]+", text.strip()) if t]
    except ValueError:
        return None
    return vals if len(vals) >= 2 else None


def num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def reference(kd, val, column):
    """-> (outcomes, r or None, case_estimate or None, column label)"""
    if kd == "series":
        return list(val), None, None, "value"
    case = next((it for i, it in enumerate(val) if label_of(it, i).lower() == "case"), None)
    ref = [it for it in val if it is not case]
    keys = [k for k in ref[0] if all(num(it.get(k)) for it in ref)] if ref else []
    p = next((k for k in keys if k.lower() in PRED), None)
    a = next((k for k in keys if k.lower() in ACT), None)
    if p and a and not column:
        r = corr([it[p] for it in ref], [it[a] for it in ref])
        return [it[a] for it in ref], r, (case or {}).get(p), f"{p}->{a}"
    col = column or (keys[0] if keys else None)
    if col not in keys:
        raise ValueError(f"no numeric column {col!r} in the reference class ({keys})")
    return [it[col] for it in ref], None, (case or {}).get(col), col


def apply(subject, kind=None, estimate=None, r=None, column=None, **opts) -> dict:
    vals = _numbers(subject, kind)
    kd, val = load_subject(vals if vals is not None else subject, kind)
    if kd not in KINDS:
        raise ValueError(f"outside-view needs a reference class of numbers or items, not {kd}")
    out, r_meas, case_est, col = reference(kd, val, column)
    if len(out) < 3:
        raise ValueError("a reference class needs at least 3 outcomes")
    est = float(estimate) if estimate is not None else case_est
    if est is None:
        raise ValueError("no case estimate: pass --opt estimate=X or include an item named 'case'")
    assumed = r_meas is None and r is None
    rr = float(r) if r is not None else (r_meas if r_meas is not None else 0.5)
    rr = max(0.0, min(1.0, rr))
    base, s = mean(out), sd(out)
    pct = sum(v < est for v in out) / len(out)
    reach = sum(v >= est for v in out) / len(out)
    adj = base + rr * (est - base)
    z = (est - base) / s if s else 0.0
    f = [{"what": f"base rate {base:.4g} (sd {s:.3g}, n {len(out)}, {col}); the estimate {est:g} sits at percentile "
                  f"{pct:.0%} (z {z:+.2f}); {reach:.0%} of the class reached it"},
         {"what": f"r = {rr:.2f}" + (" ASSUMED (no predicted/actual pair)" if assumed else " measured" if r is None else " given")
                  + f": shrink {1 - rr:.0%} of the way to base -> {adj:.4g}"},
         {"what": f"inside {est:g} vs outside {adj:.4g}: the case claim is {est - adj:+.4g} beyond what the class supports"}]
    return view(NAME, kd, f, f"estimate {est:g} regressed to {adj:.4g} toward base {base:.4g} with r {rr:.2f}"
                + (" (assumed)" if assumed else ""), base=round(base, 6), estimate=est, adjusted=round(adj, 6),
                r=round(rr, 4), r_assumed=assumed, percentile=round(pct, 4), reached=round(reach, 4))


def _selftest() -> bool:
    ok = {}
    s = apply(PROBES["series"], estimate=115)
    ok["probe series: estimate 115 is above every outcome (percentile 100%), r assumed 0.5"] = (
        s["stats"]["percentile"] == 1.0 and s["stats"]["r_assumed"] and abs(s["stats"]["adjusted"] - (103.67 + 115) / 2) < 0.1)
    it = apply(PROBES["items"], estimate=2.0, r=0.3)
    ok["probe items: Sharpe 2.0 shrinks to 0.66 + 0.3 x 1.34 = 1.062"] = abs(it["stats"]["adjusted"] - 1.062) < 1e-9
    ref = [{"name": f"p{i}", "predicted": p, "actual": a} for i, (p, a) in
           enumerate([(1, 0.2), (2, 0.1), (3, 0.4), (4, 0.3), (5, 0.6), (6, 0.2)])]
    q = apply(ref + [{"name": "case", "predicted": 5.5}])
    rr = q["stats"]["r"]
    ok["planted predicted/actual class: r is measured, the case comes from the 'case' item"] = (
        not q["stats"]["r_assumed"] and q["stats"]["estimate"] == 5.5 and 0 < rr < 1)
    r_hand = corr([1, 2, 3, 4, 5, 6], [0.2, 0.1, 0.4, 0.3, 0.6, 0.2])
    ok["planted: adjusted = base + r (est - base) with r from the hand correlation"] = (
        abs(q["stats"]["adjusted"] - (0.3 + r_hand * (5.5 - 0.3))) < 1e-6)
    ok["planted r=1 keeps the estimate, r=0 returns the base"] = (
        apply([1.0, 2.0, 3.0], estimate=9, r=1)["stats"]["adjusted"] == 9 and apply([1.0, 2.0, 3.0], estimate=9, r=0)["stats"]["adjusted"] == 2)
    label = "CLI shape: comma- or space-separated literal values are the reference class, no file needed (survey 2026-10-24)"
    try:
        ok[label] = (apply("1.0, 2.0, 3.0", estimate=9, r=1)["stats"]["adjusted"] == 9
                     and apply("1 2 3", estimate=9, r=0)["stats"]["adjusted"] == 2
                     and apply("1.1,0.4,0.8,0.9,0.1", estimate=2.0, r=0.3)["stats"]["adjusted"] == it["stats"]["adjusted"])
    except ValueError as e:
        ok[f"{label}: {e}"] = False
    for label, bad in (("no estimate", lambda: apply(PROBES["series"])), ("text", lambda: apply(PROBES["text"], estimate=1)),
                       ("two outcomes", lambda: apply([1.0, 2.0], estimate=3))):
        try:
            bad()
            ok[f"planted bad input ({label}) is refused"] = False
        except ValueError:
            ok[f"planted bad input ({label}) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
