"""compact.young: at a compaction, name the tool outputs never referred to again as droppable.

    PreCompact hook:  python -S -B .claude/hooks/compact_young.py --hook
    python compact_young.py --selftest

Reads the session's transcript (transcript_path). For each tool result of 300+ characters it takes up to 8 marks
(path-like or identifier-like words of 6+ characters from the output), then counts the later assistant messages
and tool calls that repeat any mark. 0 references: named droppable. 2 or more: kept, as a short note. 1: left
alone. Hooks cannot remove anything from a live context: this only words the compaction's instructions.
Silent when there is no transcript or nothing to name.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

MARK = re.compile(r"[\w./-]*[/._-][\w./-]{3,}|[A-Za-z_]\w{5,}")
BIG, MARKS, LISTED = 300, 8, 12


def young_blocks(content) -> list:
    return content if isinstance(content, list) else [{"type": "text", "text": str(content or "")}]


def young_flat(block) -> str:
    inner = block.get("content", "")
    return "".join(b.get("text", "") for b in inner if isinstance(b, dict)) if isinstance(inner, list) else str(inner)


def young_log(path: str) -> tuple[dict, list]:
    """(id -> [name, input text, output text, turn], later talk as [(turn, text)])."""
    calls, talk, turn = {}, [], 0
    try:
        lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return {}, []
    for line in lines:
        try:
            msg = json.loads(line).get("message") or {}
        except (ValueError, AttributeError):
            continue
        turn += 1
        for block in young_blocks(msg.get("content")):
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_use":
                calls[block.get("id")] = [block.get("name", "?"), json.dumps(block.get("input", {}))[:120], "", turn]
                talk.append((turn, json.dumps(block.get("input", {}))))
            elif block.get("type") == "tool_result" and block.get("tool_use_id") in calls:
                calls[block["tool_use_id"]][2] = young_flat(block)
            elif block.get("type") == "text" and msg.get("role") == "assistant":
                talk.append((turn, block.get("text", "")))
    return calls, talk


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "PreCompact" or not ev.get("transcript_path"):
        return None
    calls, talk = young_log(str(ev["transcript_path"]))
    drop, keep = [], []
    for name, inp, out, turn in calls.values():
        if len(out) < BIG:
            continue
        marks = list(dict.fromkeys(MARK.findall(out)))[:MARKS]
        later = sum(1 for t, text in talk if t > turn and any(m in text for m in marks))
        if later == 0:
            drop.append(f"{name} {inp[:70]}")
        elif later >= 2:
            keep.append(f"{name} {inp[:70]} (used {later} times)")
    if not drop and not keep:
        return None
    text = "[compact.young] When compacting:"
    if drop:
        text += "\n Droppable (never referred to again):\n  - " + "\n  - ".join(drop[:LISTED])
    if keep:
        text += "\n Keep as a short note (referred to repeatedly):\n  - " + "\n  - ".join(keep[:LISTED])
    return kit.context("PreCompact", text)


def selftest() -> int:
    top = kit.sandbox()

    def use(i: str, name: str, inp: dict) -> dict:
        return {"message": {"role": "assistant", "content": [{"type": "tool_use", "id": i, "name": name, "input": inp}]}}

    def got(i: str, text: str) -> dict:
        return {"message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": i, "content": text}]}}

    say = lambda t: {"message": {"role": "assistant", "content": [{"type": "text", "text": t}]}}
    log = [use("a", "Read", {"file_path": "src/lonely_file.py"}), got("a", "lonely_marker_alpha " * 30),
           use("b", "Read", {"file_path": "src/busy_file.py"}), got("b", "busy_marker_beta " * 30),
           say("busy_marker_beta matters"), say("again busy_marker_beta"), use("c", "Bash", {"command": "echo hi"}), got("c", "hi")]
    path = top / "t.jsonl"
    path.write_text("\n".join(json.dumps(x) for x in log), encoding="utf-8")
    ev = {"hook_event_name": "PreCompact", "cwd": str(top), "transcript_path": str(path)}
    text = (reply(ev) or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    bad = ["lonely output not named droppable"] * ("lonely_file" not in text.split("Keep")[0])
    bad += ["busy output not kept"] * ("busy_file" not in text.split("Keep")[-1] or "used 2 times" not in text)
    bad += ["short output named"] * ("echo hi" in text)
    bad += ["spoke with no transcript"] * (reply({**ev, "transcript_path": str(top / "none")}) is not None)
    bad += ["spoke on another event"] * (reply({**ev, "hook_event_name": "Stop"}) is not None)
    return kit.report("compact.young", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
