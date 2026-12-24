"""route.helpcost: start a helper through this wrapper and its usage lands in a ledger line.

    python .claude/hooks/helpcost.py run [--arm A] [--task T] -- <the helper's start line, as argv>
    python .claude/hooks/helpcost.py verdict RIGHT|WRONG [--arm A] [--task T]     judge the newest run not judged yet
    python helpcost.py --selftest

The helper must print `claude -p --output-format json` (one JSON object with `usage` and `total_cost_usd`). The
wrapper passes the helper's stdout through, and appends one JSON line to .claude/state/helper-ledger.txt:
time, arm, task, model, input, output, cache read, cache write, cost. A helper that exits non-zero, or prints no
usage, gets no silent pass: the wrapper writes a line marked UNKNOWN and exits 1, so no helper run goes unrecorded
and none is guessed.
`verdict` hands that run, with its cost, to the ledger of runs (card 001's ledger_run.py, piece ledger.run, which asks
whether an answer was right and so cannot be told before someone has read it), and marks the line as judged. With
--arm or --task it takes the newest run of that arm or task. Nothing to judge, or no ledger.run here: it says so, exit 1.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

LEDGER = ".claude/state/helper-ledger.txt"


def helpcost_line(out: str, arm: str, task: str) -> dict | None:
    try:
        got = json.loads(out)
    except ValueError:
        return None
    use = got.get("usage") if isinstance(got, dict) else None
    if not isinstance(use, dict) or "total_cost_usd" not in got:
        return None
    models = got.get("modelUsage") or {}
    return {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "arm": arm, "task": task, "model": ",".join(models) or "UNKNOWN",
            "input": use.get("input_tokens", 0), "output": use.get("output_tokens", 0),
            "cache_read": use.get("cache_read_input_tokens", 0), "cache_write": use.get("cache_creation_input_tokens", 0),
            "cost_usd": got["total_cost_usd"]}


def helpcost_run(argv: list[str], arm: str, task: str, ledger: Path) -> int:
    done = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace")
    sys.stdout.write(done.stdout)
    row = helpcost_line(done.stdout, arm, task) if done.returncode == 0 else None
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with ledger.open("a", encoding="utf-8") as out:
        out.write(json.dumps(row or {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "arm": arm, "task": task, "cost_usd": "UNKNOWN",
                                     "why": f"exit {done.returncode}" if done.returncode else "no usage in the result"}) + "\n")
    if not row:
        print("helpcost: no usage taken from the helper; line written as UNKNOWN", file=sys.stderr)
    return 0 if row else 1


def helpcost_judge(verdict: str, arm: str, task: str, ledger: Path, runs: Path | None = None) -> int:
    """Join the newest unjudged run (of this arm and task, when named) to the ledger of runs, with its verdict."""
    if verdict not in ("RIGHT", "WRONG"):
        print("helpcost: the verdict is RIGHT or WRONG", file=sys.stderr)
        return 2
    here = Path(__file__).resolve().parent
    tool = next((p for p in (here / "ledger_run.py", here.parents[2] / "test" / "ledger" / "ledger.run" / "ledger_run.py") if p.is_file()), None)
    lines = ledger.read_text(encoding="utf-8").splitlines() if ledger.is_file() else []
    for at in range(len(lines) - 1, -1, -1):
        try:
            row = json.loads(lines[at])
        except ValueError:
            continue
        if "verdict" not in row and (not arm or row.get("arm") == arm) and (not task or row.get("task") == task):
            break
    else:
        print(f"helpcost: no run to judge in {ledger.as_posix()}", file=sys.stderr)
        return 1
    if tool is None:
        print("helpcost: ledger_run.py is not here: install kits/test/ledger/ledger.run, then judge again", file=sys.stderr)
        return 1
    cost = [] if row.get("cost_usd") in (None, "UNKNOWN") else ["--usd", str(row["cost_usd"])]
    done = subprocess.run([sys.executable, "-B", str(tool), "add", "--arm", row.get("arm") or "helper", "--task", row.get("task") or "untold",
                           "--model", row.get("model") or "UNKNOWN", "--verdict", verdict, *cost, "--row", json.dumps(row, sort_keys=True),
                           *(["--file", str(runs)] if runs else [])])
    if done.returncode == 0:
        lines[at] = json.dumps({**row, "verdict": verdict})
        ledger.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return done.returncode


def selftest() -> int:
    work = Path(tempfile.mkdtemp())
    ledger = work / "l.txt"
    good = json.dumps({"result": "x", "total_cost_usd": 0.022, "usage": {"input_tokens": 5, "output_tokens": 7,
                       "cache_read_input_tokens": 100, "cache_creation_input_tokens": 9}, "modelUsage": {"haiku": {}}})
    py = lambda code: [sys.executable, "-c", code]
    bad = []
    if helpcost_run(py(f"print({good!r})"), "a", "t", ledger) != 0:
        bad.append("a helper with usage exited non-zero")
    row = json.loads(ledger.read_text(encoding="utf-8").splitlines()[0])
    bad += ["usage not taken"] * (row.get("cost_usd") != 0.022 or row.get("cache_read") != 100 or row.get("model") != "haiku")
    bad += ["no-usage helper passed"] * (helpcost_run(py("print('just prose')"), "a", "t", ledger) != 1)
    bad += ["failing helper passed"] * (helpcost_run(py("raise SystemExit(2)"), "a", "t", ledger) != 1)
    lines = ledger.read_text(encoding="utf-8").splitlines()
    bad += ["a run has no ledger line"] * (len(lines) != 3 or "UNKNOWN" not in lines[1] + lines[2])
    runs = work / "ledger.md"
    judged = lambda: [json.loads(line).get("verdict") for line in ledger.read_text(encoding="utf-8").splitlines()]
    bad += ["the newest run was not judged first"] * (helpcost_judge("WRONG", "", "", ledger, runs) != 0 or judged() != [None, None, "WRONG"])
    helpcost_run(py(f"print({good!r})"), "b", "u", ledger)
    bad += ["the run of a named task was not the one judged"] * (helpcost_judge("RIGHT", "a", "t", ledger, runs) != 0
                                                                 or judged() != [None, "RIGHT", "WRONG", None])
    bad += ["the first run was not judged"] * (helpcost_judge("RIGHT", "a", "t", ledger, runs) != 0 or judged()[0] != "RIGHT")
    kept = [line for line in runs.read_text(encoding="utf-8").splitlines() if "|run|" in line]
    bad += [f"the ledger of runs holds {kept}"] * (len(kept) != 3 or "|run|t|haiku|a|RIGHT|0.022|" not in kept[2] or "|WRONG||" not in kept[0])
    bad += ["a run was judged twice, or a made-up verdict taken"] * (
        helpcost_judge("RIGHT", "a", "t", ledger, runs) != 1 or helpcost_judge("MAYBE", "", "", ledger, runs) != 2 or judged()[3] is not None)
    for item in bad:
        print("  " + item)
    print("route.helpcost FAILED" if bad else "route.helpcost OK")
    return 1 if bad else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--selftest"]:
        sys.exit(selftest())
    if args[:1] == ["run"] and "--" in args:
        cut = args.index("--")
        opts = dict(zip(args[1:cut:2], args[2:cut:2]))
        sys.exit(helpcost_run(args[cut + 1:], opts.get("--arm", ""), opts.get("--task", ""), Path(LEDGER)))
    if args[:1] == ["verdict"] and len(args) > 1:
        opts = dict(zip(args[2::2], args[3::2]))
        sys.exit(helpcost_judge(args[1].upper(), opts.get("--arm", ""), opts.get("--task", ""), Path(LEDGER)))
    print(__doc__)
    sys.exit(2)
