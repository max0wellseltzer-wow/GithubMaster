"""trim.search: Replaces a search repeated with a byte-identical result with one line.

    PostToolUse (Grep|Glob|Bash|PowerShell) hook:  python -S -B .claude/hooks/trim_search.py --hook    the repeat becomes one line
    SessionStart (compact|clear) hook:             same command                                         forgets the searches
    python trim_search.py --selftest

Why: card 034, from ticket 16 item 21: the same grep, glob or find asked twice in one context pays its result twice.
A search is a Grep or Glob call, or a shell command that starts (after an optional `cd x &&`) with grep, egrep, fgrep,
rg, ag, ack, fd, find, ls, git grep, Select-String or Get-ChildItem. Its key is the tool and the exact query; its
result is hashed whole (SHA-256 of the stdout; of the JSON of the response for Grep and Glob). Only when the key was
seen before in this session AND the hash is the same, byte for byte, is the result replaced by one line; a result
that changed (a file edited between) is passed whole and becomes the new record. Results under 160 bytes pass (a
line is not shorter). Bash and PowerShell results replace stdout and keep stderr. Not seen, stated: Grep and Glob
get `updatedToolOutput` as one string; the hooks page says it works for built-in tools but it has not been seen acting
on them in a live session (trim.pointer says the same of PowerShell). Compaction and /clear forget at SessionStart.
A Grep result of over 40 lines that is not a repeat keeps its first 20 lines and gives every later match as path:line
only (the text of those matches is dropped; ask for it by name). Carries this path:line tail from index.lookup (folded
2026-12-18); same cost, one hook run a tool call.
State: .git/ghm-search.json, never tracked, per session id. Cost every session: one hook run a tool call. Measured:
not measured; it dies if kept transcripts show fewer than one repeat in ten searches. Standard library only.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE, MIN, KEEP = "ghm-search.json", 160, 400
TAIL_LIMIT, TAIL_FULL = 40, 20
WHERE = re.compile(r"^([^:\s]+):(\d+)[:-]")


def grep_text(resp) -> str:
    if isinstance(resp, str):
        return resp
    if isinstance(resp, dict):
        for key in ("stdout", "content", "text", "output"):
            if isinstance(resp.get(key), str):
                return resp[key]
    return ""


def tail_trim(ev: dict) -> dict | None:
    """From index.lookup: a Grep result of over 40 lines keeps 20 lines, the rest as path:line."""
    lines = grep_text(ev.get("tool_response")).splitlines()
    if ev.get("tool_name") != "Grep" or len(lines) <= TAIL_LIMIT:
        return None
    rest = [f"{m.group(1)}:{m.group(2)}" if (m := WHERE.match(x)) else x for x in lines[TAIL_FULL:]]
    body = "\n".join(lines[:TAIL_FULL] + [f"[search] {len(rest)} more matches as path:line:"] + rest)
    resp = ev["tool_response"]
    if isinstance(resp, dict) and isinstance(resp.get("stdout"), str):
        return kit.replace(resp, body)
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedToolOutput": body}}
SEARCH = re.compile(r"^\s*(?:cd\s+\S+\s*&&\s*)?(?:git\s+grep|grep|egrep|fgrep|rg|ag|ack|fd|find|ls|Select-String|Get-ChildItem)\b")


def asked(ev: dict) -> tuple:
    """(query key, result text) of a search, else (None, None)."""
    tool, resp = ev.get("tool_name"), ev.get("tool_response")
    if tool in ("Grep", "Glob") and resp is not None:
        return tool + json.dumps(ev.get("tool_input"), sort_keys=True), json.dumps(resp, sort_keys=True)
    out = resp.get("stdout") if isinstance(resp, dict) else None
    if tool in ("Bash", "PowerShell") and isinstance(out, str) and SEARCH.match(kit.command(ev)):
        return "sh " + kit.command(ev).strip(), out
    return None, None


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    if ev.get("hook_event_name") == "SessionStart":
        kit.save(top, STATE, {})
        return None
    key, result = asked(ev)
    if key is not None and ev.get("tool_name") == "Grep":
        tail = tail_trim(ev)
        if tail is not None:
            sha0, st = hashlib.sha256(result.encode("utf-8")).hexdigest(), kit.load(top, STATE)
            if st.get("session") == ev.get("session_id") and st["seen"].get(key) == sha0:
                tail = None
    else:
        tail = None
    if key is None or len(result.encode("utf-8")) < MIN:
        return None
    sha, state = hashlib.sha256(result.encode("utf-8")).hexdigest(), kit.load(top, STATE)
    if state.get("session") != ev.get("session_id"):
        state = {"session": ev.get("session_id"), "seen": {}}
    same = state["seen"].get(key) == sha
    state["seen"].pop(key, None)
    state["seen"][key] = sha
    state["seen"] = dict(list(state["seen"].items())[-KEEP:])
    kit.save(top, STATE, state)
    if not same:
        return tail
    line = "[search] same query, byte-identical result as above; it is unchanged. Change the query to see more."
    resp = ev["tool_response"]
    if isinstance(resp, dict) and isinstance(resp.get("stdout"), str):
        return kit.replace(resp, line)
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedToolOutput": line}}


def selftest() -> int:
    top = kit.sandbox()
    big = "\n".join(f"src/file{n}.py:{n}: match here" for n in range(20))
    sh = lambda cmd, out, sid="s1": {"hook_event_name": "PostToolUse", "tool_name": "Bash", "cwd": str(top), "session_id": sid,  # noqa: E731
                                     "tool_input": {"command": cmd}, "tool_response": {"stdout": out, "stderr": "e"}}
    grep = lambda pat, files: {"hook_event_name": "PostToolUse", "tool_name": "Grep", "cwd": str(top), "session_id": "s1",  # noqa: E731
                               "tool_input": {"pattern": pat}, "tool_response": {"filenames": files, "numFiles": len(files)}}
    bad = ["first search was touched"] * (reply(sh("grep -rn match src", big)) is not None)
    got = reply(sh("grep -rn match src", big))
    bad += ["repeat not one line"] * (not got or "[search]" not in got["hookSpecificOutput"]["updatedToolOutput"]["stdout"])
    bad += ["stderr lost"] * (not got or got["hookSpecificOutput"]["updatedToolOutput"]["stderr"] != "e")
    bad += ["a changed result was collapsed"] * (reply(sh("grep -rn match src", big + "\nsrc/new.py:1: match here")) is not None)
    bad += ["another query was collapsed"] * (reply(sh("grep -rn other src", big)) is not None)
    reply(sh("cat big.txt", big))
    bad += ["a non-search command was collapsed"] * (reply(sh("cat big.txt", big)) is not None)
    names = [f"src/long/path/to/module_{n}.py" for n in range(12)]
    reply(grep("FIXME", names))
    got = reply(grep("FIXME", names))
    bad += ["repeat Grep not one line"] * (not got or "[search]" not in got["hookSpecificOutput"]["updatedToolOutput"])
    many = [f"src/m{n}.py:{n}:match text {n}" for n in range(60)]
    got = reply({**grep("TAILQ", names), "tool_response": {"stdout": "\n".join(many)}})
    out = got["hookSpecificOutput"]["updatedToolOutput"]["stdout"] if got else ""
    bad += ["long Grep tail was not path:line"] * ("src/m59.py:59" not in out or "match text 59" in out or "match text 5\n" not in out + "\n")
    reply(sh("ls", "a\nb\n"))
    bad += ["a short result was collapsed"] * (reply(sh("ls", "a\nb\n")) is not None)
    bad += ["another session was collapsed"] * (reply(sh("grep -rn match src", big, "s2")) is not None)
    reply({"hook_event_name": "SessionStart", "cwd": str(top), "session_id": "s1", "source": "clear"})
    bad += ["clear did not forget"] * (reply(sh("grep -rn other src", big)) is not None)
    return kit.report("TRIM SEARCH", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
