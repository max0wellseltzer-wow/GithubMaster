"""Only the news: a shell output whose lines are almost all already in the context reaches it as its new lines.

    PostToolUse hook for Bash and PowerShell, and SessionStart / PreCompact:  python -S -B .claude/hooks/trim_novel.py
    python trim_novel.py --selftest

What a reader learns from a text is what it did not already hold (Shannon: the information in a message is its
surprise). A session's tool outputs repeat each other: the same log tail with three new lines, a `git status` with
one file more, a test run with one failure moved, the same grep through a slightly different pipe. Each repeat is
read whole and paid for on every later turn. This hook keeps, per session and helper, the hash of every line of
shell output the context was given (stripped, empty lines aside). When a new output of at least MIN bytes has at
least SEEN of its lines already given, the session gets only the lines it has not seen, in order, under one line
that says how many of how many were left out. A line seen once counts as seen; its hash, never the line, is kept.
Below SEEN, or under MIN, or with ` # all` at the command's end, the output passes whole; so does an image or an
interrupted command. A compaction or a /clear takes the earlier lines out of the context, so SessionStart (compact,
clear) and PreCompact forget. nearest: trim.same (the same command, the same whole output) and index.bloom (counts
the lines seen twice, cuts nothing); delta: here any command, and the cut is line by line, with exact hashes, so a
new line is never taken for an old one. trim.diff does it for the Read tool. Cost every session: no tokens unless it
acts, and then fewer. State: one JSON per session in the system temp folder, at most CAP hashes. Standard library only.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path

MIN = 800                                                  # bytes: a short output is cheaper than the note
SEEN = 0.7                                                 # share of the lines already given, to cut
CAP = 60_000                                               # hashes kept per context; the oldest go first
HOME = Path(tempfile.gettempdir()) / "ghm-trim-novel"


def mark(line: str) -> str:
    return hashlib.sha256(line.strip().encode("utf-8", "replace")).hexdigest()[:12]


def reply(told: dict, home: Path = HOME) -> dict | None:
    event, out = told.get("hook_event_name"), told.get("tool_response")
    state = home / (re.sub(r"[^A-Za-z0-9_-]", "", str(told.get("session_id") or ""))[:80] or "none")
    if event == "PreCompact" or (event == "SessionStart" and told.get("source") in ("compact", "clear")):
        for path in home.glob(state.name + "*"):
            path.unlink(missing_ok=True)
        return None
    command = str((told.get("tool_input") or {}).get("command") or "")
    if (event != "PostToolUse" or told.get("tool_name") not in ("Bash", "PowerShell") or not isinstance(out, dict)
            or not isinstance(out.get("stdout"), str) or out.get("isImage") or out.get("interrupted")):
        return None
    state = state.with_name(state.name + "-" + re.sub(r"[^A-Za-z0-9_-]", "", str(told.get("agent_id") or "lead"))[:40])
    try:
        seen = json.loads(state.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        seen = []
    known = set(seen)
    text = out["stdout"]
    lines = text.splitlines()
    full = [line for line in lines if line.strip()]
    marks = [mark(line) for line in full]
    old = sum(m in known for m in marks)
    seen += [m for m in dict.fromkeys(marks) if m not in known]
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text(json.dumps(seen[-CAP:]), encoding="utf-8")
    size = len(text.encode("utf-8", "replace"))
    if command.rstrip().endswith("# all") or size < MIN or not full or old < SEEN * len(full):
        return None
    new = [line for line in lines if line.strip() and mark(line) not in known]
    note = (f"[trim.novel: {old} of these {len(full)} lines were already in earlier outputs in this context and are left "
            f"out; the {len(new)} new ones follow, in order. The whole output: the same command with ` # all` at its end.]")
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                   "updatedToolOutput": {**out, "stdout": "\n".join([note, *new])}}}


def selftest() -> int:
    bad, home = [], Path(tempfile.mkdtemp())
    def run(stdout, command="tail -n 60 app.log", session="s1", agent=""):
        return reply({"hook_event_name": "PostToolUse", "session_id": session, "agent_id": agent, "tool_name": "Bash",
                      "tool_input": {"command": command}, "tool_response": {"stdout": stdout}}, home)
    log = [f"2026-11-28 10:{n:02d} INFO request {n} served in {n * 3} ms" for n in range(60)]
    bad += ["a first output was cut"] * (run("\n".join(log)) is not None)
    later = log[3:] + ["2026-11-28 11:00 ERROR request 61 timed out", "2026-11-28 11:01 INFO request 62 served"]
    cut = run("\n".join(later), "tail -n 59 app.log | cat")
    text = cut and cut["hookSpecificOutput"]["updatedToolOutput"]["stdout"]
    bad += ["an output almost all seen passed whole"] * (not text)
    bad += ["a new line was lost"] * (bool(text) and ("request 61 timed out" not in text or "request 62 served" not in text))
    bad += ["an old line was kept"] * (bool(text) and "request 10 served" in text)
    fresh = [f"line {n} of something else entirely, never seen" for n in range(40)]
    bad += ["an output mostly new was cut"] * (run("\n".join(fresh[:30] + log[:10])) is not None)
    bad += ["' # all' did not pass whole"] * (run("\n".join(log), "tail app.log # all") is not None)
    bad += ["a helper was given the lead's lines"] * (run("\n".join(log), agent="h1") is not None)
    bad += ["another session was given this one's lines"] * (run("\n".join(log), session="s2") is not None)
    reply({"hook_event_name": "SessionStart", "session_id": "s1", "source": "compact"}, home)
    bad += ["after a compaction the lines were still assumed seen"] * (run("\n".join(log)) is not None)
    reply({"hook_event_name": "PreCompact", "session_id": "s1"}, home)
    bad += ["PreCompact did not forget"] * (run("\n".join(log)) is not None)
    for item in bad:
        print("  " + item)
    print("TRIM NOVEL FAILED" if bad else "TRIM NOVEL OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    try:
        event = json.loads(sys.stdin.read() or "{}")
        event = event if isinstance(event, dict) else {}
        answer = reply(event)
        if answer:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(json.dumps(answer))
    except Exception:                                        # whatever went wrong, the session keeps the real output
        pass
    sys.exit(0)
