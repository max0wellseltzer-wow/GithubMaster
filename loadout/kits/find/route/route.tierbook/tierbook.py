"""route.tierbook: keeps one book of measured rows (job, model, effort, cost, passed) and answers a job with the cheapest setting that passed.

Card 177, bred from agent-model-effort-ladder x route.helpcost (crossover): the ladder is the method and helpcost holds
the prices; this child keeps the rows and answers from them, so the choice rests on what was measured, not on a guess.

    python -B tierbook.py add <job> <model> <effort> <cost> <pass|fail>
    python -B tierbook.py show <job>            prints "model effort cost" of the cheapest passing row, or nothing
    python -B tierbook.py --selftest

The book is a TSV kept in the git folder (route/tierbook.tsv), never tracked. A setting that failed is never shown.
Cost every session: 0 at start; disk only, and no hook runs. Measured: not measured.
"""

import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(next((q / "kits" for q in HERE.parents if q.name == "loadout"), HERE)))
import hookkit as kit  # noqa: E402

HEAD = ["job", "model", "effort", "cost", "passed"]


def book(top: Path) -> Path:
    return kit.home(top) / "route" / "tierbook.tsv"


def rows(path: Path) -> list:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    return [line.split("\t") for line in lines[1:] if len(line.split("\t")) == len(HEAD)]


def add(path: Path, job: str, model: str, effort: str, cost: str, passed: bool) -> None:
    fields = [job, model, effort]
    if any(not x or "\t" in x or "\n" in x for x in fields):
        raise SystemExit("REFUSED: job, model and effort must be non-empty and hold no tab or newline.")
    path.parent.mkdir(parents=True, exist_ok=True)
    fresh = not path.is_file()
    with path.open("a", encoding="utf-8") as out:
        if fresh:
            out.write("\t".join(HEAD) + "\n")
        out.write("\t".join(fields + [f"{float(cost):.4f}", "1" if passed else "0"]) + "\n")


def show(path: Path, job: str) -> str:
    passing = [row for row in rows(path) if row[0] == job and row[4] == "1"]
    if not passing:
        return ""
    best = min(passing, key=lambda row: float(row[3]))
    return f"{best[1]} {best[2]} {best[3]}"


def selftest() -> int:
    bad, top = [], kit.sandbox()
    path = book(top)
    add(path, "fix-bug", "haiku", "low", "0.01", False)
    add(path, "fix-bug", "sonnet", "low", "0.05", True)
    add(path, "fix-bug", "opus", "high", "0.20", True)
    bad += ["show did not pick the cheapest passing row"] * (show(path, "fix-bug") != "sonnet low 0.0500")
    bad += ["show named a setting that failed"] * ("haiku" in show(path, "fix-bug"))
    bad += ["a job with no rows was not silent"] * (show(path, "never-run") != "")
    bad += ["the book was not kept on disk"] * (len(rows(path)) != 3)
    return kit.report("ROUTE TIERBOOK", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    top = kit.root({"cwd": os.getcwd()})
    args = sys.argv[1:]
    if args[:1] == ["add"] and len(args) == 6 and args[5] in ("pass", "fail"):
        add(book(top), args[1], args[2], args[3], args[4], args[5] == "pass")
    elif args[:1] == ["show"] and len(args) == 2:
        said = show(book(top), args[1])
        print(said) if said else None
    else:
        sys.exit("usage: tierbook.py add <job> <model> <effort> <cost> <pass|fail> | show <job> | --selftest")
