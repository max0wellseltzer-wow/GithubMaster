"""add_a_dimension - condition a pattern on an extra attribute and detect Simpson reversals
(backs the add-a-dimension skill).

For every pair of numeric columns (x, y) the lens takes the pooled least-squares slope of y on x. It then adds a third
dimension z: a text column's groups, or a numeric column split at its median. Inside each z-group it fits the slope
again. A SIMPSON REVERSAL is a pooled slope whose sign disagrees with every within-group slope (2+ groups of 2+ rows).
ATTENUATES means the within-group slopes keep the sign but average under half the pooled size. That is a confounder
doing part of the work.

    python add_a_dimension.py <items.json|table.csv> [--opt x=col] [--opt y=col] [--json]
    python add_a_dimension.py --selftest
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, mean, median, report, run_cli, view  # noqa: E402

KINDS = {"items", "table"}


def slope(xs, ys):
    if len(xs) < 2:
        return None
    mx, my = mean(xs), mean(ys)
    vx = sum((a - mx) ** 2 for a in xs)
    return None if vx == 0 else sum((a - mx) * (b - my) for a, b in zip(xs, ys)) / vx


def numeric(rows):
    return [k for k in rows[0] if all(isinstance(r.get(k), (int, float)) and not isinstance(r.get(k), bool) for r in rows)]


def split(rows, z, num):
    if z in num:
        m = median([r[z] for r in rows])
        return {f"{z}<={m:g}": [r for r in rows if r[z] <= m], f"{z}>{m:g}": [r for r in rows if r[z] > m]}
    out = {}
    for r in rows:
        out.setdefault(f"{z}={r[z]}", []).append(r)
    return out


def apply(subject, kind=None, x=None, y=None, **opts) -> dict:
    k, rows = load_subject(subject, kind)
    if k not in KINDS or not rows:
        raise ValueError(f"add-a-dimension reads items or a table, not {k}")
    num = numeric(rows)
    cat = [c for c in rows[0] if c not in num and 1 < len({str(r[c]) for r in rows}) < len(rows)]
    pairs = [(x, y)] if x and y else [(a, b) for i, a in enumerate(num) for b in num[i + 1:]]
    if not pairs or any(c not in num for p in pairs for c in p):
        raise ValueError("need two numeric columns")
    findings, reversals = [], 0
    for a, b in pairs:
        pooled = slope([r[a] for r in rows], [r[b] for r in rows])
        if not pooled:
            continue
        for z in [c for c in num + cat if c not in (a, b)]:
            groups = split(rows, z, num)
            within = {g: slope([r[a] for r in rs], [r[b] for r in rs]) for g, rs in groups.items()}
            within = {g: s for g, s in within.items() if s is not None}
            if len(within) < 2:
                continue
            if all(s * pooled < 0 for s in within.values()):
                tag = "SIMPSON REVERSAL"
                reversals += 1
            elif all(s * pooled > 0 for s in within.values()) and mean(abs(s) for s in within.values()) < abs(pooled) / 2:
                tag = "attenuates"
            elif any(s * pooled < 0 for s in within.values()):
                tag = "splits"
            else:
                tag = "survives"
            ws = ", ".join(f"{g}: {s:+.3g}" for g, s in within.items())
            findings.append({"what": f"{b} on {a}: pooled slope {pooled:+.3g}; adding {z} -> {ws} => {tag}",
                             "x": a, "y": b, "z": z, "pooled": round(pooled, 4), "tag": tag,
                             "within": {g: round(s, 4) for g, s in within.items()}})
    if not findings:
        raise ValueError("no pair had a third attribute with 2+ usable groups")
    rank = {"SIMPSON REVERSAL": 0, "splits": 1, "attenuates": 2, "survives": 3}
    findings.sort(key=lambda f: rank[f["tag"]])
    return view("add-a-dimension", k, findings, f"{len(findings)} pair x attribute checks; {reversals} Simpson "
                                                f"reversal(s), {sum(f['tag'] == 'splits' for f in findings)} split(s)",
                checks=len(findings), reversals=reversals)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["items"])
    ok["probe: 3 pairs x 1 extra numeric attribute each"] = v["stats"]["checks"] == 3
    ok["probe: pooled slope of drawdown on sharpe is positive"] = any(
        f["x"] == "sharpe" and f["y"] == "drawdown" and f["pooled"] > 0 for f in v["findings"])
    rows = []                                   # classic: within each ward treatment helps, pooled it looks harmful
    for ward, base, dose in (("mild", 90, 0), ("severe", 40, 5)):
        for i in range(5):
            rows.append({"ward": ward, "treat": dose + i, "recovery": base + 2 * i})
    p = apply(rows, x="treat", y="recovery")
    ok["planted Simpson reversal is found on the ward dimension"] = (
        p["findings"][0]["tag"] == "SIMPSON REVERSAL" and p["findings"][0]["z"] == "ward")
    ok["slope helper matches hand value"] = slope([0, 1, 2], [1, 3, 5]) == 2 and slope([1, 1], [2, 3]) is None
    q = apply([{"g": g, "a": i + o, "b": 2 * (i + o)} for g, o in (("u", 0), ("v", 10)) for i in range(4)])
    ok["planted no-confounder case survives"] = q["findings"][0]["tag"] == "survives" and q["stats"]["reversals"] == 0
    try:
        apply([{"a": 1, "n": "x"}, {"a": 2, "n": "y"}])
        ok["planted bad input (one numeric column) is refused"] = False
    except ValueError:
        ok["planted bad input (one numeric column) is refused"] = True
    try:
        apply(PROBES["text"])
        ok["planted bad input (text) is refused"] = False
    except ValueError:
        ok["planted bad input (text) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("add-a-dimension", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
