"""Does anything a session is told at its start change from one start to the next? Installed by cache.lint as
.claude/hooks/cache_lint.py. Standard library only. It runs the workspace's own hooks and no model.

    python cache_lint.py [<repo>] [--wait SECONDS] [--runs N]     # exit 1 when a start hook's text moved

The prompt cache is a strict prefix: what a SessionStart hook prints sits near the front of every request, so one
byte that differs between two sessions (a time, a counter, a session id, a list in a new order) means the second
session cannot read what the first one cached after that point.

What it does. Every `command` hook under SessionStart in <repo>/.claude/settings.json is run through the shell,
as Claude Code runs it, each time as a different session: once to settle, then --runs times (3 unless given),
--wait seconds apart (2 unless given). What the settled runs print on stdout is compared byte for byte. A hook
whose text moved is a fault (exit 1), and the first line that differs is shown from both runs. A group with a
matcher (startup, resume, clear, compact) is run as the first of those sources its matcher allows.
The hooks really run: what they write (a rebuilt graph) is written.

What is a note, not a fault:
- a hook that did not run to exit 0 in every run (a program that is not on this machine, a path of another
  machine): it is NOT JUDGED, and the last line counts it apart. Its text may move; this lint cannot say.
- a hook whose first, settling run differed from the rest (a graph rebuilt after an edit, a card reworded): one
  session pays one cache write after such a change. Real, and not a prefix that moves at every start.
- text that looks like a clock time or a date (12:30, 2026-11-24) and stood still: a date moves once a day, and a
  time to the minute would have needed `--wait 61` to be caught moving. A date in words is not noticed.

What it cannot see: hooks that are not commands (they are counted, not run); settings files other than
<repo>/.claude/settings.json (the user's own, a plugin's); a hook's stderr, which Claude Code does not put in
the context; text that moves only for a source it was not run as; a list that comes out in a new order only now
and then (--runs 3 compares three starts; an order that changes one start in ten will mostly pass).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

CLOCK = re.compile(r"\b\d{1,2}:\d{2}(:\d{2})?\b|\b\d{4}-\d{2}-\d{2}\b")
EVENT = "SessionStart"
SOURCES = ("startup", "resume", "clear", "compact")


def start_hooks(repo: Path) -> tuple[list[tuple[str, str]], int]:
    """([(command, the source to run it as), ...], how many hooks are not commands)."""
    wired = repo / ".claude" / "settings.json"
    settings = json.loads(wired.read_text(encoding="utf-8-sig")) if wired.is_file() else {}
    groups = ((settings or {}).get("hooks") or {}).get(EVENT) or []
    commands, other = [], 0
    for group in groups if isinstance(groups, list) else []:
        if not isinstance(group, dict):
            continue
        matcher = group.get("matcher") or ""
        source = next((s for s in SOURCES if not matcher or matcher == "*" or re.fullmatch(matcher, s)), None)
        for hook in group.get("hooks") or []:
            if isinstance(hook, dict) and hook.get("type", "command") == "command" and hook.get("command") and source:
                commands.append((hook["command"], source))
            else:
                other += 1
    return commands, other


def said(repo: Path, command: str, source: str, session: str, transcript: Path) -> tuple[int, str]:
    payload = json.dumps({"hook_event_name": EVENT, "session_id": session, "cwd": str(repo), "source": source,
                          "transcript_path": str(transcript)})
    text = command.replace("${CLAUDE_PROJECT_DIR}", repo.as_posix()).replace("$CLAUDE_PROJECT_DIR", repo.as_posix())
    try:
        done = subprocess.run(text, shell=True, input=payload, capture_output=True, text=True, cwd=repo, timeout=900,
                              env=dict(os.environ, CLAUDE_PROJECT_DIR=repo.as_posix()), encoding="utf-8", errors="replace")
    except (OSError, subprocess.TimeoutExpired) as error:
        return -1, type(error).__name__
    return done.returncode, done.stdout


def lint(repo: Path, wait: float = 2.0, runs: int = 3) -> dict:
    """{"faults": [...], "notes": [...], "judged": n, "not_judged": n, "not_commands": n} for the workspace's start hooks."""
    repo = Path(repo).resolve()
    commands, other = start_hooks(repo)
    out = {"faults": [], "notes": [], "judged": 0, "not_judged": 0, "not_commands": other}
    with tempfile.TemporaryDirectory(prefix="cache-lint-") as tmp:
        transcript = Path(tmp) / "transcript.jsonl"
        transcript.write_text("", encoding="utf-8")
        rounds = []
        for number in range(max(2, runs) + 1):                # round 0 lets the hooks settle; the rest are compared
            if number > 1:
                time.sleep(wait)
            rounds.append([said(repo, command, source, f"cache-lint-session-{number}", transcript) for command, source in commands])
    names = [next((Path(word).name for word in re.split(r"[\s\"']+", command) if word.endswith(".py")), command[:60]) for command, _s in commands]
    for index, (name, (command, source)) in enumerate(zip(names, commands)):
        label = f"{name} (hook {index + 1}" + (f", as {source})" if source != "startup" else ")")
        settle, *compared = [one[index] for one in rounds]
        codes = sorted({code for code, _text in [settle, *compared]})
        if codes != [0]:
            out["not_judged"] += 1
            out["notes"].append(f"{label}: NOT JUDGED, it exited {', '.join(map(str, codes))}: {command[:100]}")
            continue
        out["judged"] += 1
        first = compared[0][1]
        moved = next((text for _code, text in compared[1:] if text != first), None)
        if moved is not None:
            a, b = first.splitlines(), moved.splitlines()
            at = next((n for n, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
            out["faults"].append(f"{label}: its text moved between starts {wait:g} s apart, first at line {at + 1}:\n"
                                 f"    one start    : {(a[at] if at < len(a) else '(no such line)')[:160]}\n"
                                 f"    another start: {(b[at] if at < len(b) else '(no such line)')[:160]}")
            continue
        if settle[1] != first:
            out["notes"].append(f"{label}: its first run differed from the {len(compared)} after it: one cache write after a change of state")
        stamp = CLOCK.search(first)
        if stamp:
            out["notes"].append(f"{label}: prints `{stamp.group(0)}`, which looks like a time or a date and stood still for {wait:g} s")
    return out


def main(argv: list) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="does a session's start text change from one start to the next?")
    ap.add_argument("repo", nargs="?", type=Path, default=Path(os.environ.get("CLAUDE_PROJECT_DIR") or "."))
    ap.add_argument("--wait", type=float, default=2.0, help="seconds between the compared runs (61 catches a time to the minute)")
    ap.add_argument("--runs", type=int, default=3, help="how many settled starts are compared (at least 2)")
    a = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    if not a.repo.is_dir():
        print(f"REFUSED: {a.repo} is not a folder")
        return 2
    found = lint(a.repo, a.wait, a.runs)
    for line in found["faults"] + ["note: " + note for note in found["notes"]]:
        print(line)
    print(f"cache lint: {found['judged']} start hooks judged, {len(found['faults'])} moved; {found['not_judged']} not judged (did not exit 0); "
          f"{found['not_commands']} not commands, not run")
    return 1 if found["faults"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
