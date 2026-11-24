"""Does anything a session is told at its start change from one start to the next? Installed by cache.lint as
.claude/hooks/cache_lint.py. Standard library only. It runs the workspace's own hooks and no model.

    python cache_lint.py [<repo>] [--wait SECONDS]      # exit 1 when a start hook's text moved

The prompt cache is a strict prefix: what a SessionStart hook prints sits near the front of every request, so one
byte that differs between two sessions (a time, a counter, a session id, a list in a new order) means the second
session cannot read what the first one cached after that point. This runs every SessionStart hook in
<repo>/.claude/settings.json three times, as three different sessions: once to let a hook that changes state
once settle (on GithubMaster itself the first run after a code edit rebuilt the graph and reworded a card, and
the next runs stood still), then twice --wait seconds apart (2 unless given), and compares what those two
printed, byte for byte. The hooks really run: what they write (a rebuilt graph) is written. A hook whose text moved is a fault, and the first line that differs
is shown from both runs.

What two runs seconds apart cannot show is listed as a note, not a fault: text that looks like a clock time or a
date and stood still. A date breaks the cache once a day; a time to the minute would have needed `--wait 61` to
be caught moving. A note does not fail the check: a version number can look like a date.
A hook that exits non-zero is reported and compared all the same.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

CLOCK = re.compile(r"\b\d{1,2}:\d{2}(:\d{2})?\b|\b\d{4}-\d{2}-\d{2}\b")
EVENT = "SessionStart"


def start_hooks(repo: Path) -> list[str]:
    wired = repo / ".claude" / "settings.json"
    settings = json.loads(wired.read_text(encoding="utf-8-sig")) if wired.is_file() else {}
    return [hook["command"] for group in settings.get("hooks", {}).get(EVENT, []) for hook in group.get("hooks", [])
            if hook.get("type", "command") == "command" and hook.get("command")]


def said(repo: Path, command: str, session: str) -> tuple[int, str]:
    payload = json.dumps({"hook_event_name": EVENT, "session_id": session, "cwd": repo.as_posix(), "source": "startup"})
    words = shlex.split(command.replace("$CLAUDE_PROJECT_DIR", repo.as_posix()))
    try:
        done = subprocess.run(words, input=payload, capture_output=True, text=True, cwd=repo, timeout=900,
                              env=dict(os.environ, CLAUDE_PROJECT_DIR=repo.as_posix()), encoding="utf-8", errors="replace")
    except (OSError, subprocess.TimeoutExpired) as error:
        return 1, type(error).__name__
    return done.returncode, done.stdout


def lint(repo: Path, wait: float = 2.0) -> tuple[list[str], list[str]]:
    """(faults, notes) for the workspace's SessionStart hooks."""
    repo, faults, notes = Path(repo).resolve(), [], []
    commands = start_hooks(repo)
    for command in commands:                 # a start that changes state once (a graph rebuilt after an edit) is not a
        said(repo, command, "cache-lint-warm-up")     # moving prefix: the hooks settle first, then two runs are compared
    first = [said(repo, command, "cache-lint-first-session") for command in commands]
    if commands:
        time.sleep(wait)
    for command, (code, one) in zip(commands, first):
        again_code, two = said(repo, command, "cache-lint-second-session")
        name = next((Path(word).name for word in shlex.split(command) if word.endswith(".py")), command[:60])
        notes += [f"{name}: exit {code}, then exit {again_code}"] * bool(code or again_code)
        if one != two:
            a, b = one.splitlines(), two.splitlines()
            at = next((n for n, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
            faults.append(f"{name}: its text moved between two starts {wait:g} s apart, first at line {at + 1}:\n"
                          f"    first : {(a[at] if at < len(a) else '(no such line)')[:160]}\n"
                          f"    second: {(b[at] if at < len(b) else '(no such line)')[:160]}")
        else:
            stamp = CLOCK.search(one)
            if stamp:
                notes.append(f"{name}: prints `{stamp.group(0)}`, which looks like a time or a date and stood still for {wait:g} s")
    return faults, notes


def main(argv: list) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="does a session's start text change from one start to the next?")
    ap.add_argument("repo", nargs="?", type=Path, default=Path(os.environ.get("CLAUDE_PROJECT_DIR") or "."))
    ap.add_argument("--wait", type=float, default=2.0, help="seconds between the two runs (61 catches a time to the minute)")
    a = ap.parse_args(argv)
    count = len(start_hooks(a.repo.resolve()))
    faults, notes = lint(a.repo, a.wait)
    for line in faults + ["note: " + note for note in notes]:
        print(line)
    print(f"cache lint: {count} start hooks, {len(faults)} moved, {len(notes)} notes")
    return 1 if faults else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
