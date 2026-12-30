"""model_route.py - which model is the cheapest that passed a task kind, from usage.txt. For each sheet and arm it
lists every model: runs, RIGHT runs, mean cost; then names the cheapest model with at least 3 runs and no WRONG run
(--wrong N allows N). Reads usage.txt through armsGHM.load. Reads only. No session, no tokens.

    python3 -B model_route.py                       every sheet and arm
    python3 -B model_route.py --sheet wide-resume   only sheets whose name holds this
    python3 -B model_route.py --arm bare            only this arm
    python3 -B model_route.py --escalate [CHEAP DEAR]   "CHEAP, then DEAR on WRONG" vs always DEAR vs always CHEAP (haiku sonnet)
    python3 -B model_route.py --verified [ARM MODEL]     the task kinds MODEL may be sent under ARM (x-apex haiku)
    python3 -B model_route.py --selftest

--escalate: for each task kind (the row's q) it takes the sheets where both models have 3+ RIGHT/WRONG runs, the
mean cost and right-rate of each, and computes, with the two models' tries independent: always CHEAP = (c1, p1); always DEAR
= (c2, p2); CHEAP then DEAR on WRONG = (c1 + (1-p1)*c2, p1 + (1-p1)*p2). Prints cost, right-rate and right per dollar per
task kind and overall (each sheet counts once); the winner is the cheapest policy within 2 points of the best right-rate.

--verified: one line per task kind (the row's q), on the newest version of its sheet that MODEL sat under ARM: VERIFIED
is 5 runs or more and none WRONG, TOO FEW is under 5 with none WRONG, else NOT. subagents.lean sends Haiku by this list.

NO KEY rows are left out. A model with fewer than 3 runs is never named the route. Standard library only.
"""

from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "workshop" / "bench"))
import armsGHM  # noqa: E402

MIN_RUNS = 3
SURE_RUNS = 5               # --verified: the runs model-router-test asks for before a kind of task is trusted to a model
TOLERANCE = 0.02            # --escalate: right-rate points a cheaper policy may give up and still win


def worked(row: dict) -> bool:
    """A run the API killed measured the outage, not the model (2026-11-25: 1,031 of them logged as WRONG)."""
    return row.get("stop") != "api_error"


def table(rows: list, sheet_only: str = "", arm_only: str = "", wrong_ok: int = 0) -> list[str]:
    groups = defaultdict(lambda: defaultdict(list))
    for row in rows:
        if row.get("verdict") == "NO KEY" or not worked(row) or (sheet_only and sheet_only not in row["sheet"]):
            continue
        if arm_only and row["arm"] != arm_only:
            continue
        groups[(row["sheet"], row["arm"])][row.get("model", "?")].append(row)
    lines = []
    for (sheet, arm), models in sorted(groups.items()):
        lines.append(f"{sheet[:44]} | {arm}")
        best = None
        for model, runs in sorted(models.items()):
            right = sum(r.get("verdict") == "RIGHT" for r in runs)
            wrong = len(runs) - right
            mean = sum(float(r.get("cost_list_usd") or 0) for r in runs) / len(runs)
            lines.append(f"    {model:<10} runs {len(runs):<3} right {right:<3} wrong {wrong:<3} mean ${mean:.4f}")
            if len(runs) >= MIN_RUNS and wrong <= wrong_ok and (best is None or mean < best[1]):
                best = (model, mean)
        lines.append("    ROUTE: " + (f"{best[0]} (cheapest with 3+ runs, no more than {wrong_ok} WRONG)"
                                       if best else f"none: no model has 3+ runs within {wrong_ok} WRONG"))
    return lines or ["no rows in usage.txt for that filter"]


