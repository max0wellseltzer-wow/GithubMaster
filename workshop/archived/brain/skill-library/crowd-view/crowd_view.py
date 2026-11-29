"""crowd_view - read a set of forecasts as a crowd (backs the crowd-view skill). PLURAL lens of the point-of-view
family.

The crowd's answer is the mean (and median) of the individual forecasts; its diversity is their population
variance. With the outcome known (--opt truth=X, or an item labelled truth/actual), the lens checks the diversity
prediction theorem - crowd squared error = mean individual squared error - diversity, exactly - and lists the
individuals who beat the crowd and the crowd's rank among them. Without an outcome it reports the median-mean gap,
MAD outliers (|robust z| > 3.5) and the most influential forecaster (largest leave-one-out shift of the mean).

    python crowd_view.py --selftest
    python crowd_view.py <file|values> [--opt truth=1.5] [--opt column=sharpe] [--json]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import as_path, PROBES, label_of, load_subject, mad, mean, median, numeric_columns, report, run_cli, view  # noqa: E402

NAME = "crowd-view"
KINDS = {"series", "items", "table"}


def _numbers(subject, kind=None):
    """CLI values or a file of numbers split by spaces and/or commas -> list[float], else None (survey 2026-10-24:
    '8 10.8 12' was refused as text and '8,10.8,12' read as the one-value series [12]). A rectangular label,value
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


def forecasts(kd, val, column=None):
    if kd == "series":
        return [f"f{i + 1}" for i in range(len(val))], list(val), None
    cols = numeric_columns(val)
    col = column or (cols[0] if cols else None)
    if col not in cols:
        raise ValueError(f"no numeric forecast column {col!r} in {cols}")
    truth, names, vals = None, [], []
    for i, it in enumerate(val):
        lab = label_of(it, i)
        if lab.lower() in ("truth", "actual", "outcome"):
            truth = float(it[col])
        else:
            names.append(lab)
            vals.append(float(it[col]))
    return names, vals, truth


def apply(subject, kind=None, truth=None, column=None, **opts) -> dict:
    vals = _numbers(subject, kind)
    kd, val = load_subject(vals if vals is not None else subject, kind)
    if kd not in KINDS:
        raise ValueError(f"crowd-view needs forecasts as numbers or items, not {kd}")
    names, x, t = forecasts(kd, val, column)
    t = float(truth) if truth is not None else t
    if len(x) < 3:
        raise ValueError("a crowd needs at least 3 forecasts")
    m, md = mean(x), median(x)
    div = sum((v - m) ** 2 for v in x) / len(x)
    f = [{"what": f"crowd mean {m:.4g}, median {md:.4g}, diversity (variance) {div:.4g} over {len(x)} forecasters"}]
    st = {"crowd": round(m, 6), "median": round(md, 6), "diversity": round(div, 6), "n": len(x)}
    if t is not None:
        cse = (m - t) ** 2
        ise = sum((v - t) ** 2 for v in x) / len(x)
        beat = [n for n, v in zip(names, x) if abs(v - t) < abs(m - t)]
        rank = 1 + len(beat)
        f.append({"what": f"theorem: crowd error {cse:.4g} = mean individual error {ise:.4g} - diversity {div:.4g} "
                          f"(residual {cse - (ise - div):.1e})"})
        f.append({"what": f"crowd ranks {rank} of {len(x) + 1}; beat the crowd: {', '.join(beat) or 'nobody'}",
                  "beat": beat})
        st.update(truth=t, crowd_error=round(cse, 6), mean_individual_error=round(ise, 6), beat=beat, rank=rank)
        summ = f"crowd {m:.4g} vs truth {t:g}: crowd error {cse:.3g} is {ise - cse:.3g} below the average individual; {len(beat)} beat it"
    else:
        s = mad(x) or 1e-12
        outl = [(n, v) for n, v in zip(names, x) if abs(0.6745 * (v - md) / s) > 3.5]
        loo = [(n, abs(m - (sum(x) - v) / (len(x) - 1))) for n, v in zip(names, x)]
        top = max(loo, key=lambda p: p[1])
        f.append({"what": f"median-mean gap {m - md:+.4g}" + (f"; outliers {', '.join(f'{n}={v:g}' for n, v in outl)}" if outl else "; no MAD outlier")})
        f.append({"what": f"most influential: {top[0]} moves the crowd by {top[1]:.4g} if removed", "influential": top[0]})
        st.update(outliers=[n for n, _ in outl], influential=top[0])
        summ = f"crowd of {len(x)}: mean {m:.4g}, median {md:.4g}, diversity {div:.3g}; most influential {top[0]}"
    return view(NAME, kd, f, summ, **st)


def _selftest() -> bool:
    ok = {}
    s = apply(PROBES["series"])
    ok["probe series as 24 forecasts: mean and diversity reported, no truth"] = s["stats"]["n"] == 24 and "truth" not in s["stats"]
    it = apply(PROBES["items"], truth=0.7)
    ok["probe items (sharpe) vs truth 0.7: crowd 0.66 is off by 0.04, nobody beats it, crowd ranks 1"] = (
        it["stats"]["beat"] == [] and it["stats"]["rank"] == 1)
    p = apply([8, 10, 12, 14, 6], truth=11)
    ok["planted: diversity prediction theorem holds exactly (1 = 9 - 8)"] = (
        abs(p["stats"]["crowd_error"] - 1.0) < 1e-9 and abs(p["stats"]["mean_individual_error"] - 9.0) < 1e-9
        and abs(p["stats"]["diversity"] - 8.0) < 1e-9)
    ok["planted: 10 and 12 tie the crowd (both 1 away) so nobody strictly beats it"] = p["stats"]["beat"] == []
    ok["planted: 10.8 beats a crowd of 10 against truth 11"] = apply([8, 10.8, 12, 14, 5.2], truth=11)["stats"]["beat"] == ["f2"]
    label = "CLI shape: inline values '8 10.8 12 14 5.2' and '8,10.8,12,14,5.2' are 5 forecasts, not text (survey 2026-10-24)"
    try:
        ok[label] = (apply("8 10.8 12 14 5.2", truth=11)["stats"]["beat"] == ["f2"]
                     and apply("8,10.8,12,14,5.2", truth=11)["stats"]["n"] == 5)
    except ValueError as e:
        ok[f"{label}: {e}"] = False
    q = apply([{"name": "a", "f": 1.0}, {"name": "b", "f": 1.1}, {"name": "c", "f": 0.9}, {"name": "d", "f": 9.0},
               {"name": "e", "f": 1.05}])
    ok["planted outlier: d=9 is a MAD outlier and the most influential"] = q["stats"]["outliers"] == ["d"] and q["stats"]["influential"] == "d"
    r = apply([{"name": "a", "f": 2.0}, {"name": "b", "f": 4.0}, {"name": "c", "f": 9.0}, {"name": "truth", "f": 3.5}])
    ok["planted: an item labelled truth is the outcome, not a forecaster"] = r["stats"]["truth"] == 3.5 and r["stats"]["n"] == 3
    for label, bad in (("two forecasts", [1.0, 2.0]), ("text", PROBES["text"])):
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
