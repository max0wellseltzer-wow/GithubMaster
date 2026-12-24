"""sleep.runner: a SessionEnd hook runs the jobs listed in config/night.txt, each under a time limit, one log line a job.

    SessionEnd hook:  python -S -B .claude/hooks/sleep_runner.py --hook
    python sleep_runner.py --selftest

config/night.txt: one job a line, `name | seconds | command`; blank lines and `#` lines are skipped. A job runs with
the checkout as its folder, its output thrown away, and GHM_TRANSCRIPT / GHM_SESSION set from the event. A first word
`python` runs as the interpreter that runs this hook. The log is <git folder>/ghm-night/log.txt, one line a job:
`<time> <name> ok|fail:<code>|timeout|error <seconds>`. A job that fails, hangs past its limit or cannot start is
logged and the next one runs; the hook never answers, so it can never hold a session's end. Silent with no file.
doctorGHM reads the log at a session start and tells of a job whose last run went wrong.
"""

from __future__ import annotations

import datetime
import os
import shlex
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

FILE = Path("config") / "night.txt"
DEFAULT_LIMIT = 30


def jobs(top: Path) -> list:
    """[(name, seconds, argv)] from config/night.txt; a malformed line is skipped."""
    try:
        lines = (top / FILE).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    found = []
    for line in lines:
        parts = [x.strip() for x in line.split("|", 2)]
        if line.lstrip().startswith("#") or len(parts) != 3 or not parts[2]:
            continue
        try:
            seconds, argv = float(parts[1] or DEFAULT_LIMIT), shlex.split(parts[2])
        except ValueError:
            continue
        if argv:
            found.append((parts[0], seconds, [sys.executable if argv[0] == "python" else argv[0]] + argv[1:]))
    return found


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") not in (None, "SessionEnd"):
        return None
    top = kit.root(ev)
    todo = jobs(top)
    if not todo:
        return None
    log = kit.home(top) / "ghm-night" / "log.txt"
    log.parent.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "GHM_TRANSCRIPT": str(ev.get("transcript_path") or ""), "GHM_SESSION": str(ev.get("session_id") or "")}
    for name, seconds, argv in todo:
        start, state = time.monotonic(), "ok"
        try:
            code = subprocess.run(argv, cwd=top, env=env, capture_output=True, timeout=seconds).returncode
            state = "ok" if code == 0 else f"fail:{code}"
        except subprocess.TimeoutExpired:
            state = "timeout"
        except OSError:
            state = "error"
        with log.open("a", encoding="utf-8") as out:
            out.write(f"{datetime.datetime.now().isoformat(timespec='seconds')} {name} {state} {time.monotonic() - start:.1f}\n")
    return None


def selftest() -> int:
    top = kit.sandbox()
    ev = {"hook_event_name": "SessionEnd", "cwd": str(top), "transcript_path": "t.jsonl"}
    log = kit.home(top) / "ghm-night" / "log.txt"
    bad = ["spoke or logged with no file"] * (reply(ev) is not None or log.exists())
    (top / "config").mkdir()
    (top / FILE).write_text("# jobs\nwrite | 5 | python -c \"import os;open('seen','w').write(os.environ['GHM_TRANSCRIPT'])\"\n"
                            "broken | 5 | python -c \"raise SystemExit(3)\"\nslow | 1 | python -c \"import time;time.sleep(6)\"\n"
                            "gone | 5 | /no/such/program\nbad line\nlast | 5 | python -c pass\n", encoding="utf-8")
    start = time.monotonic()
    bad += ["answered"] * (reply(ev) is not None)
    bad += ["held the end"] * (time.monotonic() - start > 5)
    rows = [x.split()[1:3] for x in log.read_text(encoding="utf-8").splitlines()] if log.is_file() else []
    bad += [f"log wrong: {rows}"] * (rows != [["write", "ok"], ["broken", "fail:3"], ["slow", "timeout"], ["gone", "error"], ["last", "ok"]])
    seen = top / "seen"
    bad += ["job did not see the transcript"] * (not seen.is_file() or seen.read_text() != "t.jsonl")
    return kit.report("sleep.runner", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
