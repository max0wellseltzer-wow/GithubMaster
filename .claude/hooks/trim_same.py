"""A shell command that prints again exactly what it printed last time: one line instead of the output.

    PostToolUse hook for Bash and PowerShell, and SessionStart / PreCompact:  python -S -B .claude/hooks/trim_same.py
    python trim_same.py --selftest

Content addressing (git's object store, hash consing): a thing is named by the hash of its bytes, so the same bytes
are stored once and a second copy is only a name. A session runs `git status`, a test, a build or `ls` again to see
whether anything changed, and when nothing did it is handed the whole output a second time: written to the prompt
cache once more and read back on every later turn. This hook keeps, per session and per agent, the hash of what each
command last printed (stdout and stderr together). When the same command prints the same bytes, the session gets one
line that says so, with how many commands ago: "nothing changed" is the whole of what the second copy had to say.

The command has already run and is never changed; only what the model sees of its output is (`updatedToolOutput`).
A different output, a different command, an image, an interrupted command and an output under MIN bytes pass
untouched. A compaction or a /clear takes the first copy out of the context, so SessionStart (compact, clear) and
PreCompact forget. The line says how to get the bytes anyway: end the command with ` # again`, which makes it another
command. Seen live on 2026-11-24 (one haiku session): a second `cat` of a 3,091-byte file reached the model as the
line alone. With trim.pointer on the same workspace a long repeated output is answered by both hooks, and
which answer Claude Code keeps is not settled by which hook stands first in the settings: in 8 live sessions
(2026-12-04, haiku, a 6,491-byte `cat` run twice) the line was kept 4 times and the pointer's head and tail 4 times,
3 to 1 for whichever stood first, which 4 runs a side cannot tell from chance. The hooks of one event are run at the
same time, so it is a race. Either answer is true; the dearer one costs about 4 KB where the line costs 300 bytes.
An output Claude Code itself saves to a file (seen at 12.8 KB) reaches the model as its 2 KB preview of the winner.
Carries the age-stamped pointer from trim.agebin (folded 2026-12-18): the line names its age bin (2, 4, 8, 16 commands),
and a repeat 5 or more commands old gets a shorter token. Cost the same.
State: one small JSON per session in the system temp folder; nothing is written in the repo. Standard library only.
Replayed 2026-12-19 (trim_bench.py, 147 transcripts, workshop/research/2026-12-18_burst-control/trim-tournament.md):
saves 0 B over trim.pointer, a hook run per tool call for nothing; switched off here.
"""
from __future__ import annotations

import hashlib
from bisect import bisect_right
import json
import re
import sys
import tempfile
from pathlib import Path

MIN = 400                                                  # bytes: under this the line saves nothing
HOME = Path(tempfile.gettempdir()) / "ghm-trim-same"


