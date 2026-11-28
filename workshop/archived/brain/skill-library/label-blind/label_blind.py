"""label_blind - hide item names and labels, cluster on the numbers alone (k-means on z-scores, farthest-first seeds),
then score how well the labels match the clusters with purity and the Rand index (backs the label-blind skill).
OBLITERATE lens of the point-of-view family.

Labels: --opt label=<column>, else the first text column after the name, else the name's family prefix (before - or _).

    python label_blind.py --selftest
    python label_blind.py <items.json|table.csv> [--opt label=family --opt k=2] [--json]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, view, zscores  # noqa: E402

NAME = "label-blind"
KINDS = {"items", "table"}


def _num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def kmeans(pts: list, k: int, iters: int = 30) -> list:
    d2 = lambda a, b: sum((x - y) ** 2 for x, y in zip(a, b))  # noqa: E731
    cents = [pts[0]]
    while len(cents) < k:
        cents.append(max(pts, key=lambda p: min(d2(p, c) for c in cents)))
    assign = [0] * len(pts)
    for _ in range(iters):
        new = [min(range(k), key=lambda j: d2(p, cents[j])) for p in pts]
        if new == assign and _:
            break
        assign = new
        for j in range(k):
            mem = [p for p, a in zip(pts, assign) if a == j]
            if mem:
                cents[j] = [sum(c) / len(mem) for c in zip(*mem)]
    return assign


def apply(subject, kind=None, label=None, k=None, **opts) -> dict:
    kd, rows = load_subject(subject, kind)
    if kd not in KINDS or len(rows) < 3:
        raise ValueError(f"label-blind needs at least 3 items or table rows, not {kd}")
    numeric = [c for c in rows[0] if all(_num(r.get(c)) for r in rows)]
    texts = [c for c in rows[0] if c not in numeric]
    if not numeric:
        raise ValueError("no numeric attribute to cluster on")
    name_col = texts[0] if texts else None
    names = [str(r[name_col]) if name_col else f"row{i}" for i, r in enumerate(rows)]
    if label is None:
        label = texts[1] if len(texts) > 1 else None
    if label is not None and label not in rows[0]:
        raise ValueError(f"label column {label!r} not found")
    labels = [str(r[label]) for r in rows] if label else [re.split(r"[-_ ]", n)[0] for n in names]
    cols = [zscores([float(r[c]) for r in rows]) for c in numeric]
    pts = [list(p) for p in zip(*cols)]
    distinct = sorted(set(labels))
    k = int(k) if k else (len(distinct) if 2 <= len(distinct) < len(rows) else 2)
    assign = kmeans(pts, k)
    n = len(rows)
    purity = sum(max(sum(1 for a, lb in zip(assign, labels) if a == j and lb == L) for L in distinct)
                 for j in set(assign)) / n
    agree = sum((labels[i] == labels[j]) == (assign[i] == assign[j]) for i in range(n) for j in range(i + 1, n))
    rand = agree / (n * (n - 1) / 2)
    f = []
    for j in sorted(set(assign)):
        mem = [i for i in range(n) if assign[i] == j]
        maj = max(distinct, key=lambda L: sum(labels[i] == L for i in mem))
        f.append({"what": f"blind cluster {j + 1}: {len(mem)} items, majority label '{maj}' "
                          f"({', '.join(names[i] for i in mem)})", "cluster": j + 1})
        for i in mem:
            if labels[i] != maj and len(distinct) < n:
                f.append({"what": f"misfit: {names[i]} is labelled '{labels[i]}' but its numbers sit with '{maj}'",
                          "item": names[i]})
    if len(distinct) == n:
        f.append({"what": "every label is unique: the clusters are groups the names never declared"})
    return view(NAME, kd, f, f"blind to names, {k} clusters on {len(numeric)} attributes; labels match with purity "
                f"{purity:.2f} and Rand {rand:.2f}", purity=round(purity, 4), rand=round(rand, 4), k=k,
                label=label or "name prefix", misfits=[x["item"] for x in f if "item" in x])


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["items"])
    ok["probe items: unique names give purity 1 cluster-wise and a 2-cluster split"] = p["stats"]["k"] == 2 and len(
        [x for x in p["findings"] if "cluster" in x]) == 2
    ok["probe items: unique-label note is present"] = any("unique" in x["what"] for x in p["findings"])
    plant = [{"name": f"t{i}", "family": "trend", "sharpe": 1.0 + i * 0.05, "turnover": 0.2} for i in range(3)] + \
            [{"name": f"r{i}", "family": "rev", "sharpe": 0.2 + i * 0.05, "turnover": 3.0} for i in range(2)] + \
            [{"name": "t9", "family": "trend", "sharpe": 0.25, "turnover": 3.1}]
    q = apply(plant, label="family")
    ok["planted mislabelled item t9 is the only misfit"] = q["stats"]["misfits"] == ["t9"]
    ok["planted purity is 5/6"] = abs(q["stats"]["purity"] - 5 / 6) < 1e-3
    clean = apply([r for r in plant if r["name"] != "t9"], label="family")
    ok["clean labels give purity 1 and Rand 1"] = clean["stats"]["purity"] == 1 and clean["stats"]["rand"] == 1
    ok["kmeans separates two obvious blobs"] = len(set(kmeans([[0, 0], [0.1, 0], [5, 5], [5.1, 5]], 2)[:2])) == 1
    try:
        apply(PROBES["items"], label="nope")
        ok["planted bad input (unknown label column) is refused"] = False
    except ValueError:
        ok["planted bad input (unknown label column) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
