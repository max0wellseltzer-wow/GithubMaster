"""Record a test run so it outlives the session that ran it: the arm, the task, the model, its row, where its
transcript is, and what was decided from it. Installed by ledger.run as .claude/hooks/ledger_run.py, beside
changelog.py (memory.changelog), which keeps the file. Standard library only.

    python ledger_run.py add --arm <arm> --task <task> --model <model> --row <key> --transcript <path>
                             (--usage <usage.txt> | --cost <usd> --verdict RIGHT|WRONG|"NO KEY"|"NO ANSWER")
                             [--phase <n>] [--decided "<what was decided from it>"] [--ledger <file>] [--date YYYY-MM-DD]
    python ledger_run.py show [--asof <date>] [--ledger <file>]

The ledger is one file, <repo>/ledger/runs.md unless --ledger names another, in indra's codebook form. One row
an arm on a task on a model (`task/model/arm`) holds what stands now: runs, how many were right, the cheapest and
dearest run, the last row and transcript, and what was decided. Every add is also a row of the change log, so
`show --asof` gives the standing on any date and `changelog.py check` proves the two agree.

--row is the run's `t` in the bench's usage file. `t` is to the second, so it does not name a row by itself (in
this repo's usage.txt on 2026-11-24, 11 values of `t` stood on two rows each, the two phases of a resume task):
the row is the one with that `t` AND the given arm, model and task (`q`), and --phase where two still match.
With --usage the cost and the verdict are read from that row, never typed (--cost and --verdict are then refused);
no such row, or more than one, is refused, and so is a row with no cost. Without --usage both are typed.

A run is recorded once: the same row (and phase) under the same arm, task and model is refused a second time.
The same `t` under another arm is another run. An arm, task or model that holds a `/`, and a row or phase that
holds a space, are refused: the first would let two names read as one item, the second as one row.
A cost that is not a number of dollars, zero or more, is refused. A refused add writes nothing, not even an empty
ledger. A transcript path that is not on this machine is recorded and said: in a cloud session it is gone when
the session ends unless it was pushed. Run from GithubMaster's own piece folder, not installed, the default
ledger is ./ledger/runs.md of the folder the command is run in.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.append(str(HERE.parents[1] / "memory" / "memory.changelog"))     # installed: beside it. In GithubMaster: its piece
import changelog  # noqa: E402

FIELDS = ["runs", "right", "cost_min", "cost_max", "last_row", "last_transcript", "decided"]
L0 = "every recorded test run: one row an arm on a task on a model; the change log below holds each run"
VERDICTS = ("RIGHT", "WRONG", "NO KEY", "NO ANSWER")      # the four the bench writes; only RIGHT counts as right


def default_ledger() -> Path:
    root = HERE.parents[1] if HERE.parent.name == ".claude" else Path.cwd()
    return root / "ledger" / "runs.md"


def usage_row(usage: Path, key: str, arm: str, model: str, task: str, phase: str = "") -> dict:
    """The one row of the bench's usage file with this `t`, arm, model and task (and phase, when given)."""
    rows = [json.loads(line) for line in Path(usage).read_text(encoding="utf-8").split("\n") if line.startswith("{")]
    at = [row for row in rows if row.get("t") == key]
    found = [row for row in at if (row.get("arm"), row.get("model"), row.get("q")) == (arm, model, task)
             and (not phase or str(row.get("phase")) == phase)]
    if len(found) != 1:
        seen = "; ".join(sorted({f"arm {r.get('arm')!r} model {r.get('model')!r} task {r.get('q')!r} phase {r.get('phase')!r}" for r in at}))
        raise changelog.Refused(f"{usage} has {len(found)} rows with t = {key!r} for arm {arm!r}, model {model!r}, task {task!r}"
                                + (f", phase {phase!r}" if phase else "") + (f". At that t it has: {seen}" if at else ". No row has that t")
                                + (". Give --phase" if len(found) > 1 else ""))
    if not isinstance(found[0].get("cost_list_usd"), (int, float)):
        raise changelog.Refused(f"row {key} has no cost (cost_list_usd is {found[0].get('cost_list_usd')!r})")
    return found[0]