def verified(rows: list, arm: str = "x-apex", model: str = "haiku") -> dict:
    """{task kind: (state, right, runs, mean cost)} for one model under one arm, each sheet's newest version only."""
    rows = [r for r in rows if r.get("arm") == arm and r.get("model") == model and r.get("verdict") in ("RIGHT", "WRONG") and worked(r)]
    newest = {}
    for r in sorted(rows, key=lambda r: r.get("t", "")):
        newest[r["sheet"].split()[0]] = r["sheet"]
    kinds = defaultdict(list)
    for r in rows:
        if newest[r["sheet"].split()[0]] == r["sheet"]:
            kinds[r.get("q") or "?"].append(r)
    out = {}
    for q, runs in sorted(kinds.items()):
        right = sum(r["verdict"] == "RIGHT" for r in runs)
        state = "NOT" if right < len(runs) else "VERIFIED" if len(runs) >= SURE_RUNS else "TOO FEW"
        out[q] = (state, right, len(runs), sum(float(r.get("cost_list_usd") or 0) for r in runs) / len(runs))
    return out


def escalation(rows: list, cheap: str = "haiku", dear: str = "sonnet") -> list[str]:
    """Expected cost and right-rate of always cheap, always dear, and cheap-then-dear-on-WRONG, per task kind and overall."""
    per = defaultdict(lambda: defaultdict(list))
    for row in rows:
        if row.get("verdict") in ("RIGHT", "WRONG") and row.get("model") in (cheap, dear) and worked(row):
            per[(row.get("q") or "?", row["sheet"])][row["model"]].append(row)
    kinds = defaultdict(list)                                   # q -> [(c1, p1, c2, p2)] one per sheet with both models
    for (q, _sheet), by in per.items():
        if len(by[cheap]) >= MIN_RUNS and len(by[dear]) >= MIN_RUNS:
            c1, p1 = (sum(float(r.get("cost_list_usd") or 0) for r in by[cheap]) / len(by[cheap]),
                      sum(r["verdict"] == "RIGHT" for r in by[cheap]) / len(by[cheap]))
            c2, p2 = (sum(float(r.get("cost_list_usd") or 0) for r in by[dear]) / len(by[dear]),
                      sum(r["verdict"] == "RIGHT" for r in by[dear]) / len(by[dear]))
            kinds[q].append((c1, p1, c2, p2))

    def policies(cells: list) -> dict:
        n = len(cells)
        mean = lambda f: sum(f(*c) for c in cells) / n  # noqa: E731
        return {f"always {cheap}": (mean(lambda c1, p1, c2, p2: c1), mean(lambda c1, p1, c2, p2: p1)),
                f"always {dear}": (mean(lambda c1, p1, c2, p2: c2), mean(lambda c1, p1, c2, p2: p2)),
                f"{cheap} then {dear}": (mean(lambda c1, p1, c2, p2: c1 + (1 - p1) * c2),
                                         mean(lambda c1, p1, c2, p2: p1 + (1 - p1) * p2))}

    def block(title: str, cells: list) -> list[str]:
        pol = policies(cells)
        best = max(p for _, p in pol.values())
        win = min((k for k in pol if pol[k][1] >= best - TOLERANCE), key=lambda k: pol[k][0])
        out = [f"{title} ({len(cells)} sheets)"]
        out += [f"    {k:<22} cost ${c:.4f}  right {p:.1%}  right/$ {p / c if c else 0:.1f}" for k, (c, p) in pol.items()]
        return out + [f"    WINS: {win} (cheapest within 2 points of the best right-rate)"]
    if not kinds:
        return [f"no sheet has {MIN_RUNS}+ RIGHT/WRONG runs of both {cheap} and {dear}"]
    lines = []
    for q, cells in sorted(kinds.items()):
        lines += block(f"task kind {q}", cells)
    return lines + block("OVERALL", [c for cells in kinds.values() for c in cells])


