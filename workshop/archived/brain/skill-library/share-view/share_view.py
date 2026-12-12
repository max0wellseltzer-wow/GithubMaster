"""share_view - convert items to percent of total and measure concentration (backs the share-view skill).

Each non-negative numeric column of items, or a non-negative series, is turned into shares of its own total. Per
column the lens reports the top item and its share, the Herfindahl index HHI = sum of squared shares, the effective
count 1/HHI (how many equal items would give the same concentration), the Gini coefficient, and the smallest number
of items that make up 80% of the total. Columns with negative values are skipped and named, since a share of a
signed total is meaningless.

    python share_view.py <items.json|table.csv|series> [--opt cover=0.8] [--json]
    python share_view.py --selftest
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, view  # noqa: E402

KINDS = {"items", "table", "series"}


def concentration(vals, labels, cover=0.8):
    tot = sum(vals)
    if tot <= 0:
        raise ValueError("total must be positive")
    sh = [v / tot for v in vals]
    order = sorted(range(len(vals)), key=lambda i: -sh[i])
    hhi = sum(s * s for s in sh)
    asc = sorted(vals)
    n = len(vals)
    gini = sum((2 * (i + 1) - n - 1) * x for i, x in enumerate(asc)) / (n * tot) if n > 1 else 0.0
    acc, need = 0.0, 0
    for i in order:
        acc += sh[i]
        need += 1
        if acc >= cover - 1e-12:
            break
    return {"top": labels[order[0]], "top_share": round(sh[order[0]], 4), "hhi": round(hhi, 4),
            "effective_n": round(1 / hhi, 3), "gini": round(gini, 4), "cover_n": need, "n": n,
            "shares": {labels[i]: round(sh[i], 4) for i in order}}


def apply(subject, kind=None, cover=0.8, **opts) -> dict:
    k, val = load_subject(subject, kind)
    if k not in KINDS:
        raise ValueError(f"share-view reads items or a series, not {k}")
    cols, skipped = {}, []
    if k == "series":
        if min(val) < 0:
            raise ValueError("a series with negative values has no shares")
        cols["value"] = (list(val), [f"#{i}" for i in range(len(val))])
    else:
        num = [c for c in val[0] if all(isinstance(r.get(c), (int, float)) and not isinstance(r.get(c), bool) for r in val)]
        key = next((c for c in val[0] if c not in num), None)
        labels = [str(r[key]) if key else f"#{i}" for i, r in enumerate(val)]
        for c in num:
            vs = [r[c] for r in val]
            if min(vs) < 0 or sum(vs) <= 0:
                skipped.append(c)
            else:
                cols[c] = (vs, labels)
    if not cols:
        raise ValueError("no non-negative numeric column to share out")
    findings = []
    for c, (vs, labels) in cols.items():
        m = concentration(vs, labels, float(cover))
        findings.append({"what": f"{c}: {m['top']} holds {100 * m['top_share']:.0f}%; HHI {m['hhi']:.3f} = "
                                 f"{m['effective_n']:.2g} effective of {m['n']}; Gini {m['gini']:.2f}; "
                                 f"{m['cover_n']} item(s) make {100 * float(cover):.0f}%", "column": c, **m})
    findings.sort(key=lambda f: -f["hhi"])
    top = findings[0]
    return view("share-view", k, findings, f"most concentrated: {top['column']} ({top['effective_n']:.2g} effective "
                                         f"of {top['n']}, top {top['top']} {100 * top['top_share']:.0f}%)",
                skipped=skipped)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["items"])
    t = next(f for f in v["findings"] if f["column"] == "turnover")
    ok["probe: reversion holds 3.1/5.8 = 53% of turnover"] = t["top"] == "reversion" and abs(t["top_share"] - 3.1 / 5.8) < 1e-3
    ok["probe: turnover is the most concentrated column"] = v["findings"][0]["column"] == "turnover"
    e = concentration([1, 1, 1, 1], list("abcd"))
    ok["equal shares: HHI 1/n, effective n = n, Gini 0"] = e["hhi"] == 0.25 and e["effective_n"] == 4 and e["gini"] == 0
    m = concentration([100, 0, 0, 0], list("abcd"))
    ok["planted monopoly: HHI 1, one item covers 80%"] = m["hhi"] == 1 and m["cover_n"] == 1 and m["top"] == "a"
    s = apply([5.0, 5.0, 90.0])
    ok["series shares work and name the dominant point"] = s["findings"][0]["top"] == "#2"
    try:
        apply([-1.0, 2.0, 3.0])
        ok["planted bad input (negative series) is refused"] = False
    except ValueError:
        ok["planted bad input (negative series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("share-view", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
