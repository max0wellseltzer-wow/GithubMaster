"""The hook behind the arm hook:changed. On each new message it names the files this session knows that others changed since its last turn.

A file counts when it changed after the last line of the transcript and the transcript names it, whichever tool looked at it
(Read, or cat in a shell). Nothing changed: it says nothing.
"""
import json
import os
import sys
from datetime import datetime
from pathlib import Path

SKIP = {".git", "node_modules", "__pycache__", ".venv"}


def changed(transcript: str, top: str) -> list[str]:
    page = Path(transcript)
    if not page.exists():        # the first message of a session: nothing was looked at yet
        return []
    text = page.read_text("utf-8", "replace")
    last = [json.loads(x) for x in text.splitlines() if '"type":"assistant"' in x or '"type": "assistant"' in x]
    if not last:
        return []
    at = datetime.fromisoformat(last[-1]["timestamp"].replace("Z", "+00:00")).timestamp()
    out = []
    for folder, below, files in os.walk(top):
        below[:] = [d for d in below if d not in SKIP]
        for f in files:
            full = Path(folder, f)
            if f in text and full.exists() and full.stat().st_mtime > at:
                out.append(str(full))
    return out[:20]


if __name__ == "__main__":
    ask = json.load(sys.stdin)
    files = changed(ask["transcript_path"], ask["cwd"])
    if files:
        print("Changed on disk since your last turn, so what you remember of them is out of date: " + ", ".join(files))
