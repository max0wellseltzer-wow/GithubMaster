"""minimax_regret - choose among actions when you do not know which scenario (regime, period, market) you will get,
the game-theory way (backs minimax-regret).

Input: a CSV payoff matrix - first column the action (strategy, config, lookback), one column per scenario, cells the
payoff (higher is better; --cost when lower is better). Prints the regret table (best payoff in that scenario minus
this action's) and the choice under five rules side by side:
  minimax-regret  smallest worst-case regret (Savage)
  maximin         best worst case (Wald)
  maximax         best best case (the optimist - the rule a backtest winner silently uses)
  expected        best mean payoff (uniform, or --weights w1,w2,...)
  hurwicz         best alpha*best + (1-alpha)*worst (--alpha 0.5)
plus DOMINATED actions (another action is at least as good in every scenario and better in one) and the verdict
ROBUST (minimax-regret, maximin and expected agree) or SPLIT (they disagree: the choice depends on your attitude to
the unknown scenario, so say which rule you use).

    python minimax_regret.py PAYOFFS.csv [--cost] [--weights 0.2,0.5,0.3] [--alpha 0.5]
    python minimax_regret.py --selftest
Exit 0 ROBUST, 1 SPLIT, 2 bad arguments.
"""
from __future__ import annotations

import csv
import sys
import tempfile
from pathlib import Path


def read(path):
    with Path(path).open(encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh))
    head, body = rows[0], [r for r in rows[1:] if r and r[0].strip()]
    scen = [h.strip() for h in head[1:]]
    acts = [r[0].strip() for r in body]
    pay = [[float(x) for x in r[1:1 + len(scen)]] for r in body]
    if any(len(p) != len(scen) for p in pay):
        raise ValueError("every row needs one payoff per scenario")
    return acts, scen, pay


def decide(acts, scen, pay, cost=False, weights=None, alpha=0.5) -> dict:
    if cost:
        pay = [[-x for x in row] for row in pay]
    m = len(scen)
    w = weights or [1.0 / m] * m
    if len(w) != m or abs(sum(w) - 1) > 1e-9 or min(w) < 0:
        raise ValueError("weights must be one non-negative number per scenario, summing to 1")
    best = [max(row[j] for row in pay) for j in range(m)]
    regret = [[best[j] - row[j] for j in range(m)] for row in pay]

    def pick(score, larger=True):
        vals = [score(i) for i in range(len(acts))]
        target = max(vals) if larger else min(vals)
        return [acts[i] for i, v in enumerate(vals) if abs(v - target) <= 1e-12], vals
    choices = {
        "minimax-regret": pick(lambda i: max(regret[i]), larger=False),
        "maximin": pick(lambda i: min(pay[i])),
        "maximax": pick(lambda i: max(pay[i])),
        "expected": pick(lambda i: sum(wj * x for wj, x in zip(w, pay[i]))),
        "hurwicz": pick(lambda i: alpha * max(pay[i]) + (1 - alpha) * min(pay[i])),
    }
    dominated = []
    for i, a in enumerate(acts):
        for k, b in enumerate(acts):
            if i != k and all(pay[k][j] >= pay[i][j] for j in range(m)) and any(pay[k][j] > pay[i][j] for j in range(m)):
                dominated.append((a, b))
                break
    core = [set(choices[r][0]) for r in ("minimax-regret", "maximin", "expected")]
    robust = bool(core[0] & core[1] & core[2])
    return {"regret": regret, "choices": choices, "dominated": dominated, "verdict": "ROBUST" if robust else "SPLIT",
            "sign": -1 if cost else 1}


