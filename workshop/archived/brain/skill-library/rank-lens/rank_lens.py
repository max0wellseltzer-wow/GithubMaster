"""rank_lens - replace values by ranks and test whether a conclusion survives (backs the rank-lens skill).

A conclusion is the sign plus a strength class (weak below |r| 0.3, moderate below 0.7, strong above) of a
correlation. On raw values that is Pearson. On ranks it is Spearman, which keeps the order and throws away the
magnitudes. For a series the conclusion is the trend, corr(time, value). For items it is every pair of numeric
columns. Each conclusion is graded SURVIVES (same sign, same class), WEAKENS or STRENGTHENS (same sign, other
class) or FLIPS (sign changes or drops to zero). The lens also names the one point whose removal moves Pearson the
most, which is the outlier carrying the raw conclusion.

    python rank_lens.py <series|items.json> [--json]
    python rank_lens.py --selftest
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, corr, load_subject, ranks, report, run_cli, view  # noqa: E402

KINDS = {"series", "items", "table"}
CLASS = ("weak", "moderate", "strong")


def strength(r):
    return CLASS[0] if abs(r) < 0.3 else CLASS[1] if abs(r) < 0.7 else CLASS[2]


def grade(p, s):
    if p * s <= 0 and (abs(p) >= 0.1 or abs(s) >= 0.1):
        return "FLIPS"
    if strength(p) == strength(s):
        return "SURVIVES"
    return "WEAKENS" if CLASS.index(strength(s)) < CLASS.index(strength(p)) else "STRENGTHENS"


def judge(a, b, labels, what):
    p, s = corr(a, b), corr(ranks(a), ranks(b))
    lever = max(range(len(a)), key=lambda i: abs(p - corr(a[:i] + a[i + 1:], b[:i] + b[i + 1:])))
    p_wo = corr(a[:lever] + a[lever + 1:], b[:lever] + b[lever + 1:])
    g = grade(p, s)
    return {"what": f"{what}: raw r {p:+.2f} ({strength(p)}), rank r {s:+.2f} ({strength(s)}) -> {g}; "
                    f"dropping {labels[lever]} moves raw r to {p_wo:+.2f}",
            "pearson": round(p, 3), "spearman": round(s, 3), "grade": g, "lever": labels[lever]}


def apply(subject, kind=None, **opts) -> dict:
    k, val = load_subject(subject, kind)
    if k not in KINDS:
        raise ValueError(f"rank-lens reads a series or items, not {k}")
    if k == "series":
        if len(val) < 5:
            raise ValueError("need 5+ points")
        findings = [judge(list(range(len(val))), list(val), [f"point {i}" for i in range(len(val))], "trend over time")]
    else:
        if len(val) < 4:
            raise ValueError("need 4+ items")
        num = [c for c in val[0] if all(isinstance(r.get(c), (int, float)) and not isinstance(r.get(c), bool) for r in val)]
        if len(num) < 2:
            raise ValueError("need 2+ numeric columns")
        key = next((c for c in val[0] if c not in num), None)
        labels = [str(r[key]) if key else f"#{i}" for i, r in enumerate(val)]
        findings = [judge([r[a] for r in val], [r[b] for r in val], labels, f"{a} vs {b}")
                    for i, a in enumerate(num) for b in num[i + 1:]]
    order = {"FLIPS": 0, "WEAKENS": 1, "STRENGTHENS": 2, "SURVIVES": 3}
    findings.sort(key=lambda f: order[f["grade"]])
    surv = sum(f["grade"] == "SURVIVES" for f in findings)
    return view("rank-lens", k, findings, f"{surv} of {len(findings)} conclusion(s) survive the switch to ranks; "
                                        f"{sum(f['grade'] == 'FLIPS' for f in findings)} flip",
                survives=surv, total=len(findings))


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["series"])
    ok["probe: upward trend survives ranking (both strong positive)"] = (
        v["findings"][0]["grade"] == "SURVIVES" and v["findings"][0]["spearman"] > 0.7)
    it = apply(PROBES["items"])
    ok["probe items: 3 pair conclusions graded"] = it["stats"]["total"] == 3
    rows = [{"n": c, "x": x, "y": y} for c, x, y in zip("abcde", [1, 2, 3, 4, 100], [5, 4, 3, 2, 100])]
    p = apply(rows)
    ok["planted outlier: raw r strong positive, ranks say none -> FLIPS"] = (
        p["findings"][0]["grade"] == "FLIPS" and p["findings"][0]["pearson"] > 0.9)
    ok["planted outlier is named as the lever"] = p["findings"][0]["lever"] == "e"
    ok["grade helper classes"] = (grade(0.8, 0.5) == "WEAKENS" and grade(0.2, 0.9) == "STRENGTHENS"
                                  and grade(0.5, -0.5) == "FLIPS" and grade(0.05, -0.02) == "SURVIVES")
    try:
        apply(PROBES["plan"])
        ok["planted bad input (a plan) is refused"] = False
    except ValueError:
        ok["planted bad input (a plan) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("rank-lens", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
