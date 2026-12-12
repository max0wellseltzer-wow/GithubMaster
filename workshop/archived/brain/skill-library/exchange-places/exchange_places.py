"""exchange-places - swap two items' attributes and test whether the ranking logic stays consistent (backs exchange-places).

Two modes. COMPOSITE (default): items are ranked by a weighted sum of direction-signed z-scores (columns named like
drawdown/turnover/cost/vol/loss are lower-better; override with --opt lower=a,b and --opt weights=a:2,b:1). For every
pair and every attribute the two items EXCHANGE that one value and the composite is recomputed: the attributes whose
exchange flips the most pairs are the ranking's HINGES, and pairs flipped by any single exchange are FRAGILE.
GIVEN SCORE (--opt score=col): the ranking is someone else's. Directions are inferred from each attribute's
correlation with the score; DOMINANCE violations (A at least as good on every attribute, better on one, yet scored
lower) and NAME EFFECTS (identical attributes, different scores - exchanging everything should swap the scores) are
inconsistencies of that ranking logic.

    python exchange_places.py strategies.json [--opt score=rank_score]
    python exchange_places.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, numeric_columns, label_of, mean, sd, corr  # noqa: E402

KINDS = {"items", "table"}
LOWER = re.compile(r"drawdown|turnover|cost|loss|vol|risk|\bdd\b|fee|slippage|latency|error", re.I)


def _composite(rows, attrs, sign, w, stats):
    return [sum(w[a] * sign[a] * ((r[a] - stats[a][0]) / stats[a][1] if stats[a][1] else 0.0) for a in attrs) for r in rows]


def apply(subject, kind=None, **opts) -> dict:
    kind, rows = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"exchange-places reads {sorted(KINDS)}, not {kind}")
    rows = [dict(r) for r in rows]
    score_col = opts.get("score")
    attrs = [c for c in numeric_columns(rows) if c != score_col]
    if len(rows) < 2 or not attrs:
        raise ValueError("exchange-places needs >= 2 items with >= 1 numeric attribute")
    names = [label_of(r, i) for i, r in enumerate(rows)]
    w = {a: 1.0 for a in attrs}
    for part in str(opts.get("weights", "")).split(","):
        if ":" in part:
            w[part.split(":")[0].strip()] = float(part.split(":")[1])
    f, viol = [], []
    if score_col:
        sc = [float(r[score_col]) for r in rows]
        sign = {a: (1 if corr([r[a] for r in rows], sc) >= 0 else -1) for a in attrs}
    else:
        low = {s.strip() for s in str(opts.get("lower", "")).split(",") if s.strip()} or {a for a in attrs if LOWER.search(a)}
        sign = {a: (-1 if a in low else 1) for a in attrs}
        stats = {a: (mean([r[a] for r in rows]), sd([r[a] for r in rows])) for a in attrs}
        sc = _composite(rows, attrs, sign, w, stats)
    order = sorted(range(len(rows)), key=lambda i: -sc[i])
    f.append({"what": "ranking: " + " > ".join(f"{names[i]}({sc[i]:.2f})" for i in order), "order": [names[i] for i in order]})
    n = len(rows)
    pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]
    for i, j in pairs:
        ge = all(sign[a] * (rows[i][a] - rows[j][a]) >= 0 for a in attrs)
        le = all(sign[a] * (rows[i][a] - rows[j][a]) <= 0 for a in attrs)
        if ge and le and sc[i] != sc[j]:
            viol.append(f"NAME EFFECT {names[i]} and {names[j]} have identical attributes but scores {sc[i]:.3g} vs {sc[j]:.3g}")
        elif ge and sc[i] < sc[j] or le and sc[j] < sc[i]:
            hi, lo_ = (i, j) if ge else (j, i)
            viol.append(f"DOMINANCE {names[hi]} is as good on every attribute yet scored below {names[lo_]}")
    f += [{"what": v, "violation": True} for v in viol]
    flips = {a: [] for a in attrs}
    if not score_col:
        for i, j in pairs:
            for a in attrs:
                ri, rj = dict(rows[i]), dict(rows[j])
                ri[a], rj[a] = rj[a], ri[a]
                si, sj = _composite([ri, rj], attrs, sign, w, stats)
                if (si > sj) != (sc[i] > sc[j]):
                    flips[a].append(f"{names[i]}/{names[j]}")
        for a in sorted(attrs, key=lambda a: -len(flips[a])):
            f.append({"what": f"exchange {a} ({'lower' if sign[a] < 0 else 'higher'} better): flips {len(flips[a])}/"
                              f"{len(pairs)} pairs" + (f", e.g. {', '.join(flips[a][:3])}" if flips[a] else ""),
                      "attr": a, "flips": len(flips[a])})
    fragile = sorted({p for v in flips.values() for p in v})
    hinge = max(attrs, key=lambda a: len(flips[a])) if fragile else None
    summary = (f"{len(viol)} inconsistency(ies) in the {'given' if score_col else 'composite'} ranking"
               + (f"; hinge attribute {hinge} flips {len(flips[hinge])} pair(s); {len(fragile)}/{len(pairs)} pairs fragile"
                  if not score_col and hinge else ""))
    return view("exchange-places", kind, f, summary, violations=len(viol), hinge=hinge, fragile_pairs=len(fragile),
                top=names[order[0]])


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["items"])
    ok["probe items: trend ranks first and a hinge attribute is named"] = v["stats"]["top"] == "trend" and v["stats"]["hinge"]
    ok["probe items: a linear composite has no dominance violations"] = v["stats"]["violations"] == 0
    g = [{"name": "A", "sharpe": 1.0, "drawdown": 0.1, "score": 1.0}, {"name": "B", "sharpe": 0.5, "drawdown": 0.3, "score": 2.0},
         {"name": "C", "sharpe": 0.2, "drawdown": 0.4, "score": 0.5}, {"name": "D", "sharpe": 0.1, "drawdown": 0.5, "score": 0.1}]
    gv = apply(g, score="score")
    ok["planted: A dominates B but is scored lower - DOMINANCE found"] = any("DOMINANCE A" in x["what"] for x in gv["findings"])
    tw = [{"name": "X", "a": 1.0, "s": 3.0}, {"name": "Y", "a": 1.0, "s": 1.0}, {"name": "Z", "a": 0.0, "s": 0.0}]
    ok["planted twins with different scores - NAME EFFECT found"] = any("NAME EFFECT" in x["what"] for x in apply(tw, score="s")["findings"])
    one = [{"name": f"i{k}", "edge": float(k), "const": 1.0} for k in range(4)]
    ov = apply(one)
    ok["planted: the only varying attribute is the hinge and flips all 6 pairs"] = (ov["stats"]["hinge"] == "edge"
                                                                                  and ov["stats"]["fragile_pairs"] == 6)
    ok["--opt lower override reverses a column's direction"] = apply(one, lower="edge")["stats"]["top"] == "i0"
    try:
        apply(PROBES["text"])
        ok["planted bad input (text) refused"] = False
    except ValueError:
        ok["planted bad input (text) refused"] = True
    return report(ok)


def main(argv):
    return run_cli("exchange-places", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
