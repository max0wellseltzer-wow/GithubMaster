"""caricature - exaggerate each item's distinguishing z-scores to expose what makes it itself
(backs the caricature skill).

Every numeric column is z-scored across the items. An item's SIGNATURE is its features with |z| >= `min_z` (default
0.8), or its single most extreme feature if none reach that. The caricature multiplies the item's signature z-scores
by `k` (default 2) and leaves the other features alone, the way a cartoonist enlarges the nose and keeps the ears.
The lens reports the signature, the nearest neighbour in z-space before and after (a good caricature pulls away
from its look-alike) and the most generic item, the one closest to the centroid with nothing to exaggerate.

    python caricature.py <items.json|table.csv> [--opt k=2] [--opt min_z=0.8] [--json]
    python caricature.py --selftest
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, sd, view, zscores  # noqa: E402

KINDS = {"items", "table"}


def dist(a, b):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def apply(subject, kind=None, k=2, min_z=0.8, **opts) -> dict:
    kd, rows = load_subject(subject, kind)
    if kd not in KINDS or len(rows) < 3:
        raise ValueError(f"caricature needs 3+ items, got {kd}")
    num = [c for c in rows[0] if all(isinstance(r.get(c), (int, float)) and not isinstance(r.get(c), bool) for r in rows)]
    num = [c for c in num if sd([r[c] for r in rows]) > 0]
    if not num:
        raise ValueError("need a numeric column that varies across items")
    key = next((c for c in rows[0] if not isinstance(rows[0][c], (int, float))), None)
    labels = [str(r[key]) if key else f"#{i}" for i, r in enumerate(rows)]
    cols = {c: zscores([r[c] for r in rows]) for c in num}
    Z = [[cols[c][i] for c in num] for i in range(len(rows))]
    findings, gains = [], []
    for i, z in enumerate(Z):
        sig = [j for j, v in enumerate(z) if abs(v) >= float(min_z)] or [max(range(len(z)), key=lambda j: abs(z[j]))]
        car = [v * float(k) if j in sig else v for j, v in enumerate(z)]
        others = [j for j in range(len(Z)) if j != i]
        nb = min(others, key=lambda j: dist(z, Z[j]))
        nb2 = min(others, key=lambda j: dist(car, Z[j]))
        d0, d1 = dist(z, Z[nb]), dist(car, Z[nb2])
        gains.append(d1 / d0 if d0 else float("inf"))
        sig_txt = ", ".join(f"{num[j]} {z[j]:+.1f} sd" for j in sorted(sig, key=lambda j: -abs(z[j])))
        findings.append({"what": f"{labels[i]} is itself because {sig_txt}; nearest look-alike {labels[nb]} at {d0:.2f}"
                                 f" -> caricature x{float(k):g} stands {d1:.2f} from {labels[nb2]}"
                                 + (" (CLOSER - the look-alike shares this signature)" if d1 < d0 else ""),
                         "item": labels[i], "signature": [num[j] for j in sig], "neighbour": labels[nb],
                         "d_plain": round(d0, 3), "d_caricature": round(d1, 3)})
    generic = min(range(len(Z)), key=lambda i: dist(Z[i], [0.0] * len(num)))
    findings.append({"what": f"most generic item: {labels[generic]} ({dist(Z[generic], [0.0] * len(num)):.2f} sd from "
                             f"the centroid) - the hardest to caricature", "generic": labels[generic]})
    pairs = {}
    for f in findings[:-1]:
        pairs.setdefault(tuple(sorted(f["signature"])), []).append(f["item"])
    shared = {s: its for s, its in pairs.items() if len(its) > 1}
    for s, its in shared.items():
        findings.append({"what": f"{', '.join(its)} share the same signature columns ({', '.join(s)}) - "
                                 f"check the signs before calling them twins", "shared": list(its)})
    return view("caricature", kd, findings, f"{len(rows)} items over {len(num)} features; caricature x{float(k):g} "
                                           f"widens the nearest-neighbour gap {min(gains):.2f}x-{max(gains):.2f}x; "
                                           f"most generic {labels[generic]}", generic=labels[generic])


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["items"])
    rev = next(f for f in v["findings"] if f.get("item") == "reversion")
    ok["probe: reversion's signature is its turnover (3.1, about +1.7 sd)"] = rev["signature"] == ["turnover"]
    pm = next(f for f in v["findings"] if f.get("item") == "pm-calibration")
    ok["probe: pm-calibration's signature includes its low drawdown and low sharpe"] = {"drawdown", "sharpe"} <= set(pm["signature"])
    car = next(f for f in v["findings"] if f.get("item") == "carry")
    ok["probe: carry's caricature moves CLOSER to momentum (both are high-drawdown) and is flagged"] = (
        car["d_caricature"] < car["d_plain"] and "CLOSER" in car["what"] and car["neighbour"] == "momentum")
    rows = [{"n": "plain", "a": 0.0, "b": 0.0}, {"n": "tall", "a": 5.0, "b": 0.1}, {"n": "wide", "a": 0.1, "b": 5.0},
            {"n": "mid", "a": 1.0, "b": 1.0}]
    p = apply(rows)
    by = {f["item"]: f for f in p["findings"] if "item" in f}
    ok["planted: tall's signature is a, wide's is b"] = by["tall"]["signature"] == ["a"] and by["wide"]["signature"] == ["b"]
    ok["planted: mid is the most generic item"] = p["stats"]["generic"] == "mid"
    try:
        apply([{"n": "x", "a": 1}, {"n": "y", "a": 1}, {"n": "z", "a": 1}])
        ok["planted bad input (no varying column) is refused"] = False
    except ValueError:
        ok["planted bad input (no varying column) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("caricature", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
