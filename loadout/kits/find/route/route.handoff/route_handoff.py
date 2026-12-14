"""route.handoff: before a compaction writes a one-page note of the model and the open helpers; after one, shows it.

    PreCompact hook:               python -S -B .claude/hooks/route_handoff.py --hook
    SessionStart hook (compact):   python -S -B .claude/hooks/route_handoff.py --hook
    python route_handoff.py --selftest

Card 174, bred from model-at-resume-check x subagent-brief-memory (mediant): resume-check names the model; brief-memory
names the files; this child writes both into one note before a compaction. The note is scratch/route/handoff.md in the
git folder, at most 800 bytes: the model (from the last assistant turn), the effort (CLAUDE_CODE_EFFORT_LEVEL if set,
else unknown), the open helpers (Task calls with no result yet: type and id), and the paths each Task brief named. After
a compaction (SessionStart with source compact) it prints the note as context. Silent otherwise, and when there is no
note. Standard library only; never calls a model or the network. Cost every session: two hook runs per compaction; at
most 800 bytes after it; 0 at start. Measured: not measured.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

MAX = 800
PATHS = re.compile(r"[\w./-]+\.[A-Za-z0-9]{1,6}\b")


def handoff_file(top: Path) -> Path:
    return kit.home(top) / "scratch" / "route" / "handoff.md"


def build(rows: list) -> str:
    calls, done, files, model = {}, set(), [], "unknown"
    for row in rows:
        msg = row.get("message") if isinstance(row.get("message"), dict) else {}
        parts = msg.get("content")
        if msg.get("role") == "assistant" and msg.get("model"):
            model = str(msg["model"])
        for part in parts if isinstance(parts, list) else []:
            if not isinstance(part, dict):
                continue
            if part.get("type") == "tool_result":
                done.add(part.get("tool_use_id"))
            if part.get("type") == "tool_use" and part.get("name") == "Task":
                ask = part.get("input") if isinstance(part.get("input"), dict) else {}
                calls[part.get("id")] = str(ask.get("subagent_type") or "agent")
                files += PATHS.findall(str(ask.get("prompt") or ""))
    open_ = [f"{kind} {tid}" for tid, kind in calls.items() if tid not in done]
    lines = [f"model: {model}",
             f"effort: {os.environ.get('CLAUDE_CODE_EFFORT_LEVEL') or 'unknown'}",
             "open helpers: " + ("; ".join(open_) or "none"),
             "files given: " + (", ".join(sorted(set(files))) or "none")]
    return "\n".join(lines).encode("utf-8")[:MAX].decode("utf-8", "ignore") + "\n"


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    if ev.get("hook_event_name") == "PreCompact":
        path = handoff_file(top)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(build(kit.transcript(ev)), encoding="utf-8")
        return None
    if ev.get("hook_event_name") == "SessionStart" and ev.get("source") == "compact":
        path = handoff_file(top)
        if not path.is_file():
            return None
        return kit.context("SessionStart", "[handoff] written before the compaction:\n" + path.read_text(encoding="utf-8")[:MAX])
    return None


def selftest() -> int:
    bad = []
    top = kit.sandbox()
    log = top / "session.jsonl"

    def session(done: bool) -> dict:
        rows = [{"message": {"role": "user", "content": "Read src/a.py."}},
                {"message": {"role": "assistant", "model": "claude-haiku-5-5", "content": [
                    {"type": "tool_use", "id": "t1", "name": "Task",
                     "input": {"subagent_type": "reviewer", "prompt": "Check tools/b.py"}}]}}]
        if done:
            rows.append({"message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t1"}]}})
        log.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
        return {"hook_event_name": "PreCompact", "cwd": str(top), "transcript_path": str(log)}

    reply(session(False))
    note = handoff_file(top).read_text(encoding="utf-8")
    bad += ["the model was not written"] * ("claude-haiku-5-5" not in note)
    bad += ["the open helper was not written"] * ("reviewer t1" not in note)
    bad += ["the file a brief named was not written"] * ("tools/b.py" not in note)
    bad += ["the note is over 800 bytes"] * (len(note.encode("utf-8")) > 800)
    shown = reply({"hook_event_name": "SessionStart", "cwd": str(top), "source": "compact"})
    bad += ["the note was not shown after a compaction"] * (shown is None or "[handoff]" not in shown["hookSpecificOutput"]["additionalContext"])
    bad += ["a startup spoke"] * (reply({"hook_event_name": "SessionStart", "cwd": str(top), "source": "startup"}) is not None)
    reply(session(True))
    bad += ["a finished helper still listed as open"] * ("open helpers: none" not in handoff_file(top).read_text(encoding="utf-8"))
    bare = kit.sandbox()
    bad += ["spoke with no note"] * (reply({"hook_event_name": "SessionStart", "cwd": str(bare), "source": "compact"}) is not None)
    return kit.report("route.handoff", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
