"""Record a test run so it outlives the session that ran it: the arm, the task, the model, its row, where its
transcript is, and what was decided from it. Installed by ledger.run as .claude/hooks/ledger_run.py, beside
changelog.py (memory.changelog), which keeps the file. Standard library only.

    python ledger_run.py add --arm <arm> --task <task> --model <model> --row <key> --transcript <path>
                             (--usage <usage.txt> | --cost <usd> --verdict RIGHT|WRONG)
                             [--decided "<what was decided from it>"] [--ledger <file>] [--date YYYY-MM-DD]
    python ledger_run.py show [--asof <date>] [--ledger <file>]

The ledger is one file, <repo>/ledger/runs.md unless --ledger names another, in indra's codebook form. One row
an arm on a task on a model (`task/model/arm`) holds what stands now: runs, how many were right, the cheapest and
dearest run, the last row and transcript, and what was decided. Every add is also a row of the change log, so
`show --asof` gives the standing on any date and `changelog.py check` proves the two agree.

--row is the run's key in the bench's usage file: its `t`. With --usage the cost and the verdict are read from
that row, never typed, and an arm, model or task that differs from the row is refused. A row recorded once is
refused a second time. A transcript path that is not on this machine is recorded and said: in a cloud session
it is gone when the session ends unless it was pushed.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.append(str(HERE.parents[1] / "memory" / "memory.changelog"))     # installed: beside it. In GithubMaster: its piece
import changelog  # noqa: E402

FIELDS = ["runs", "right", "cost_min", "cost_max", "last_row", "last_transcript", "decided"]
L0 = "every recorded test run: one row an arm on a task on a model; the change log below holds each run"
VERDICTS = ("RIGHT", "WRONG")


def default_ledger() -> Path:
    root = HERE.parents[1] if HERE.parent.name == ".claude" else Path.cwd()
    return root / "ledger" / "runs.md"


def usage_row(usage: Path, key: str) -> dict:
    rows = [json.loads(line) for line in Path(usage).read_text(encoding="utf-8").splitlines() if line.startswith("{")]
    found = [row for row in rows if row.get("t") == key]
    if len(found) != 1:
        raise changelog.Refused(f"{usage} has {len(found)} rows with t = {key!r}; a run is one row")
    return found[0]


def add(ledger: Path, arm: str, task: str, model: str, row: str, transcript: str, cost: float, verdict: str,
        decided: str = "", date: str = "") -> str:
    """Record one run. Returns the item it was recorded under."""
    if verdict not in VERDICTS:
        raise changelog.Refused(f"the verdict is {verdict!r}; it is one of {', '.join(VERDICTS)}")
    if not (arm and task and model and row and transcript):
        raise changelog.Refused("arm, task, model, row and transcript are all needed: a run with one missing cannot be found again")
    ledger, item, mark = Path(ledger), f"{task}/{model}/{arm}", f"row={row} "
    if not ledger.is_file():
        try:
            changelog.new(ledger, L0, FIELDS)
        except SystemExit:                    # another writer made it in the same instant
            pass

    def changes(book: dict) -> list:
        if any(i == item and why.startswith(mark) for _d, i, _f, _o, _n, why in book["log"]):
            raise changelog.Refused(f"row {row} is already recorded under {item}")
        now = book["now"].get(item, {})
        low, high = float(now.get("cost_min") or cost), float(now.get("cost_max") or cost)
        out = [(item, "runs", str(int(now.get("runs") or 0) + 1)),
               (item, "right", str(int(now.get("right") or 0) + (verdict == "RIGHT"))),
               (item, "cost_min", f"{min(low, cost):.4f}"), (item, "cost_max", f"{max(high, cost):.4f}"),
               (item, "last_row", row), (item, "last_transcript", transcript)]
        return out + ([(item, "decided", decided)] if decided else [])

    changelog.change(ledger, changes, f"{mark}{verdict} ${cost:.4f}", date)
    return item


def main(argv: list) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="record a test run in the repo's ledger")
    sub = ap.add_subparsers(dest="verb", required=True)
    put = sub.add_parser("add")
    for name in ("arm", "task", "model", "row", "transcript"):
        put.add_argument("--" + name, required=True)
    put.add_argument("--usage", type=Path, help="the bench's usage file: cost and verdict are read from the row")
    put.add_argument("--cost", type=float)
    put.add_argument("--verdict", choices=VERDICTS)
    put.add_argument("--decided", default="")
    put.add_argument("--date", default="")
    show = sub.add_parser("show")
    show.add_argument("--asof", default="")
    for verb in (put, show):
        verb.add_argument("--ledger", type=Path, default=None)
    a = ap.parse_args(argv)
    ledger = a.ledger or default_ledger()
    if a.verb == "show":
        if not ledger.is_file():
            print(f"{ledger}: no run recorded yet")
            return 0
        book = changelog.read(ledger.read_text(encoding="utf-8"))
        for fault in book["faults"]:
            print(fault)
        for item, values in (changelog.asof(book, a.asof) if a.asof else book["now"]).items():
            print("|".join([item, *(f"{field}={values[field]}" for field in book["fields"] if values.get(field))]))
        return 1 if book["faults"] else 0
    cost, verdict = a.cost, a.verdict
    if a.usage:
        found = usage_row(a.usage, a.row)
        differs = [f"{name} is {found.get(key)!r} in the row" for name, key, given in
                   (("arm", "arm", a.arm), ("model", "model", a.model), ("task", "q", a.task)) if found.get(key) != given]
        if differs:
            raise changelog.Refused(f"row {a.row}: " + "; ".join(differs))
        cost, verdict = found["cost_list_usd"], found["verdict"]
    elif cost is None or verdict is None:
        ap.error("give --usage <file>, or both --cost and --verdict")
    item = add(ledger, a.arm, a.task, a.model, a.row, a.transcript, cost, verdict, a.decided, a.date)
    here = "" if Path(a.transcript).exists() else " (the transcript is not on this machine: push it, or the path leads nowhere)"
    print(f"recorded under {item} in {ledger}{here}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