def add(ledger: Path, arm: str, task: str, model: str, row: str, transcript: str, cost: float, verdict: str,
        decided: str = "", date: str = "", phase: str = "") -> str:
    """Record one run. Returns the item it was recorded under. Everything is checked before anything is written."""
    if verdict not in VERDICTS:
        raise changelog.Refused(f"the verdict is {verdict!r}; it is one of {', '.join(VERDICTS)}")
    if not (arm and task and model and row and transcript):
        raise changelog.Refused("arm, task, model, row and transcript are all needed: a run with one missing cannot be found again")
    if any("/" in part for part in (arm, task, model)):
        raise changelog.Refused(f"arm {arm!r}, task {task!r} or model {model!r} holds a /: two names would read as one item")
    if any(c.isspace() for c in row + phase):
        raise changelog.Refused(f"row {row!r} or phase {phase!r} holds a space: it would read as another row")
    if not isinstance(cost, (int, float)) or not math.isfinite(cost) or cost < 0:
        raise changelog.Refused(f"the cost is {cost!r}; it is a number of dollars, zero or more")
    ledger, item, ident = Path(ledger), f"{task}/{model}/{arm}", f"row={row}" + (f"#{phase}" if phase else "")
    for text, what in ((item, "item"), (ident, "row"), (transcript, "value"), (decided, "value")):
        changelog.clean(text, what)
    if date:
        changelog.dated(date)
    if not ledger.is_file():
        try:
            changelog.new(ledger, L0, FIELDS)
        except SystemExit:                    # another writer made it in the same instant
            pass

    def changes(book: dict) -> list:
        if any(i == item and why.split(" ", 1)[0] == ident for _d, i, _f, _o, _n, why in book["log"]):
            raise changelog.Refused(f"{ident[4:]} is already recorded under {item}")
        now = book["now"].get(item, {})
        low, high = float(now.get("cost_min") or cost), float(now.get("cost_max") or cost)
        out = [(item, "runs", str(int(now.get("runs") or 0) + 1)),
               (item, "right", str(int(now.get("right") or 0) + (verdict == "RIGHT"))),
               (item, "cost_min", f"{min(low, cost):.4f}"), (item, "cost_max", f"{max(high, cost):.4f}"),
               (item, "last_row", ident[4:]), (item, "last_transcript", transcript)]
        return out + ([(item, "decided", decided)] if decided else [])

    changelog.change(ledger, changes, f"{ident} {verdict} ${cost:.4f}", date)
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
    put.add_argument("--phase", default="")
    put.add_argument("--decided", default="")
    put.add_argument("--date", default="")
    show = sub.add_parser("show")
    show.add_argument("--asof", default="")
    for verb in (put, show):
        verb.add_argument("--ledger", type=Path, default=None)
    a = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    ledger = a.ledger or default_ledger()
    if a.verb == "show":
        if not ledger.is_file():
            print(f"{ledger}: no run recorded yet")
            return 0
        book = changelog.read(ledger.read_text(encoding="utf-8-sig"))
        for fault in book["faults"]:
            print(fault)
        for item, values in (changelog.asof(book, a.asof) if a.asof else book["now"]).items():
            print("|".join([item, *(f"{field}={values[field]}" for field in book["fields"] if values.get(field))]))
        return 1 if book["faults"] else 0
    cost, verdict = a.cost, a.verdict
    if a.usage:
        if cost is not None or verdict is not None:
            ap.error("with --usage the cost and verdict are read from the row: leave --cost and --verdict out")
        found = usage_row(a.usage, a.row, a.arm, a.model, a.task, a.phase)
        cost, verdict = found["cost_list_usd"], found["verdict"]
    elif cost is None or verdict is None:
        ap.error("give --usage <file>, or both --cost and --verdict")
    item = add(ledger, a.arm, a.task, a.model, a.row, a.transcript, cost, verdict, a.decided, a.date, a.phase)
    here = "" if Path(a.transcript).exists() else " (the transcript is not on this machine: push it, or the path leads nowhere)"
    print(f"recorded under {item} in {ledger}{here}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
