"""route.dupspawn: refuses a helper (Agent, once named Task) whose brief was already sent in this session.

    PreToolUse hook (matcher Agent|Task):  python -S -B .claude/hooks/route_dupspawn.py --hook
    python route_dupspawn.py --selftest

Card 172, bred from route.dispatch x route.cardpatch (mediant): dispatch sends, cardpatch rewrites; this child hashes each
brief and stops the same job going out twice. The key is the SHA-256 of the brief with any [d:<id>] tag, every space and
every newline removed, so a re-stamp or a reflow does not hide a repeat. Keys, with the id each first got (its [d:<id>]
tag, else the first 8 characters of the key), are kept per session in route/seen.json in the git folder. A repeat gets a
PreToolUse deny that names the earlier id. Sending the same brief again is honest work, and let through, when the
transcript shows that the first helper failed or was refused, that the owner has spoken since, or that a file was written
since (run the tests again, review it again). Claude Code's tool is named Agent; until 2026-12-24 this looked for Task
only and never ran, and its keys outlived the session. Silent for any other tool and for a brief sent for the first
time. Standard library only; never calls a model or the network. Cost every session: one hook run per spawn; 0 at
start. Measured: not measured.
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

TAG = re.compile(r"\[d:([0-9a-f]{8})\]")
BOOK, SESSIONS = "route/seen.json", 20
TOOLS = ("Agent", "Task")


def key(brief: str) -> str:
    bare = re.sub(r"\s+", "", TAG.sub("", brief))
    return hashlib.sha256(bare.encode("utf-8", "replace")).hexdigest()


def may_repeat(ev: dict, digest: str) -> bool:
    """The transcript shows a reason to send this brief again: the last helper sent with it failed or never ran, or
    after it the owner spoke or a file was written."""
    sent, again = "", False
    for row in kit.transcript(ev):
        if sent and kit.person_row(row):
            again = True
        msg = row.get("message") if isinstance(row.get("message"), dict) else {}
        body = msg.get("content")
        text = body if isinstance(body, str) else " ".join(str(b.get("text") or "") for b in body or [] if isinstance(b, dict))
        if sent and sent in text and re.search(r"<status>(?:failed|killed|stopped)</status>", text):
            again = True
        for block in body if isinstance(body, list) else []:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_use" and block.get("id") != ev.get("tool_use_id"):
                ask = block.get("input") if isinstance(block.get("input"), dict) else {}
                if block.get("name") in TOOLS and key(str(ask.get("prompt") or "")) == digest:
                    sent, again = str(block.get("id") or ""), False
                elif sent and kit.block_writes(block):
                    again = True
            elif sent and block.get("type") == "tool_result" and block.get("tool_use_id") == sent and block.get("is_error"):
                again = True
    return again


def reply(ev: dict) -> dict | None:
    if ev.get("tool_name") not in TOOLS:
        return None
    top, sid = kit.root(ev), str(ev.get("session_id") or "")
    ask = ev.get("tool_input") if isinstance(ev.get("tool_input"), dict) else {}
    brief = str(ask.get("prompt") or "")
    book = {k: v for k, v in kit.load(top, BOOK, {}).items() if isinstance(v, dict)}
    seen = book.pop(sid, {})
    digest = key(brief)
    if digest in seen and not may_repeat(ev, digest):
        return kit.deny(f"[dupspawn] this brief was already sent this session as {seen[digest]}, and nothing has changed since. "
                        "Use that helper's answer, or say in the brief what should be different.")
    tag = TAG.search(brief)
    seen[digest] = tag.group(1) if tag else digest[:8]
    kit.save(top, BOOK, dict([*book.items(), (sid, seen)][-SESSIONS:]))
    return None


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda tool, **ask: {"hook_event_name": "PreToolUse", "cwd": str(top), "session_id": "s1", "tool_name": tool, "tool_input": ask}
    bad = []
    bad += ["a first-time brief was refused"] * (reply(ev("Task", prompt="Read src/a.py.")) is not None)
    again = reply(ev("Task", prompt="Read  src/a.py.\n"))
    bad += ["a repeat with new spacing was let through"] * (again is None)
    bad += ["the refusal does not deny"] * (again is not None and again["hookSpecificOutput"]["permissionDecision"] != "deny")
    tagged = reply(ev("Task", prompt="Read src/a.py. [d:0a1b2c3d]"))
    bad += ["a repeat with an id tag was let through"] * (tagged is None)
    bad += ["a different brief was refused"] * (reply(ev("Task", prompt="Read src/b.py.")) is not None)
    bad += ["a repeat sent through the tool's new name, Agent, was let through"] * (
        reply(ev("Agent", prompt="Read src/c.py.")) is not None or reply(ev("Agent", prompt="Read src/c.py.")) is None)
    bad += ["a non-Task tool was judged"] * (reply(ev("Bash", command="ls")) is not None)
    bad += ["a repeat by the tool's name of today, Agent, was let through"] * (reply(ev("Agent", prompt="Read src/a.py.")) is None)
    bad += ["another session was refused its first helper"] * (reply({**ev("Agent", prompt="Read src/a.py."), "session_id": "s2"}) is not None)
    said = lambda who, *blocks: {"type": who, "message": {"role": who, "content": list(blocks)}}  # noqa: E731
    sent = said("assistant", {"type": "tool_use", "id": "t1", "name": "Agent", "input": {"prompt": "Read src/a.py."}})
    done = said("user", {"type": "tool_result", "tool_use_id": "t1", "content": "started"})
    talk = top / "talk.jsonl"
    for why, rows, free in (("nothing since", [sent, done], False),
                            ("a read since", [sent, done, said("assistant", {"type": "tool_use", "id": "t2", "name": "Read", "input": {"file_path": "x"}})], False),
                            ("a failed first helper", [sent, said("user", {"type": "tool_result", "tool_use_id": "t1", "is_error": True, "content": "no connection"})], True),
                            ("a failed helper in the background", [sent, done, said("user", {"type": "text", "text": "<task-notification><tool-use-id>t1</tool-use-id><status>failed</status></task-notification>"})], True),
                            ("a file written since", [sent, done, said("assistant", {"type": "tool_use", "id": "t3", "name": "Edit", "input": {"file_path": "x", "old_string": "a", "new_string": "b"}})], True),
                            ("the owner's word since", [sent, done, {"type": "user", "message": {"role": "user", "content": "ask it once more"}}], True)):
        talk.write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
        got = reply({**ev("Agent", prompt="Read src/a.py."), "transcript_path": str(talk), "tool_use_id": "t9"})
        bad += [f"a repeat after {why} was {'refused' if got else 'let through'}"] * ((got is None) != free)
    return kit.report("route.dupspawn", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