def selftest() -> int:
    def row(model, cost_, verdict_="RIGHT"):
        return {"sheet": "task abc", "arm": "bare", "model": model, "cost_list_usd": cost_, "verdict": verdict_}
    rows = [row("opus", 1.0)] * 3 + [row("sonnet", 0.5)] * 3 + [row("haiku", 0.2, "RIGHT" if i else "WRONG") for i in range(3)]
    rows += [row("haiku", 0.1)] * 2 + [row("sonnet", 0.01, "NO KEY")]
    out = "\n".join(table(rows))
    bad = [] if "ROUTE: sonnet" in out else ["sonnet should be the route: haiku had a WRONG run, the others were too few"]
    bad += [] if "ROUTE: haiku" not in out else ["haiku had a WRONG run and was named the route"]
    bad += [] if "mean $0.5000" in out else ["mean cost of sonnet is wrong"]
    def pair(q, model, cost_, verdicts):
        return [{"sheet": "s-" + q, "q": q, "arm": "bare", "model": model, "cost_list_usd": cost_, "verdict": v} for v in verdicts]
    # k1: haiku 0.1 right 2/4, sonnet 1.0 right 4/4 -> escalate cost 0.1+0.5*1.0=0.6, right 100%; k2: haiku always right
    syn = pair("k1", "haiku", 0.1, ["RIGHT", "RIGHT", "WRONG", "WRONG"]) + pair("k1", "sonnet", 1.0, ["RIGHT"] * 4)
    syn += pair("k2", "haiku", 0.1, ["RIGHT"] * 3) + pair("k2", "sonnet", 1.0, ["RIGHT"] * 3) + pair("k3", "haiku", 0.1, ["RIGHT"])
    syn += [dict(r, stop="api_error") for r in pair("k2", "haiku", 0.5, ["WRONG"] * 3)]   # an outage is not haiku's WRONG
    esc = "\n".join(escalation(syn))
    first = esc.split("task kind k2")[0]
    bad += [] if "cost $0.6000  right 100.0%" in first and "WINS: haiku then sonnet" in first else ["k1 escalation cost or right-rate is wrong"]
    bad += [] if "task kind k3" not in esc else ["a kind with 1 run was scored"]
    bad += [] if "OVERALL (2 sheets)" in esc else ["no overall block"]
    bad += [] if esc.split("task kind k2")[1].split("WINS: ")[1].startswith("always haiku") else ["k2: always haiku should win (always right, cheapest)"]
    def sat(q, sheet, t, verdicts, arm="x-apex"):
        return [{"sheet": sheet, "q": q, "arm": arm, "model": "haiku", "t": t, "cost_list_usd": 0.1, "verdict": v} for v in verdicts]
    seen = verified(sat("a", "s.toml old", "1", ["WRONG"]) + sat("a", "s.toml new", "2", ["RIGHT"] * 5) + sat("b", "u.toml x", "1", ["RIGHT"] * 4)
                    + sat("c", "v.toml x", "1", ["RIGHT"] * 9 + ["WRONG"]) + sat("d", "w.toml x", "1", ["RIGHT"] * 9, "bare"))
    bad += [] if {q: v[0] for q, v in seen.items()} == {"a": "VERIFIED", "b": "TOO FEW", "c": "NOT"} else [f"--verified is wrong: {seen}"]
    print("\n".join(bad) or "MODEL ROUTE OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    args = sys.argv[1:]
    if "--escalate" in args:
        names = [a for a in args[args.index("--escalate") + 1:] if not a.startswith("--")][:2]
        print("\n".join(escalation(armsGHM.load(), *names)))
        sys.exit(0)
    if "--verified" in args:
        names = [a for a in args[args.index("--verified") + 1:] if not a.startswith("--")][:2]
        for q, (state, right, runs, mean) in verified(armsGHM.load(), *names).items():
            print(f"{state:<9} {q:<18} right {right}/{runs}  mean ${mean:.4f}")
        sys.exit(0)
    sheet = args[args.index("--sheet") + 1] if "--sheet" in args else ""
    arm = args[args.index("--arm") + 1] if "--arm" in args else ""
    wrong = int(args[args.index("--wrong") + 1]) if "--wrong" in args else 0
    print("\n".join(table(armsGHM.load(), sheet, arm, wrong)))
