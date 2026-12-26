"""The note a second session starts from: a first session's words put back as a transcript, then GHM's own hooks run on it.

    python -B drill.py note NAME DIR [--kit FOLDER]     what SessionStart gives after a /clear (packet.state, then packet.receipts)

The first sessions ran as helpers whose transcripts are not kept on this machine, so the transcript is made here from
the person's messages (arenas.py), each reply word for word and the files each turn edited (sessions/NAME.json).
The transcript is deleted once the hooks have run, so the note has to stand alone, as on another machine.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import arenas

HERE = Path(__file__).resolve().parent
KIT = HERE.parents[2] / "loadout" / "kits" / "remember" / "packet"


def transcript(name: str, top: Path) -> list[dict]:
    """NAME's turns; NAME-2 is the session that went on from NAME's note and was cleared in its turn."""
    turns, rows = json.loads((HERE / "sessions" / f"{name}.json").read_text(encoding="utf-8")), []
    asked_of = [turn["asked"] for turn in turns] if "asked" in turns[0] else arenas.JOBS[name][2]
    start = datetime.fromtimestamp(int(arenas.git(top, "log", "--max-parents=0", "--format=%ct")) + 1, timezone.utc).isoformat()
    for asked, turn in zip(asked_of, turns, strict=True):
        rows.append({"type": "user", "timestamp": start, "message": {"role": "user", "content": asked}})
        rows += [{"type": "assistant", "message": {"role": "assistant", "content": [
            {"type": "tool_use", "name": "Edit", "input": {"file_path": str(top / path)}}]}} for path in turn["edits"]]
        if turn["reply"]:
            rows.append({"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": turn["reply"]}]}})
    return rows


def note(name: str, top: Path, kit: Path = KIT) -> str:
    out = []
    with tempfile.TemporaryDirectory() as tmp:
        log = Path(tmp) / f"{name}.jsonl"
        rows = transcript(name, top)
        halfway = rows[-1]["type"] == "user"                   # stopped by hand before a reply: the last Stop was a message earlier
        for event, path in (({"hook_event_name": "Stop"}, log), ({"hook_event_name": "SessionEnd", "reason": "clear"}, log), ({"hook_event_name": "SessionStart", "source": "clear"}, Path(tmp) / f"{name}-2.jsonl")):
            log.write_text("\n".join(map(json.dumps, rows[:-1] if halfway and event["hook_event_name"] == "Stop" else rows)), encoding="utf-8")
            if event["hook_event_name"] == "SessionEnd" and "SessionEnd" not in (kit / "packet.state" / "install.py").read_text(encoding="utf-8"):
                continue                                       # that version was never told of it
            for hook in ("packet.state/state_packet.py", "packet.receipts/packet_receipts.py"):
                done = subprocess.run([sys.executable, "-S", "-B", str(kit / hook)], cwd=top, capture_output=True, text=True, encoding="utf-8",
                                      input=json.dumps({**event, "cwd": str(top), "transcript_path": str(path)}),
                                      env={**os.environ, "CLAUDE_PROJECT_DIR": str(top)})
                if done.stdout.strip():
                    out.append(json.loads(done.stdout)["hookSpecificOutput"]["additionalContext"])
    return "\n\n".join(out)


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] != ["note"] or len(args) < 3:
        sys.exit(__doc__)
    print(note(args[1], Path(args[2]).resolve(), Path(args[4]) if args[3:4] == ["--kit"] else KIT))
