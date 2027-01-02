"""A Glob or Grep asked again, with the same answer, in the same context, costs a line, not the list.

    PostToolUse hook for Glob and Grep, and SessionStart / PreCompact:  python -S -B .claude/hooks/read_search.py
    python read_search.py --selftest

A session that searches, reads, then searches again "to be sure" is given the same file list or the same matching
lines a second time, and every byte that enters the context is written to the prompt cache and read back on all later
turns. This hook keeps, per session and helper, the hash of what each search returned for one exact ask (the tool and
all its parameters). When the same ask returns the same answer (its time aside), the session is given one line:
nothing changed since that search. A different answer, another pattern, path or mode, and an answer under MIN bytes
pass untouched. A compaction or a /clear removes the earlier copy, so SessionStart (compact, clear) and PreCompact
forget. The line says how to get the list anyway: ask again with another `head_limit`.
nearest: trim.same (shell commands, so `rg` and `find`); delta: the Glob and Grep tools,
which it does not see. The line goes where the tool puts its answer (`filenames` and `content`); how Claude Code renders a
Glob or Grep answer a hook changed has not been seen in a live session.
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
HOME = Path(tempfile.gettempdir()) / "ghm-read-search"


def reply(told: dict, home: Path = HOME) -> dict | None:
    event, tool, out = told.get("hook_event_name"), told.get("tool_name"), told.get("tool_response")
    state = home / (re.sub(r"[^A-Za-z0-9_-]", "", str(told.get("session_id") or ""))[:80] or "none")
    if event == "PreCompact" or (event == "SessionStart" and told.get("source") in ("compact", "clear")):
        state.unlink(missing_ok=True)
        return None
    if event != "PostToolUse" or tool not in ("Glob", "Grep") or not isinstance(out, dict):
        return None
    answer = json.dumps({k: v for k, v in out.items() if k not in ("durationMs",)}, sort_keys=True)
    if len(answer.encode("utf-8", "replace")) < MIN:
        return None
    key = json.dumps([str(told.get("agent_id") or ""), tool, told.get("tool_input") or {}], sort_keys=True)
    digest = hashlib.sha256(answer.encode("utf-8", "replace")).hexdigest()[:20]
    try:
        seen = json.loads(state.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        seen = {}
    count = seen["count"] = seen.get("count", 0) + 1
    was = seen.setdefault("asks", {}).get(key)
    seen["asks"][key] = [digest, count]
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text(json.dumps(seen), encoding="utf-8")
    if not was or was[0] != digest:
        return None
    ago = count - was[1]
    if isinstance(out.get("content"), str):                  # a Grep that shows lines: its numFiles is 0 whatever it found
        found = f"{len(out['content'].splitlines())} lines"
    else:
        found = f"{out.get('numFiles', len(out.get('filenames') or []))} files"
    same = ("nothing changed" if isinstance(out.get("content"), str) else
            "the same files; what is inside them may have changed since")      # a list of names says nothing of their text
    note = (f"[reads.search: this {tool} gave exactly this answer ({found}) {ago} search{'es' if ago > 1 else ''} "
            f"ago in this context: {same}. Use that copy. If it is not in your context, ask again with another "
            f"head_limit.]")
    changed = {**out, "filenames": [note]} if "filenames" in out else dict(out)
    if isinstance(out.get("content"), str):
        changed["content"] = note
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedToolOutput": changed}}


def selftest() -> int:
    bad, home = [], Path(tempfile.mkdtemp())
    names = [f"src/module_{n}/file_{n}.py" for n in range(40)]
    def ask(tool="Glob", pattern="**/*.py", files=names, session="s1", agent=""):
        out = ({"filenames": files, "numFiles": len(files), "durationMs": 7} if tool == "Glob" else
               {"mode": "content", "content": "\n".join(files), "numLines": len(files), "filenames": []})
        return reply({"hook_event_name": "PostToolUse", "session_id": session, "agent_id": agent, "tool_name": tool,
                      "tool_input": {"pattern": pattern}, "tool_response": out}, home)
    bad += ["a first search was changed"] * (ask() is not None)
    bad += ["the same search, same answer, passed whole"] * (ask() is None)
    bad += ["a new file in the answer was called unchanged"] * (ask(files=names + ["new.py"]) is not None)
    bad += ["another pattern was answered"] * (ask(pattern="*.md") is not None)
    bad += ["a helper was given the lead's copy"] * (ask(agent="h1") is not None)
    bad += ["another session was given this one's copy"] * (ask(session="s2") is not None)
    bad += ["a short answer was replaced"] * (ask(files=["a.py"]) is not None or ask(files=["a.py"]) is not None)
    ask("Grep", "def reply")
    grep = ask("Grep", "def reply")
    bad += ["a repeated Grep passed whole"] * (grep is None or "reads.search" not in grep["hookSpecificOutput"]["updatedToolOutput"]["content"])
    bad += ["a Grep that shows lines was called '0 files'"] * ("0 files" in json.dumps(grep) or "40 lines" not in json.dumps(grep))
    bad += ["a repeated file list was said to mean nothing changed"] * ("nothing changed" in json.dumps(ask(pattern="*.md") or ask(pattern="*.md")))
    reply({"hook_event_name": "SessionStart", "session_id": "s1", "source": "compact"}, home)
    bad += ["after a compaction the first copy was still assumed"] * (ask() is not None)
    reply({"hook_event_name": "PreCompact", "session_id": "s1"}, home)
    bad += ["PreCompact did not forget"] * (ask() is not None)
    bad += ["another tool was answered"] * (reply({"hook_event_name": "PostToolUse", "session_id": "s1", "tool_name": "Read",
                                                    "tool_response": {"filenames": names}}, home) is not None)
    for item in bad:
        print("  " + item)
    print("READS SEARCH FAILED" if bad else "READS SEARCH OK")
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
    except Exception:                                        # whatever went wrong, the session keeps the real answer
        pass
    sys.exit(0)
