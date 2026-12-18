"""Prints what each configured hook costs: the median milliseconds of 5 runs, and the bytes it prints.

    python -S -B .claude/hooks/nap_timings.py [repo]
    python nap_timings.py --selftest

Why: a hook that is slow or prints a lot is paid on every turn, and nobody measures it (card 279, crossed from
sleep.runner and idle-load-sweeper: two samples a few seconds apart, applied to hooks). It reads
<repo>/.claude/settings.json, runs each hook command 5 times with a small sample JSON on stdin (the event name, the
cwd, no tool call), and prints one line per hook: event, median ms, bytes on stdout, and the command.
The sample is a dry run as far as this file can tell: it is not a tool call, but a hook that writes files will still
write them, so run it on a clean tree. Silent: prints nothing when the settings hold no hook.
Cost every session: 0 at start; on demand. Each run is capped at 20 s, so a hook that hangs is reported as TIMEOUT.
Measured: not measured.
"""

from __future__ import annotations

import json
import os
import statistics
import subprocess
import sys
import time
from pathlib import Path

HERE_KIT = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE_KIT)] + [str(p / "kits") for p in HERE_KIT.parents if p.name == "loadout"][:1]   # hookkit beside it, or loadout/kits
import hookkit as kit  # noqa: E402

RUNS = 5
CAP_SECONDS = 20


def settings_hooks(settings: dict) -> list:
    """(event, command) for each hook command in a settings dict, in file order."""
    out = []
    for event, groups in (settings.get("hooks") or {}).items():
        for group in groups if isinstance(groups, list) else []:
            for hook in group.get("hooks", []) if isinstance(group, dict) else []:
                if isinstance(hook, dict) and hook.get("command"):
                    out.append((event, str(hook["command"])))
    return out


def time_one(command: str, repo: Path, event: str) -> tuple:
    """(milliseconds, stdout bytes) of one run; ms is -1 on a timeout."""
    sample = json.dumps({"hook_event_name": event, "cwd": str(repo), "session_id": "timings"})
    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(repo))
    began = time.perf_counter()
    try:
        done = subprocess.run(command, shell=True, input=sample, capture_output=True, text=True, cwd=str(repo),
                              env=env, timeout=CAP_SECONDS)
    except subprocess.TimeoutExpired:
        return -1.0, 0
    return (time.perf_counter() - began) * 1000, len(done.stdout.encode("utf-8"))


def report(repo: Path) -> list:
    """One printed line per hook command, or [] when there are none."""
    path = repo / ".claude" / "settings.json"
    try:
        settings = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    lines = []
    for event, command in settings_hooks(dict(settings, hooks=kit.wired(repo, settings))):
        runs = [time_one(command, repo, event) for _ in range(RUNS)]
        if runs[0][0] < 0:
            lines.append(f"{event}: TIMEOUT after {CAP_SECONDS} s  {command}")
            continue
        median = statistics.median(ms for ms, _ in runs)
        lines.append(f"{event}: {median:.0f} ms median, {runs[0][1]} bytes out  {command}")
    return lines


def selftest() -> int:
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    (repo / ".claude").mkdir()
    command = f'"{sys.executable}" -c "print(\'hi\')"'            # double quotes: the same in sh and in cmd
    settings = {"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": command}]}]}}
    (repo / ".claude" / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
    before = sorted((p.name, p.stat().st_mtime_ns) for p in repo.rglob("*"))
    lines = report(repo)
    bad += [f"no line for the hook: {lines}"] * (len(lines) != 1 or "SessionStart" not in lines[0])
    bad += [f"bytes out not counted: {lines}"] * (len(lines) == 1 and " 3 bytes out" not in lines[0])
    after = sorted((p.name, p.stat().st_mtime_ns) for p in repo.rglob("*"))
    bad += ["a file changed or appeared during the timing"] * (before != after)
    (repo / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"SessionStart": [{"hooks": [
        {"type": "command", "command": "python -B .claude/hooks/switchboard.py run SessionStart"}]}]}}), encoding="utf-8")
    (repo / ".claude" / "switchboard.json").write_text(json.dumps({"slots": [
        {"event": "SessionStart", "command": command}]}), encoding="utf-8")   # the slot is timed, not the dispatcher
    lines = report(repo)
    bad += [f"switchboard slot not timed: {lines}"] * (len(lines) != 1 or "print" not in lines[0])
    (repo / ".claude" / "switchboard.json").unlink()
    (repo / ".claude" / "settings.json").write_text(json.dumps({"permissions": {}}), encoding="utf-8")
    bad += ["a settings file with no hook printed a line"] * (report(repo) != [])
    for item in bad:
        print("  " + item)
    print("NAP.TIMINGS FAILED" if bad else "NAP.TIMINGS OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    for line in report(Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()):
        print(line)
