"""handicap - weigh evidence by how costly it would be to fake (backs the handicap-test skill).

Zahavi's handicap principle (Zahavi 1975; formalised by Grafen 1990): a signal is honest when faking it costs more
than a cheater can pay - the peacock's tail, the gazelle's stotting. Evidence for a research claim works the same
way: "it works" costs nothing to say, a search-best backtest costs almost nothing to produce, but a prediction
logged BEFORE the outcome, or a reproduction by someone else, needs the world's cooperation to fake.

Each item is {claim, evidence_type, details}. Its cost-to-fake comes from rubric.json (beside this file, editable),
then checks on `details` can lower it:
  * forward_logged_prediction / preregistered_oos need their timestamps (logged_at < outcome_at, registered_at <
    evaluated_at, ISO dates); missing -> half cost ("timing unverified"); wrong order -> 0 ("logged after the fact")
  * planted_bug_test with caught = false -> 0 (the test could not see the planted bug)
  * independent_reproduction with same_code = true -> capped at the out_of_sample cost (not independent)
A claim's honesty weight is a noisy-OR over its evidence TYPES, 1 - prod(1 - best cost per type) (repeating the
same kind of evidence adds nothing). Verdict: CHEAP-ONLY when its best item is below `cheap_below` (however many
cheap items pile up), COSTLY when the weight reaches `costly_at`, MIXED otherwise.

    from handicap import weigh, load_rubric
    rep = weigh([{"claim": "trend edge", "evidence_type": "search_best_backtest", "details": {"n_trials": 400}}, ...])
    rep["claims"]["trend edge"]["verdict"], rep["flags"]
    python handicap.py --items evidence.json [--rubric my_rubric.json]
    python handicap.py --selftest
"""
from __future__ import annotations

import json
import math
import sys
from datetime import datetime
from pathlib import Path

RUBRIC = Path(__file__).resolve().parent / "rubric.json"


def load_rubric(path=None):
    r = json.loads(Path(path or RUBRIC).read_text(encoding="utf-8"))
    for k, t in r["types"].items():
        if not (0.0 <= float(t["cost"]) <= 1.0):
            raise ValueError(f"rubric cost for '{k}' must be in [0, 1]")
    return r


def _when(v):
    return datetime.fromisoformat(str(v).replace("Z", "+00:00"))


def item_cost(item, rubric):
    et = item.get("evidence_type")
    if et not in rubric["types"]:
        raise ValueError(f"unknown evidence_type '{et}'; rubric types are {sorted(rubric['types'])}")
    if not item.get("claim"):
        raise ValueError("every item needs a 'claim'")
    cost = float(rubric["types"][et]["cost"])
    d = item.get("details") or {}
    notes = []
    req = rubric["types"][et].get("requires", [])
    if req:
        if not all(k in d for k in req):
            cost, notes = cost / 2, notes + [f"timing unverified (needs {', '.join(req)})"]
        else:
            try:
                before, after = _when(d[req[0]]), _when(d[req[1]])
            except (TypeError, ValueError):
                before = after = None
                cost, notes = cost / 2, notes + ["timestamps unreadable (use ISO dates)"]
            if before is not None and before >= after:
                cost, notes = 0.0, notes + [f"{req[0]} is not before {req[1]}: logged after the fact"]
    if et == "planted_bug_test" and d.get("caught") is False:
        cost, notes = 0.0, notes + ["the test did NOT catch the planted bug"]
    if et == "independent_reproduction" and d.get("same_code"):
        cap = float(rubric["types"].get("out_of_sample", {"cost": 0.4})["cost"])
        cost, notes = min(cost, cap), notes + ["same code: a re-run, not an independent reproduction"]
    return cost, notes


def weigh(items, rubric=None):
    rubric = rubric or load_rubric()
    if not items:
        raise ValueError("no evidence items")
    claims, flags = {}, []
    for it in items:
        cost, notes = item_cost(it, rubric)
        c = claims.setdefault(it["claim"], {"items": [], "best_by_type": {}})
        c["items"].append({"evidence_type": it["evidence_type"], "cost": cost, "notes": notes})
        bt = c["best_by_type"]
        bt[it["evidence_type"]] = max(bt.get(it["evidence_type"], 0.0), cost)
    for name, c in claims.items():
        c["honesty_weight"] = 1.0 - math.prod(1.0 - v for v in c["best_by_type"].values())
        c["best_item"] = max(c["best_by_type"].values())
        if c["best_item"] < rubric["cheap_below"]:
            c["verdict"] = "CHEAP-ONLY"
            flags.append(f"'{name}' rests only on cheap signals (best cost-to-fake {c['best_item']:.2f})")
        elif c["honesty_weight"] >= rubric["costly_at"]:
            c["verdict"] = "COSTLY"
        else:
            c["verdict"] = "MIXED"
    return {"claims": claims, "flags": flags}


