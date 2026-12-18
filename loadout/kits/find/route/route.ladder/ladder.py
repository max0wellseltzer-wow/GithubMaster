"""ladder.py: the bookkeeping of a haiku-first ladder. Never a switch inside a session; a fresh one per rung.

    ladder.py try <ledger> <task> <model> pass|fail <usd>   records an attempt, prints what comes next
    ladder.py sum <ledger> <top-model-usd-per-task>         summed cost of the ladder against the top model alone
    ladder.py --selftest

Rungs: haiku, sonnet, opus. On `fail` it prints "next: fresh session on <model> from the packet". On pass or the top
rung it prints "done". The ledger is a JSON-lines file given by the caller. It starts no session itself.
"""

import json
import sys
from pathlib import Path

RUNGS = ["haiku", "sonnet", "opus"]


def record(ledger: Path, task: str, model: str, grade: str, usd: float) -> str:
    with ledger.open("a", encoding="utf-8") as out:
        out.write(json.dumps({"task": task, "model": model, "grade": grade, "usd": usd}) + "\n")
    if grade == "pass" or model not in RUNGS or model == RUNGS[-1]:
        return "done"
    return f"next: fresh session on {RUNGS[RUNGS.index(model) + 1]} from the packet"


def total(ledger: Path, top_alone: float) -> str:
    rows = [json.loads(x) for x in ledger.read_text(encoding="utf-8").splitlines() if x.strip()] if ledger.is_file() else []
    tasks = {r["task"] for r in rows}
    spent, alone = sum(r["usd"] for r in rows), top_alone * len(tasks)
    return f"{len(tasks)} tasks, {len(rows)} attempts: ladder ${spent:.3f} vs top alone ${alone:.3f} -> " + (
        "DEAD (ladder dearer)" if spent > alone and len(tasks) >= 10 else "alive" if tasks else "no rows")


def selftest() -> int:
    import tempfile
    led, bad = Path(tempfile.mkdtemp()) / "l.jsonl", []
    bad += ["no next rung"] * ("sonnet" not in record(led, "t1", "haiku", "fail", 0.01))
    bad += ["pass not done"] * (record(led, "t1", "sonnet", "pass", 0.05) != "done")
    bad += ["top not done"] * (record(led, "t2", "opus", "fail", 0.3) != "done")
    line = total(led, 0.2)
    bad += ["sum wrong"] * ("2 tasks, 3 attempts" not in line or "$0.360" not in line or "$0.400" not in line)
    bad += ["empty"] * ("no rows" not in total(Path(tempfile.mkdtemp()) / "none", 1))
    for item in bad:
        print("  " + item)
    print("ROUTE LADDER FAILED" if bad else "ROUTE LADDER OK")
    return 1 if bad else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--selftest"]:
        sys.exit(selftest())
    if len(a) == 6 and a[0] == "try":
        print(record(Path(a[1]), a[2], a[3], a[4], float(a[5])))
    elif len(a) == 3 and a[0] == "sum":
        print(total(Path(a[1]), float(a[2])))
    else:
        sys.exit(__doc__)
