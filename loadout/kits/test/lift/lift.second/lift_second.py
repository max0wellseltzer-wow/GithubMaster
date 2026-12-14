"""lift.second: at Stop, write a diff-and-ask packet by code and send the session once to a cheap second reader.

    Stop hook:  python -S -B .claude/hooks/lift_second.py --hook
    python lift_second.py --selftest

Builds the core only: this hook calls no model. When the work tree differs from HEAD by at least GHM_SECOND_LINES
changed lines (10 unset), it writes the packet (the session's first prompt as the ask, and `git diff HEAD`, 12,000
characters at most) to second-read.md in the git folder, and blocks once per session: start one haiku subagent that
reads ONLY that file and answers in at most five lines; fix what it confirms; note its token cost (card 042). The
haiku call itself is the session's, not this script's. Silent: no diff, a small diff, already asked, inside a block.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

CAP = 12000


def first_ask(path: str) -> str:
    """The first plain user message of the transcript, 600 characters at most."""
    try:
        for raw in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
            note = json.loads(raw)
            said = (note.get("message") or {}).get("content") if note.get("type") == "user" else None
            if isinstance(said, str) and said.strip():
                return said.strip()[:600]
    except (OSError, ValueError, AttributeError):
        pass
    return "(the ask was not found in the transcript)"


def reply(ev: dict, env: dict | None = None) -> dict | None:
    env, top = os.environ if env is None else env, kit.root(ev)
    if ev.get("hook_event_name") != "Stop" or ev.get("stop_hook_active"):
        return None
    diff = kit.git(top, "diff", "HEAD")
    try:
        floor = int(env.get("GHM_SECOND_LINES") or 10)
    except ValueError:
        floor = 10
    moved = sum(1 for x in diff.splitlines() if x[:1] in "+-" and x[:3] not in ("+++", "---"))
    done = kit.load(top, "second-read-said.json")
    if not diff or moved < floor or done.get(str(ev.get("session_id", ""))):
        return None
    kit.save(top, "second-read-said.json", {**done, str(ev.get("session_id", "")): True})
    packet = kit.home(top) / "second-read.md"
    packet.write_text(f"# The ask\n{first_ask(str(ev.get('transcript_path') or ''))}\n\n# The diff\n{diff[:CAP]}\n", encoding="utf-8")
    return kit.block(f"lift.second: {moved} changed lines. Before stopping, start ONE haiku subagent that reads only "
                     f"{packet} (the ask and the diff) and returns at most five lines of faults. Fix those you confirm, "
                     "note its token cost, then stop.")


def selftest() -> int:
    top = kit.sandbox()
    ev = {"hook_event_name": "Stop", "cwd": str(top), "session_id": "s"}
    bad = ["spoke with no diff"] * (reply(ev, {}) is not None)
    (top / "a.py").write_text("x = 1\n", encoding="utf-8")
    kit.git(top, "add", "a.py")
    bad += ["spoke on a one-line diff"] * (reply(ev, {}) is not None)
    (top / "a.py").write_text("".join(f"v{i} = {i}\n" for i in range(30)), encoding="utf-8")
    note = top / "t.jsonl"
    note.write_text(json.dumps({"type": "user", "message": {"content": "fix the parser"}}) + "\n", encoding="utf-8")
    got = reply({**ev, "transcript_path": str(note)}, {})
    packet = kit.home(top) / "second-read.md"
    bad += ["a 30-line diff did not block"] * (not got or got.get("decision") != "block" or "haiku" not in got["reason"])
    text = packet.read_text(encoding="utf-8") if packet.is_file() else ""
    bad += ["the packet lacks the ask or the diff"] * ("fix the parser" not in text or "+v29 = 29" not in text)
    bad += ["asked twice in a session"] * (reply(ev, {}) is not None)
    bad += ["asked inside a block"] * (reply({**ev, "session_id": "t", "stop_hook_active": True}, {}) is not None)
    return kit.report("lift.second", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
