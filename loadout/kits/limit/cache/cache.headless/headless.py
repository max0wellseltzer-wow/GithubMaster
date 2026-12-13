"""cache.headless: Set the flag that leaves per-machine prompt sections out of one-shot claude -p calls.

    python .claude/hooks/headless.py [claude arguments ...]     runs `claude`, adding the flag to a -p / --print call
    python headless.py --selftest

Why: card 016 (bred from ticket 16 item 5: 1,234 fewer tokens a call, a probe on the PC). A one-shot run reads
sections of the system prompt (working folder, git state, memory paths) that only a person at a terminal needs.
`claude --exclude-dynamic-system-prompt-sections` moves them out of the prompt. This wrapper adds the flag to a
call that has -p or --print, and only when `claude --help` lists it (the card dies if the flag is gone, and then
this passes the call through untouched). Calls without -p are never changed. The exit code is claude's.
Builds the core only: the bench's and helpers' own `claude -p` calls (benchGHM.py, fractal_helper.py) are other
pieces' files and still call claude directly; they must call this wrapper to get the saving. Not measured here:
the 29-installer answer and the 500-token floor.
Cost every session: 0 at start, 0 hooks. One `claude --help` a call.
Measured: not measured.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

FLAG = "--exclude-dynamic-system-prompt-sections"


def command(args: list[str], claude: str | list[str]) -> list[str]:
    """`claude` is the program, or the words that start it (the selftest's fake runs through Python, so it
    works on Windows too, where a `#!/bin/sh` file cannot be started)."""
    pre = [claude] if isinstance(claude, str) else list(claude)
    if not ({"-p", "--print"} & set(args)) or FLAG in args:
        return [*pre, *args]
    helped = subprocess.run([*pre, "--help"], capture_output=True, text=True).stdout
    return [*pre, *args, FLAG] if FLAG in helped else [*pre, *args]


def selftest() -> int:
    tmp, bad = Path(tempfile.mkdtemp()), []
    fake = tmp / "claude.py"
    claude = [sys.executable, "-S", "-B", str(fake)]

    def fake_lists(lists: bool, always: bool = False) -> None:
        says = f"print('  {FLAG}')"
        fake.write_text("import sys\n" + (says if always else
                        f"if sys.argv[1:] == ['--help']:\n    {says if lists else 'pass'}\n"), encoding="utf-8")

    for lists in (True, False):
        fake_lists(lists)
        got = command(["-p", "hi"], claude)
        bad += [f"flag {'missing' if lists else 'added though the flag is gone'}: {got}"] * ((FLAG in got) != lists)
    fake_lists(True, always=True)
    bad += ["a call without -p was changed"] * (FLAG in command(["--resume", "x"], claude))
    bad += ["the flag was added twice"] * (command(["-p", FLAG], claude).count(FLAG) != 1)
    bad += ["`claude` given as one string was not taken as the program"] * (command(["x"], "claude")[:2] != ["claude", "x"])
    print("\n".join("  " + b for b in bad))
    print("CACHE HEADLESS FAILED" if bad else "CACHE HEADLESS OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    found = shutil.which("claude")
    if not found:
        sys.exit("REFUSED: no `claude` on PATH")
    # one run nobody pauses: a 5-minute cache write bills 1.25x input, a 1-hour one 2x (ticket 25); a set value wins
    sys.exit(subprocess.run(command(sys.argv[1:], found), env={**os.environ, "CLAUDE_CODE_PROMPT_CACHE_TTL": os.environ.get("CLAUDE_CODE_PROMPT_CACHE_TTL") or "5m"}).returncode)