def main(argv) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    args, o = list(argv), {}
    try:
        for f in ("--weights", "--alpha"):
            if f in args:
                i = args.index(f)
                o[f] = args[i + 1]
                del args[i:i + 2]
        cost = "--cost" in args
        args = [a for a in args if a != "--cost"]
        if len(args) != 1:
            raise ValueError("need one PAYOFFS.csv")
        acts, scen, pay = read(args[0])
        w = [float(x) for x in o["--weights"].split(",")] if "--weights" in o else None
        r = decide(acts, scen, pay, cost, w, float(o.get("--alpha", 0.5)))
    except (ValueError, OSError, IndexError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    width = max(len(a) for a in acts)
    print("regret".ljust(width) + "  " + "  ".join(f"{s:>10}" for s in scen) + "  " + f"{'max':>10}")
    for a, row in zip(acts, r["regret"]):
        print(a.ljust(width) + "  " + "  ".join(f"{x:>10.4g}" for x in row) + "  " + f"{max(row):>10.4g}")
    print()
    for rule, (names, vals) in r["choices"].items():
        best = min(vals) if rule == "minimax-regret" else max(vals)
        shown = best if rule == "minimax-regret" else best * r["sign"]
        print(f"{rule:<15} {', '.join(names):<30} ({'regret' if rule == 'minimax-regret' else 'score'} {shown:.4g})")
    for a, b in r["dominated"]:
        print(f"DOMINATED       {a} (by {b})")
    print(f"VERDICT {r['verdict']}")
    return 0 if r["verdict"] == "ROBUST" else 1


def _selftest() -> bool:
    ok = {}
    acts = ["aggressive", "balanced", "defensive"]
    scen = ["bull", "flat", "bear"]
    pay = [[10, 2, -8], [6, 3, -2], [2, 2, 1]]
    r = decide(acts, scen, pay)
    c = {k: v[0] for k, v in r["choices"].items()}
    ok["regret is best-in-scenario minus payoff"] = r["regret"][0] == [0, 1, 9] and r["regret"][2] == [8, 1, 0]
    ok["minimax-regret picks balanced (worst regret 4)"] = c["minimax-regret"] == ["balanced"]
    ok["maximin picks defensive, maximax aggressive"] = c["maximin"] == ["defensive"] and c["maximax"] == ["aggressive"]
    ok["expected (uniform) picks balanced (7/3)"] = c["expected"] == ["balanced"]
    ok["the rules disagree, so the verdict is SPLIT"] = r["verdict"] == "SPLIT"
    rw = decide(acts, scen, pay, weights=[0.8, 0.1, 0.1])
    ok["weights move the expected choice (bull-heavy -> aggressive)"] = rw["choices"]["expected"][0] == ["aggressive"]
    rh = decide(acts, scen, pay, alpha=1.0)
    ok["hurwicz alpha 1 equals maximax"] = rh["choices"]["hurwicz"][0] == rh["choices"]["maximax"][0]
    dom = decide(["a", "b", "c"], ["s1", "s2"], [[1, 1], [2, 1], [3, 3]])
    ok["dominated actions are named with their dominator"] = ("a", "b") in dom["dominated"] or ("a", "c") in dom["dominated"]
    ok["one action best everywhere is ROBUST"] = dom["verdict"] == "ROBUST" and dom["choices"]["maximin"][0] == ["c"]
    rc = decide(["x", "y"], ["s1", "s2"], [[5, 1], [3, 3]], cost=True)
    ok["--cost flips the direction (lower cost wins maximin)"] = rc["choices"]["maximin"][0] == ["y"]
    mm = decide(["A", "B", "C"], ["s1", "s2"], [[10, 0], [4, 4], [0, 10]])
    ok["minimax-regret uses the WORST regret (B, 6), not the total (A or C, 10)"] = mm["choices"]["minimax-regret"][0] == ["B"]
    ce = decide(["x", "y"], ["s1", "s2"], [[5, 1], [4, 4]], cost=True)
    ok["--cost: the lower mean cost wins expected (x, 3 vs 4)"] = ce["choices"]["expected"][0] == ["x"]
    eq = decide(["a", "b"], ["s1", "s2"], [[1, 1], [1, 1]])
    ok["identical rows do not dominate each other"] = eq["dominated"] == []
    try:
        decide(acts, scen, pay, weights=[0.5, 0.5])
        ok["bad weights are refused"] = False
    except ValueError:
        ok["bad weights are refused"] = True
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "p.csv"
        p.write_text("action,bull,flat,bear\naggressive,10,2,-8\nbalanced,6,3,-2\ndefensive,2,2,1\n", encoding="utf-8")
        import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()):
            rc1 = main([str(p)])
            p.write_text("action,s1,s2\nc,3,3\na,1,1\n", encoding="utf-8")
            rc0 = main([str(p)])
        ok["exit 1 SPLIT, 0 ROBUST"] = (rc1, rc0) == (1, 0)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
