"""model_route.py - which model is the cheapest that passed a task kind, from usage.txt. For each sheet and arm it
lists every model: runs, RIGHT runs, mean cost; then names the cheapest model with at least 3 runs and no WRONG run
(--wrong N allows N). Reads usage.txt through armsGHM.load. Reads only. No session, no tokens.

    python3 -B model_route.py                       every sheet and arm
    python3 -B model_route.py --sheet wide-resume   only sheets whose name holds this
    python3 -B model_route.py --arm bare            only this arm
    python3 -B model_route.py --selftest

NO KEY rows are left out. A model with fewer than 3 runs is never named the route. Standard library only.
"""

from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "workshop" / "bench"))
import armsGHM  # noqa: E402

MIN_RUNS = 3


def table(rows: list, sheet_only: str = "", arm_only: str = "", wrong_ok: int = 0) -> list[str]:
    groups = defaultdict(lambda: defaultdict(list))
    for row in rows:
        if row.get("verdict") == "NO KEY" or (sheet_only and sheet_only not in row["sheet"]):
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
        lines.append("    ROUTE: " + (f"{best[0]} (cheapest with {MIN_RUNS}+ runs, no more than {wrong_ok} WRONG)"
                                       if best else f"none: no model has {MIN_RUNS}+ runs within {wrong_ok} WRONG"))
    return lines or ["no rows in usage.txt for that filter"]


def selftest() -> int:
    def row(model, cost_, verdict_="RIGHT"):
        return {"sheet": "task abc", "arm": "bare", "model": model, "cost_list_usd": cost_, "verdict": verdict_}
    rows = [row("opus", 1.0)] * 3 + [row("sonnet", 0.5)] * 3 + [row("haiku", 0.2, "RIGHT" if i else "WRONG") for i in range(3)]
    rows += [row("haiku", 0.1)] * 2 + [row("sonnet", 0.01, "NO KEY")]
    out = "\n".join(table(rows))
    bad = [] if "ROUTE: sonnet" in out else ["sonnet should be the route: haiku had a WRONG run, the others were too few"]
    bad += [] if "ROUTE: haiku" not in out else ["haiku had a WRONG run and was named the route"]
    bad += [] if "mean $0.5000" in out else ["mean cost of sonnet is wrong"]
    print("\n".join(bad) or "MODEL ROUTE OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    args = sys.argv[1:]
    sheet = args[args.index("--sheet") + 1] if "--sheet" in args else ""
    arm = args[args.index("--arm") + 1] if "--arm" in args else ""
    wrong = int(args[args.index("--wrong") + 1]) if "--wrong" in args else 0
    print("\n".join(table(armsGHM.load(), sheet, arm, wrong)))
