"""receipt_judge.py - the receipt rule of wayfinder TESTS.md, applied to usage.txt. An arm is a RECEIPT against
bare only when every bare run costs more than every run of the arm, with at least 3 runs a side, on the same
sheet, question and model. Reads usage.txt through armsGHM.load. Reads only. No session, no tokens.

    python3 -B receipt_judge.py                    every arm against bare, every sheet
    python3 -B receipt_judge.py --arm lean-long    only this arm
    python3 -B receipt_judge.py --sheet wide       only sheets whose name holds this
    python3 -B receipt_judge.py --selftest

Verdicts: RECEIPT (cheaper on every run, and every arm run RIGHT); NOT ALL RIGHT (cheaper, but an arm run was
WRONG: a loss, as armsGHM counts it); NO RECEIPT (the costs overlap); TOO FEW (under 3 runs a side).
NO KEY rows are left out, as evolveGHM leaves them out, and so is a run the API killed (stop api_error), as
model_route.py leaves it out: it measured the outage, not the arm. Standard library only.
"""

from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "workshop" / "bench"))
import armsGHM  # noqa: E402

MIN_RUNS = 3
BARE = "bare"


def cost(row: dict) -> float:
    return float(row.get("cost_list_usd") or 0)


def verdict(bare: list, arm: list) -> str:
    if len(bare) < MIN_RUNS or len(arm) < MIN_RUNS:
        return "TOO FEW"
    if min(map(cost, bare)) <= max(map(cost, arm)):
        return "NO RECEIPT"
    return "RECEIPT" if all(r.get("verdict") == "RIGHT" for r in arm) else "NOT ALL RIGHT"


def judge(rows: list, arm_only: str = "", sheet_only: str = "") -> list[str]:
    groups = defaultdict(lambda: defaultdict(list))
    for row in rows:
        if row.get("verdict") == "NO KEY" or row.get("stop") == "api_error" or (sheet_only and sheet_only not in row["sheet"]):
            continue
        groups[(row["sheet"], row.get("q", ""), row.get("model", ""))][row["arm"]].append(row)
    lines = []
    for (sheet, q, model), arms in sorted(groups.items()):
        bare = arms.get(BARE, [])
        if not bare:
            continue
        for arm, runs in sorted(arms.items()):
            if arm == BARE or (arm_only and arm != arm_only):
                continue
            got = verdict(bare, runs)
            lines.append(f"{got:<14} {arm:<22} vs bare  {model:<8} {q[:24]:<24} "
                         f"runs {len(runs)}/{len(bare)}  arm ${min(map(cost, runs), default=0):.3f}-"
                         f"${max(map(cost, runs), default=0):.3f}  bare ${min(map(cost, bare), default=0):.3f}-"
                         f"${max(map(cost, bare), default=0):.3f}  [{sheet[:40]}]")
    return lines or ["no arm against bare found in usage.txt"]


def selftest() -> int:
    def row(arm, cost_, verdict_="RIGHT", q="q1"):
        return {"sheet": "s abc", "q": q, "model": "m", "arm": arm, "cost_list_usd": cost_, "verdict": verdict_}
    rows = [row("bare", c) for c in (1.0, 1.1, 1.2)]
    rows += [row("good", c) for c in (0.5, 0.6, 0.7)]
    rows += [row("wrong", c, "WRONG" if i == 0 else "RIGHT") for i, c in enumerate((0.5, 0.6, 0.7))]
    rows += [row("overlap", c) for c in (1.05, 0.9, 1.3)]
    rows += [row("tie", c, q="q4") for c in (1.0, 0.5, 0.6)] + [row("bare", c, q="q4") for c in (1.0, 1.1, 1.2)]      # arm max == bare min: a tie is no receipt
    rows += [row("under", c, q="q5") for c in (0.99, 0.5, 0.6)] + [row("bare", c, q="q5") for c in (1.0, 1.1, 1.2)]  # just under bare min: a receipt
    rows += [row("short", c, q="q2") for c in (0.1, 0.2)] + [row("bare", c, q="q2") for c in (1.0, 1.0, 1.0)]
    rows += [row("good", 9.0, "NO KEY", q="q3")]
    rows += [row(a, c, q="q6") for a, cs in (("bare", (1.0, 1.1, 1.2)), ("outage", (0.5, 0.6, 0.7))) for c in cs]
    rows += [dict(row(a, 0.01, "WRONG", q="q6"), stop="api_error") for a in ("bare", "outage")]       # an outage is no loss of the arm, and no cheap bare run
    out = "\n".join(judge(rows))
    bad = []
    for want in ("RECEIPT", "NOT ALL RIGHT", "NO RECEIPT", "TOO FEW"):
        bad += [] if want in out else [f"missing verdict {want}"]
    got = {line[15:37].strip(): line[:14].strip() for line in judge(rows) if "runs 3/3" in line}
    for arm_, want_ in (("good", "RECEIPT"), ("wrong", "NOT ALL RIGHT"), ("overlap", "NO RECEIPT"), ("tie", "NO RECEIPT"), ("under", "RECEIPT"), ("outage", "RECEIPT")):
        bad += [] if got.get(arm_) == want_ else [f"arm {arm_}: want {want_}, got {got.get(arm_)}"]
    bad += [] if "NO KEY" not in out else ["a NO KEY row was judged"]
    print("\n".join(bad) or "RECEIPT JUDGE OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    args = sys.argv[1:]
    arm = args[args.index("--arm") + 1] if "--arm" in args else ""
    sheet = args[args.index("--sheet") + 1] if "--sheet" in args else ""
    print("\n".join(judge(armsGHM.load(), arm, sheet)))
