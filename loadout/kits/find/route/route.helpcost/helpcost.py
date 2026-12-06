"""route.helpcost: start a helper through this wrapper and its usage lands in a ledger line.

    python .claude/hooks/helpcost.py run [--arm A] [--task T] -- <the helper's start line, as argv>
    python helpcost.py --selftest

The helper must print `claude -p --output-format json` (one JSON object with `usage` and `total_cost_usd`). The
wrapper passes the helper's stdout through, and appends one JSON line to .claude/state/helper-ledger.txt:
time, arm, task, model, input, output, cache read, cache write, cost. A helper that exits non-zero, or prints no
usage, gets no silent pass: the wrapper writes a line marked UNKNOWN and exits 1, so no helper run goes unrecorded
and none is guessed. Core only: the line is not yet joined to card 001's ledger_run.py (not built).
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
    print(__doc__)
    sys.exit(2)
