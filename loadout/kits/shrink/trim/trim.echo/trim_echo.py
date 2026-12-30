"""A shell output that only echoes back what the session itself just sent reaches it as one line.

    PostToolUse hook for Bash, PowerShell and the file-writing tools, and SessionStart / PreCompact:
        python -S -B .claude/hooks/trim_echo.py
    python trim_echo.py --selftest

An echo costs a session the same bytes twice, and both copies are written to the prompt cache and read back on every
later turn. (1) A command whose output is the command's own text: a heredoc written and then printed
(`cat > f <<EOF ... EOF; cat f`), an `echo` of a long string, a `tee`. When at least SHARE of the output's non-empty
lines are lines of the command itself, one after the other as they stand there (a sorted or a filtered copy is news),
the session is told so in one line, and every line that is not the command's own is printed under it: a script that is
written, printed and run in one command says something new at its end. (2) A file the session just wrote with
the Write tool, printed through the shell unchanged (`cat f`, `type f`): the hook keeps the hash of each Write's
content, per session and helper, and an output with the same text (ends of lines and the last newline aside) is
answered with one line naming the file. A file edited since, another text, an output under MIN bytes, an image, an
interrupted command pass untouched. A compaction or a /clear takes the first copy out of the context, so
SessionStart (compact, clear) and PreCompact forget. The line says how to get the bytes anyway: end the command with
` # all`. nearest: trim.same (the same command printing the same thing twice); delta: here the first copy is the
session's own input, which trim.same never compares with.
State: one small JSON per session in the system temp folder; nothing is written in the repo. Standard library only.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path

MIN = 400                                                  # bytes: under this the line saves nothing
SHARE = 0.9                                                # of the output's lines, found in the command
HOME = Path(tempfile.gettempdir()) / "ghm-trim-echo"


def sha(text: str) -> str:
    return hashlib.sha256(text.replace("\r\n", "\n").rstrip("\n").encode("utf-8", "replace")).hexdigest()[:20]


def reply(told: dict, home: Path = HOME) -> dict | None:
    event, tool, ask = told.get("hook_event_name"), told.get("tool_name"), told.get("tool_input") or {}
    state = home / (re.sub(r"[^A-Za-z0-9_-]", "", str(told.get("session_id") or ""))[:80] or "none")
    if event == "PreCompact" or (event == "SessionStart" and told.get("source") in ("compact", "clear")):
        state.unlink(missing_ok=True)
        return None
    if event != "PostToolUse":
        return None
    try:
        seen = json.loads(state.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        seen = {}
    agent = str(told.get("agent_id") or "")
    if tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        path = str(ask.get("file_path") or ask.get("notebook_path") or "")
        written = seen.setdefault("written", {})
        for key in [k for k, v in written.items() if v == [agent, path]]:
            del written[key]                                 # an edit makes the kept copy wrong
        if tool == "Write" and isinstance(ask.get("content"), str) and len(ask["content"].encode("utf-8", "replace")) >= MIN:
            written[sha(ask["content"])] = [agent, path]
        state.parent.mkdir(parents=True, exist_ok=True)
        state.write_text(json.dumps(seen), encoding="utf-8")
        return None
    out, command = told.get("tool_response"), str(ask.get("command") or "")
    if (tool not in ("Bash", "PowerShell") or not command or command.rstrip().endswith("# all") or not isinstance(out, dict)
            or not isinstance(out.get("stdout"), str) or out.get("isImage") or out.get("interrupted")):
        return None
    text = out["stdout"]
    size = len(text.encode("utf-8", "replace"))
    if size < MIN:
        return None
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    typed = [line.strip() for line in command.splitlines() if line.strip()]
    sent, fresh = set(typed), []
    known = [line for line in lines if line in sent]
    file = (seen.get("written") or {}).get(sha(text))
    if file and file[0] == agent:
        why = f"the content you wrote to {file[1]} with Write in this context, unchanged"
    elif lines and len(known) >= SHARE * len(lines) and any(typed[k:k + len(known)] == known for k in range(len(typed))):
        why = "lines of the command you just sent"
        fresh = [line for line in text.splitlines() if line.strip() and line.strip() not in sent]
    else:
        return None
    news = f"what is new is below ({len(fresh)})" if fresh else "nothing new"
    note = (f"[trim.echo: {len(known)} of these {len(lines)} lines ({size} bytes) are {why}: {news}. " if fresh else
            f"[trim.echo: these {len(lines)} lines ({size} bytes) are {why}: {news}. ")
    note += "If you need them shown, run the command again with ` # all` at its end.]" + "".join("\n" + line for line in fresh)
    stderr = out.get("stderr") or ""
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                   "updatedToolOutput": {**out, "stdout": note, "stderr": stderr}}}


def selftest() -> int:
    bad, home = [], Path(tempfile.mkdtemp())
    def shell(stdout, command, session="s1", agent="", interrupted=False):
        return reply({"hook_event_name": "PostToolUse", "session_id": session, "agent_id": agent, "tool_name": "Bash",
                      "tool_input": {"command": command}, "tool_response": {"stdout": stdout, "interrupted": interrupted}}, home)
    def tool(name, path, content=None, session="s1"):
        ask = {"file_path": path, **({"content": content} if content is not None else {})}
        reply({"hook_event_name": "PostToolUse", "session_id": session, "tool_name": name, "tool_input": ask}, home)
    body = "".join(f"line {n} of the file\n" for n in range(40))
    heredoc = f"cat > a.txt <<'EOF'\n{body}EOF\ncat a.txt"
    bad += ["a heredoc printed back passed whole"] * (shell(body, heredoc) is None)
    bad += ["' # all' did not pass whole"] * (shell(body, heredoc + " # all") is not None)
    bad += ["an output the command did not hold was cut"] * (shell(body, "make") is not None)
    bad += ["a short echo was cut"] * (shell("hi\n", "echo hi") is not None)
    tool("Write", "/r/b.txt", body)
    bad += ["a written file printed back passed whole"] * (shell(body, "cat /r/b.txt") is None)
    bad += ["another session was given this one's write"] * (shell(body, "cat /r/b.txt", session="s2") is not None)
    bad += ["a helper was given the lead's write"] * (shell(body, "cat /r/b.txt", agent="h1") is not None)
    tool("Edit", "/r/b.txt")
    bad += ["a file edited since was still called unchanged"] * (shell(body, "cat /r/b.txt") is not None)
    tool("Write", "/r/c.txt", body)
    reply({"hook_event_name": "SessionStart", "session_id": "s1", "source": "compact"}, home)
    bad += ["after a compaction the write was still assumed in context"] * (shell(body, "cat /r/c.txt") is not None)
    tool("Write", "/r/c.txt", body)
    bad += ["an interrupted command was cut"] * (shell(body, "cat /r/c.txt", interrupted=True) is not None)
    reply({"hook_event_name": "PreCompact", "session_id": "s1"}, home)
    bad += ["PreCompact did not forget"] * (shell(body, "cat /r/c.txt") is not None)
    said = lambda got: got["hookSpecificOutput"]["updatedToolOutput"]["stdout"] if got else ""    # noqa: E731
    mixed = said(shell(body + "ERROR: 3 rows lost in part 7\n", f"cat > a.sh <<'EOF'\n{body}EOF\ncat a.sh; sh a.sh"))
    bad += ["a line the command did not hold was dropped"] * ("ERROR: 3 rows lost in part 7" not in mixed or "line 7 of" in mixed)
    bad += ["an echo with something new in it was called nothing new"] * ("nothing new" in mixed)
    order = "".join(sorted((f"{n * 37 % 100:02} is a line of the list\n" for n in range(40))))
    typed = "".join(f"{n * 37 % 100:02} is a line of the list\n" for n in range(40))
    bad += ["lines printed in another order were called an echo"] * (shell(order, f"cat > l <<'EOF'\n{typed}EOF\nsort l") is not None)
    some = "".join(line for k, line in enumerate(typed.splitlines(True)) if k != 20)
    bad += ["a filtered copy was called an echo"] * (shell(some, f"cat > l <<'EOF'\n{typed}EOF\ngrep -v x l") is not None)
    for item in bad:
        print("  " + item)
    print("TRIM ECHO FAILED" if bad else "TRIM ECHO OK")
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