def reply(told: dict, home: Path = HOME) -> dict | None:
    event, out = told.get("hook_event_name"), told.get("tool_response")
    state = home / (re.sub(r"[^A-Za-z0-9_-]", "", str(told.get("session_id") or ""))[:80] or "none")
    if event == "PreCompact" or (event == "SessionStart" and told.get("source") in ("compact", "clear")):
        state.unlink(missing_ok=True)                        # the first copies are leaving the context
        return None
    command = str((told.get("tool_input") or {}).get("command") or "")
    if (event != "PostToolUse" or told.get("tool_name") not in ("Bash", "PowerShell") or not command or not isinstance(out, dict)
            or not isinstance(out.get("stdout"), str) or out.get("isImage") or out.get("interrupted")):
        return None
    try:
        seen = json.loads(state.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        seen = {}
    printed = out["stdout"] + "\0" + str(out.get("stderr") or "")
    digest = hashlib.sha256(printed.encode("utf-8", "replace")).hexdigest()[:20]
    count = seen["count"] = seen.get("count", 0) + 1         # shell commands this session, to say how long ago
    key = f"{told.get('agent_id') or ''}|{command}"
    was = (seen.setdefault("last", {})).get(key)
    seen["last"][key] = [digest, count]
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text(json.dumps(seen), encoding="utf-8")
    size = len(printed.encode("utf-8", "replace")) - 1
    if not was or was[0] != digest or size < MIN:
        return None
    ago = count - was[1]
    bin_ = bisect_right((2, 4, 8, 16), ago)                  # age bin, as trim.agebin had it
    if ago >= 5:                                             # an old repeat: one short token
        note = f"[trim.same: same {size} bytes as {ago} shell commands ago, age bin {bin_}; if gone, run with ` # again`]"
        return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedToolOutput": {**out, "stdout": note, "stderr": ""}}}
    note = (f"[trim.same: the same {len(out['stdout'].splitlines())} lines ({size} bytes) this command printed "
            f"{ago} shell command{'s' if ago > 1 else ''} ago in this context: nothing it shows has changed (age bin {bin_}). Use that copy. "
            f"If it is not in your context, run the command with ` # again` at its end.]")
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedToolOutput": {**out, "stdout": note, "stderr": ""}}}


def selftest() -> int:
    bad, home = [], Path(tempfile.mkdtemp())
    def run(stdout, command="git status", session="s1", agent=None, **response):
        told = {"hook_event_name": "PostToolUse", "session_id": session, "tool_name": "Bash", "tool_input": {"command": command},
                "tool_response": {"stdout": stdout, "stderr": "", "interrupted": False, "isImage": False, **response}}
        return reply({**told, "agent_id": agent} if agent else told, home)
    same, other = "modified: a.py\n" * 60, "modified: b.py\n" * 60
    bad += ["a first run was changed"] * (run(same) is not None)
    run("x", "ls"), run("y", "pwd")
    again = run(same)
    new = again["hookSpecificOutput"]["updatedToolOutput"] if again else {}
    bad += ["the same output a second time was passed whole"] * (not again)
    bad += ["the line does not say how long ago, how big, and how to get the bytes"] * (
        "3 shell commands ago" not in new.get("stdout", "") or "60 lines (900 bytes)" not in new.get("stdout", "")
        or "# again" not in new.get("stdout", ""))
    bad += ["the line does not carry the age bin"] * ("age bin 1" not in new.get("stdout", ""))
    bad += ["a third identical run was passed whole"] * (run(same) is None)
    for n in range(6):
        run(str(n), "echo %d" % n)
    old = run(same)
    old = old["hookSpecificOutput"]["updatedToolOutput"]["stdout"] if old else ""
    bad += ["an old repeat (5+ commands) did not get the short age-stamped token"] * (
        not old or len(old) >= len(new.get("stdout", "")) or "age bin 2" not in old or "# again" not in old)
    bad += ["a flag of the response was lost"] * (new.get("interrupted") is not False or new.get("isImage") is not False)
    bad += ["a changed output was replaced"] * (run(other) is not None)
    bad += ["going back to an older output was called unchanged"] * (run(same) is not None)
    bad += ["the same stdout with another stderr was replaced"] * (run(same, stderr="warning: x") is not None)
    bad += ["another command with the same output was replaced"] * (run(same, "git status # again") is not None)
    bad += ["a subagent was given the lead's copy"] * (run(same, agent="sub1") is not None)
    bad += ["another session was given this one's copy"] * (run(same, session="s2") is not None)
    bad += ["a short output was replaced"] * (run("ok\n", "true") is not None or run("ok\n", "true") is not None)
    run(same, "make")
    bad += ["an interrupted command was replaced"] * (run(same, "make", interrupted=True) is not None)
    bad += ["an image was replaced"] * (run(same, "make", isImage=True) is not None)
    run(same, "build")
    reply({"hook_event_name": "SessionStart", "session_id": "s1", "source": "resume"}, home)
    bad += ["a resume forgot the outputs"] * (run(same, "build") is None)
    reply({"hook_event_name": "SessionStart", "session_id": "s1", "source": "compact"}, home)
    bad += ["after a compaction the first copy was still assumed"] * (run(same, "build") is not None)
    reply({"hook_event_name": "PreCompact", "session_id": "s1"}, home)
    bad += ["PreCompact did not forget"] * (run(same, "build") is not None)
    bad += ["another tool was answered"] * (reply({"hook_event_name": "PostToolUse", "session_id": "s1", "tool_name": "Read",
                                                    "tool_input": {"command": "x"}, "tool_response": {"stdout": same}}, home) is not None)
    for item in bad:
        print("  " + item)
    print("TRIM SAME FAILED" if bad else "TRIM SAME OK")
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