def report(rep) -> str:
    out = []
    for name, c in sorted(rep["claims"].items(), key=lambda kv: -kv[1]["honesty_weight"]):
        out.append(f"{c['verdict']:10} {c['honesty_weight']:.2f}  {name}")
        for it in c["items"]:
            n = f"  ({'; '.join(it['notes'])})" if it["notes"] else ""
            out.append(f"             {it['cost']:.2f} {it['evidence_type']}{n}")
    out += ["FLAG: " + f for f in rep["flags"]]
    return "\n".join(out)


def _selftest() -> bool:
    ok = {}
    rub = load_rubric()
    items = [
        {"claim": "breadth filter adds edge", "evidence_type": "search_best_backtest", "details": {"n_trials": 300}},
        {"claim": "breadth filter adds edge", "evidence_type": "in_sample_statistic", "details": {"t": 3.1}},
        {"claim": "breadth filter adds edge", "evidence_type": "claim_only", "details": {}},
        {"claim": "breadth filter adds edge", "evidence_type": "out_of_sample", "details": {}},
        {"claim": "trend cuts drawdown", "evidence_type": "forward_logged_prediction",
         "details": {"logged_at": "2026-09-01", "outcome_at": "2026-10-01"}},
        {"claim": "trend cuts drawdown", "evidence_type": "planted_bug_test", "details": {"caught": True}},
        {"claim": "scorer is right", "evidence_type": "forward_logged_prediction",
         "details": {"logged_at": "2026-10-02", "outcome_at": "2026-10-01"}},
        {"claim": "scorer is right", "evidence_type": "independent_reproduction", "details": {"same_code": True}},
        {"claim": "loader works", "evidence_type": "preregistered_oos", "details": {}},
        {"claim": "loader works", "evidence_type": "in_sample_statistic", "details": {}},
    ]
    rep = weigh(items, rub)
    c = rep["claims"]
    ok["four cheap signals stacked -> still CHEAP-ONLY and flagged"] = (c["breadth filter adds edge"]["verdict"] == "CHEAP-ONLY"
                                                                       and any("breadth" in f for f in rep["flags"]))
    ok["forward-logged prediction + caught planted bug -> COSTLY (weight > 0.95)"] = (
        c["trend cuts drawdown"]["verdict"] == "COSTLY" and c["trend cuts drawdown"]["honesty_weight"] > 0.95)
    sr = c["scorer is right"]["items"]
    ok["'forward' prediction logged AFTER the outcome scores 0"] = sr[0]["cost"] == 0.0 and "after the fact" in sr[0]["notes"][0]
    ok["same-code 'reproduction' is capped at the out-of-sample cost"] = sr[1]["cost"] == rub["types"]["out_of_sample"]["cost"]
    ok["pre-registration without timestamps is halved (timing unverified)"] = (
        c["loader works"]["items"][0]["cost"] == rub["types"]["preregistered_oos"]["cost"] / 2)
    dup = weigh([{"claim": "x", "evidence_type": "in_sample_statistic"}] * 5, rub)["claims"]["x"]["honesty_weight"]
    ok["repeating one evidence type adds nothing (5 copies = 1 copy)"] = abs(dup - rub["types"]["in_sample_statistic"]["cost"]) < 1e-12
    ok["rubric order: forward > reproduction > planted bug > prereg OOS > in-sample > search-best > claim"] = (
        [rub["types"][k]["cost"] for k in ("forward_logged_prediction", "independent_reproduction", "planted_bug_test",
                                           "preregistered_oos", "in_sample_statistic", "search_best_backtest",
                                           "claim_only")] == sorted((t["cost"] for k, t in rub["types"].items()
                                                                     if k != "out_of_sample"), reverse=True))
    try:
        weigh([{"claim": "y", "evidence_type": "vibes", "details": {}}], rub)
        ok["planted unknown evidence type is rejected"] = False
    except ValueError:
        ok["planted unknown evidence type is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  honesty weight: costly claim {c['trend cuts drawdown']['honesty_weight']:.3f}, four stacked cheap "
          f"signals {c['breadth filter adds edge']['honesty_weight']:.3f} (CHEAP-ONLY), backdated claim "
          f"{c['scorer is right']['honesty_weight']:.3f}")
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv[0] == "--items" and len(argv) >= 2:
        opts = dict(zip(argv[2::2], argv[3::2]))
        items = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
        rep = weigh(items, load_rubric(opts.get("--rubric")))
        print(report(rep))
        return 0
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
