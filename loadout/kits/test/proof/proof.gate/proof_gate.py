"""proof.gate: an Edit or Write to a ledger file is refused unless a receipt id shows in this turn. Card 116 (rule-edit-gate x ledger.armer).

    PreToolUse (Edit|Write) hook:  python -S -B .claude/hooks/proof_gate.py --hook
    python proof_gate.py --selftest

A ledger file is any file under a folder named ledger/, or config/claims.jsonl, config/tries.jsonl, config/ledger.md.
A receipt id is `rc-` and 6+ hex digits. The turn is the transcript (event's transcript_path) after the last
user prompt, plus the text of the edit itself. An id there: silent. None: the edit is refused with one line
(permissionDecision deny, which the session sees as a block). No readable transcript: silent, since the hook cannot know.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

ID = re.compile(r"\brc-[0-9a-f]{6,}\b")
FILES = {"config/claims.jsonl", "config/tries.jsonl", "config/ledger.md"}


def is_ledger(path: str, top: Path) -> bool:
    try:
        rel = Path(path).resolve().relative_to(top.resolve()).as_posix()
    except (ValueError, OSError):
        rel = Path(path).as_posix()
    return rel in FILES or "ledger" in rel.split("/")[:-1]


def this_turn(transcript: str) -> str | None:
    """The transcript's text after the last real user prompt, or None when it cannot be read."""
    try:
        lines = Path(transcript).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None
    start = 0
    for i, text in enumerate(lines):
        try:
            row = json.loads(text)
            body = (row.get("message") or {}).get("content")
        except (ValueError, AttributeError):
            continue
        if row.get("type") == "user" and (isinstance(body, str) or (
                isinstance(body, list) and body and all(isinstance(b, dict) and b.get("type") != "tool_result" for b in body))):
            start = i + 1
    return "\n".join(lines[start:])


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "PreToolUse" or ev.get("tool_name") not in ("Edit", "Write", "MultiEdit"):
        return None
    ask = ev.get("tool_input") or {}
    if not isinstance(ask, dict) or not is_ledger(str(ask.get("file_path") or ""), kit.root(ev)):
        return None
    turn = this_turn(str(ev.get("transcript_path") or ""))
    if turn is None or ID.search(turn + json.dumps(ask)):
        return None
    return kit.deny("[proof.gate] a ledger file needs a receipt id (rc-<hex>) in this turn: run the check, then edit.")


def selftest() -> int:
    top = kit.sandbox()
    log = top / "turn.jsonl"
    user = json.dumps({"type": "user", "message": {"content": "edit the ledger"}})
    ev = lambda path, **kw: {"hook_event_name": "PreToolUse", "cwd": str(top), "tool_name": "Edit",
                             "transcript_path": str(log), "tool_input": {"file_path": str(top / path), **kw}}
    log.write_text(user + "\n" + json.dumps({"type": "assistant", "message": {"content": "no id here"}}) + "\n")
    bad = []
    bad += ["bare ledger edit passed"] * (reply(ev("config/claims.jsonl")) is None)
    bad += ["bare edit under ledger/ passed"] * (reply(ev("ledger/a.md")) is None)
    bad += ["spoke on a normal file"] * (reply(ev("src/app.py")) is not None)
    bad += ["spoke with no transcript"] * (reply({**ev("config/claims.jsonl"), "transcript_path": ""}) is not None)
    log.write_text(user + "\n" + json.dumps({"type": "assistant", "message": {"content": "ran: rc-3fa9c1d0 ok"}}) + "\n")
    bad += ["blocked an edit that had a receipt"] * (reply(ev("config/claims.jsonl")) is not None)
    log.write_text(log.read_text() + user + "\n")
    bad += ["an old turn's receipt counted"] * (reply(ev("config/claims.jsonl")) is None)
    bad += ["the edit's own id not counted"] * (reply(ev("config/claims.jsonl", new_string="id rc-00ff00aa")) is not None)
    return kit.report("PROOF GATE", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
