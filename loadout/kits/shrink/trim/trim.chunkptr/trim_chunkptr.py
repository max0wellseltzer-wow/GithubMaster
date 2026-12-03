"""trim.chunkptr: Replaces chunks of a tool output already in this context with pointers that get returns exactly.

    PostToolUse hook:                   python -S -B .claude/hooks/trim_chunkptr.py --hook    seen chunks become "[seen above: <id>]" lines
    SessionStart (compact|clear):       same command                                           forgets what was seen
    python .claude/hooks/chunks.py get <id>                                                    the exact bytes of a chunk
    python trim_chunkptr.py --selftest

Builds the core only: shell output (Bash and PowerShell stdout, the shape trim.pointer also acts on). The card asks
for any tool; no other tool's output shape is known to take `updatedToolOutput`, so the rest pass untouched.
Why: card 032, bred from child chumpointer and system 2. An output is cut into content-defined chunks (card 023,
index.chunks: a cut after a line the content chose, so an edit changes its own chunk and not the ones after it). Every
output of 600 bytes or more is stored by chunk under scratch/chunks/ (chunks.put, SHA-256 names). A chunk of 120 bytes
or more whose hash was already in an earlier output of this session is replaced by one line, "[seen above: <12
hex>, N lines]"; the chunk comes back byte for byte with `chunks.py get <12 hex>`. Nothing is replaced unless at least
200 bytes are saved. Not seen, stated: a chunk "above" may since have been cut from the context by another hook
(trim.pointer keeps the head and tail of a long output only); compaction and /clear forget at SessionStart. State:
.git/ghm-chunkptr.json, never tracked, per session id. Cost every session: one hook run a tool call, disk under
scratch/chunks/. Measured: not measured; it dies if cache read tokens on the wide task are not lower.
Standard library; index.chunks' chunks.py and chunk_store.py are copied beside it.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = next((p for p in HERE.parents if p.name == "loadout"), None)
if LOADOUT:
    sys.path.append(str(LOADOUT))
    import settings_merge
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1] + (
    [str(settings_merge.find_piece("index.chunks"))] if LOADOUT else [])
import chunks  # noqa: E402
import hookkit as kit  # noqa: E402

STATE, MIN, SMALL, WORTH, KEEP = "ghm-chunkptr.json", 600, 120, 200, 4000
POINTER = re.compile(rb"\[seen above: ([0-9a-f]{12}), \d+ lines\]\n")


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    if ev.get("hook_event_name") == "SessionStart":
        kit.save(top, STATE, {})
        return None
    resp = ev.get("tool_response")
    out = resp.get("stdout") if isinstance(resp, dict) else None
    if ev.get("tool_name") not in ("Bash", "PowerShell") or not isinstance(out, str) or len(out.encode("utf-8")) < MIN:
        return None
    data, state = out.encode("utf-8"), kit.load(top, STATE)
    if state.get("session") != ev.get("session_id"):
        state = {"session": ev.get("session_id"), "seen": []}
    chunks.put(top / chunks.STORE, data)
    parts, kept, saved = chunks.chunk_store.chunks(data), [], 0
    for part in parts:
        name = chunks.sha(part)
        line = f"[seen above: {name[:12]}, {part.count(10)} lines]\n".encode()
        if name in state["seen"] and len(part) >= SMALL and len(line) < len(part):
            kept.append(line)
            saved += len(part) - len(line)
        else:
            kept.append(part)
    state["seen"] = (state["seen"] + [chunks.sha(p) for p in parts if chunks.sha(p) not in state["seen"]])[-KEEP:]
    kit.save(top, STATE, state)
    return kit.replace(resp, b"".join(kept).decode("utf-8", "replace")) if saved >= WORTH else None


def selftest() -> int:
    top = kit.sandbox()
    one = "".join(f"line {n:03d} " + "x" * 60 + f" {n * 7919 % 1013}\n" for n in range(60))
    two = one + "".join(f"tail {n} " + "y" * 60 + "\n" for n in range(10))
    tool = lambda out, sid="s1", name="Bash": {"hook_event_name": "PostToolUse", "tool_name": name, "cwd": str(top),  # noqa: E731
                                              "session_id": sid, "tool_response": {"stdout": out, "stderr": "e"}}
    bad = ["first output was touched"] * (reply(tool(one)) is not None)
    got = reply(tool(two))
    text = got["hookSpecificOutput"]["updatedToolOutput"]["stdout"] if got else ""
    bad += ["repeat not shortened"] * (len(text) >= len(two) // 2)
    back = POINTER.sub(lambda m: chunks.chunk(top / chunks.STORE, m.group(1).decode()), text.encode("utf-8"))
    bad += ["pointers did not give the exact bytes back"] * (back.decode("utf-8") != two)
    bad += ["stderr lost"] * (not got or got["hookSpecificOutput"]["updatedToolOutput"]["stderr"] != "e")
    bad += ["a short output was touched"] * (reply(tool("short\n")) is not None)
    bad += ["another tool was touched"] * (reply(tool(two, name="Read")) is not None)
    bad += ["a new session was told it had seen it"] * (reply(tool(one, sid="s2")) is not None)
    reply({"hook_event_name": "SessionStart", "cwd": str(top), "session_id": "s1", "source": "compact"})
    bad += ["compaction did not forget"] * (reply(tool(two)) is not None)
    return kit.report("TRIM CHUNKPTR", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
