"""mate-choice-ranker: rank plays by the costliest null each one beats, not by raw edge.

Input JSON: {"alpha": 0.05,
             "ladder": [{"name": "shuffle", "cost": 1}, {"name": "block_bootstrap", "cost": 2}, ...],
             "plays": [{"name": "A", "edge": 0.4, "nulls": {"shuffle": 0.001, "block_bootstrap": 0.03}}, ...]}
`nulls` holds each play's p-value against each null. The ladder is climbed cheapest first (by cost, never by
listing order); a play climbs while p < alpha and stops at its first failed or UNTESTED rung. Rank key: highest
rung reached, then margin log10(alpha/p) on that rung, then raw edge. GAP flags a play that passes a costlier null
after failing a cheaper one (a sign the nulls are mis-specified or mislabelled). The report shows each play's raw
edge rank beside its costly-signal rank.
Exit 0 ok, 2 refused (duplicate names, equal costs, p outside [0,1], a null not on the ladder).
"""
import argparse
import json
import math
import sys
from pathlib import Path


class Refused(ValueError):
    pass


def climb(play, ladder, alpha):
    reached, top_p, gap, stop = 0, None, False, None
    failed = False
    for i, rung in enumerate(ladder):
        p = play["nulls"].get(rung["name"])
        if p is None:
            if stop is None:
                stop = f"UNTESTED {rung['name']}"
            failed = True
            continue
        if p < alpha:
            if failed:
                gap = True
            elif stop is None:
                reached, top_p = i + 1, p
        else:
            if stop is None:
                stop = f"failed {rung['name']} (p {p:.3g})"
            failed = True
    margin = math.log10(alpha / max(top_p, 1e-300)) if top_p is not None else 0.0
    return {"name": play["name"], "edge": float(play.get("edge", 0.0)), "rung": reached,
            "rung_name": ladder[reached - 1]["name"] if reached else "-", "margin": margin, "gap": gap,
            "stop": stop or "cleared the whole ladder"}


def rank(doc):
    alpha = float(doc.get("alpha", 0.05))
    ladder = sorted(doc["ladder"], key=lambda r: r["cost"])
    names = [r["name"] for r in ladder]
    if len(set(names)) != len(names):
        raise Refused("duplicate null name on the ladder")
    costs = [r["cost"] for r in ladder]
    if len(set(costs)) != len(costs):
        raise Refused("two nulls share a cost - the climbing order would be arbitrary")
    plays = doc["plays"]
    if len({p["name"] for p in plays}) != len(plays):
        raise Refused("duplicate play name")
    for p in plays:
        for k, v in p["nulls"].items():
            if k not in names:
                raise Refused(f"{p['name']}: null {k!r} is not on the ladder")
            if not (isinstance(v, (int, float)) and 0 <= v <= 1):
                raise Refused(f"{p['name']}: p for {k} is not in [0,1]")
    res = [climb(p, ladder, alpha) for p in plays]
    by_edge = sorted(res, key=lambda r: -r["edge"])
    for i, r in enumerate(by_edge, 1):
        r["edge_rank"] = i
    res.sort(key=lambda r: (-r["rung"], -r["margin"], -r["edge"]))
    for i, r in enumerate(res, 1):
        r["rank"] = i
    return {"alpha": alpha, "ladder": names, "plays": res}


def render(rep):
    out = [f"mate-choice-ranker: ladder (cheapest first) {' < '.join(rep['ladder'])}; survive = p < {rep['alpha']}",
           "  rank  edge-rank  play            highest rung beaten     margin  stop"]
    for r in rep["plays"]:
        out.append(f"  {r['rank']:>4}  {r['edge_rank']:>9}  {r['name']:<15} {r['rung']}:{r['rung_name']:<20}"
                   f" {r['margin']:6.2f}  {r['stop']}" + ("  GAP" if r["gap"] else ""))
    return "\n".join(out)


def _selftest():
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    def refused(doc):
        try:
            rank(doc)
            return False
        except Refused:
            return True

    lad = [{"name": "forward", "cost": 5}, {"name": "shuffle", "cost": 1}, {"name": "block", "cost": 2},
           {"name": "costs", "cost": 3}]
    doc = {"alpha": 0.05, "ladder": lad, "plays": [
        {"name": "flashy", "edge": 0.9, "nulls": {"shuffle": 0.0001, "block": 0.2, "costs": 0.5}},
        {"name": "sturdy", "edge": 0.2, "nulls": {"shuffle": 0.01, "block": 0.02, "costs": 0.04}},
        {"name": "sturdy2", "edge": 0.1, "nulls": {"shuffle": 0.01, "block": 0.02, "costs": 0.001}},
        {"name": "odd", "edge": 0.5, "nulls": {"shuffle": 0.3, "block": 0.01, "costs": 0.01}}]}
    rep = rank(doc)
    order = [r["name"] for r in rep["plays"]]
    check("ladder climbed by cost, not listing order", rep["ladder"] == ["shuffle", "block", "costs", "forward"])
    check("costly survivor outranks the biggest raw edge", order.index("sturdy") < order.index("flashy"))
    check("tie on rung broken by margin (p 0.001 beats p 0.04)", order[:2] == ["sturdy2", "sturdy"])
    by = {r["name"]: r for r in rep["plays"]}
    check("untested rung stops the climb", by["sturdy"]["rung"] == 3 and by["sturdy"]["stop"].startswith("UNTESTED"))
    check("pass after a cheaper fail -> GAP, rung 0", by["odd"]["gap"] and by["odd"]["rung"] == 0)
    check("raw edge rank reported", by["flashy"]["edge_rank"] == 1 and by["flashy"]["rank"] == 3)
    check("p exactly alpha does not survive",
          rank({"alpha": 0.05, "ladder": lad, "plays": [{"name": "x", "nulls": {"shuffle": 0.05}}]})["plays"][0]["rung"] == 0)
    check("margin is log10(alpha/p)", abs(by["sturdy2"]["margin"] - math.log10(0.05 / 0.001)) < 1e-12)
    check("equal costs refused", refused({"ladder": [{"name": "a", "cost": 1}, {"name": "b", "cost": 1}], "plays": []}))
    check("p outside [0,1] refused", refused({"ladder": lad, "plays": [{"name": "x", "nulls": {"shuffle": 1.5}}]}))
    check("null not on the ladder refused", refused({"ladder": lad, "plays": [{"name": "x", "nulls": {"vibes": 0.01}}]}))
    check("duplicate play refused", refused({"ladder": lad, "plays": [{"name": "x", "nulls": {}}, {"name": "x", "nulls": {}}]}))
    print("SELFTEST OK" if ok else "SELFTEST FAILED")
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("plays", nargs="?", help="JSON with alpha, ladder and plays")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if not a.plays:
        ap.error("plays JSON is required")
    try:
        rep = rank(json.loads(Path(a.plays).read_text(encoding="utf-8")))
    except (Refused, OSError, ValueError, KeyError) as e:
        print(f"REFUSED: {e}")
        return 2
    print(json.dumps(rep, indent=1) if a.json else render(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main())
