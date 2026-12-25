"""reads.changed: At each new message, name the files this session has seen that someone else changed on disk since its last turn.

    UserPromptSubmit hook:  python -S -B .claude/hooks/reads_changed.py --hook
    python reads_changed.py --selftest

A file is named when it changed after the session's last reply and the transcript holds its path (whole, or from the top of
the checkout, or from the folder the session is in), whichever tool looked at it. Nothing changed, a first message, a missing transcript: silent.
Not seen: a file named only from inside a subfolder the session has since left, a change while the session itself is at work, and folders
in SKIP. Standard library only.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]   # any kind: kits, guards, checks
import hookkit as kit  # noqa: E402

SKIP = {".git", "node_modules", "__pycache__", ".venv", "venv", "worktrees", "graphify-out"}
MOST = 12        # paths named; the rest are counted


def replied_at(text: str) -> float | None:
    """When the session last wrote something, from the newest assistant row."""
    for line in reversed(text.splitlines()):
        if '"assistant"' in line:
            try:
                row = json.loads(line)
                if row.get("type") == "assistant":
                    return datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00")).timestamp()
            except (ValueError, KeyError, AttributeError):
                continue
    return None


def changed(top: Path, cwd: Path, text: str, since: float) -> list[str]:
    """Paths from top, newer than since and named in the transcript. Times first: a stat is cheaper than a search.
    A path may be written from top, from the folder the session stands in, or through a link that leads there."""
    out, flat = [], text.replace("\\\\", "/")
    for folder, below, files in os.walk(top):
        below[:] = [d for d in below if d not in SKIP]
        for name in files:
            full = os.path.join(folder, name)
            try:
                if os.stat(full).st_mtime <= since:
                    continue
            except OSError:
                continue
            rel = os.path.relpath(full, top).replace("\\", "/")
            near = os.path.relpath(full, os.path.realpath(cwd)).replace("\\", "/")
            ways = {rel, full.replace("\\", "/")} | ({near, f"{cwd.as_posix()}/{near}"} if not near.startswith("..") else set())
            if any(re.search(rf"(?<![\w/.-]){re.escape(w)}(?![\w/-])", flat) for w in ways):
                out.append(rel)
    return sorted(out)


def reply(ev: dict) -> dict | None:
    page = Path(ev.get("transcript_path") or "")
    if ev.get("hook_event_name") != "UserPromptSubmit" or not page.is_file():
        return None
    text = page.read_text("utf-8", "replace")
    since = replied_at(text)
    files = changed(Path(os.path.realpath(kit.root(ev))), Path(ev.get("cwd") or "."), text, since) if since else []
    if not files:
        return None
    more = f" and {len(files) - MOST} more" if len(files) > MOST else ""
    return kit.context("UserPromptSubmit", "Changed on disk since your last turn, so what you remember of them is out of date; read again "
                       "before you use them: " + ", ".join(files[:MOST]) + more)


def selftest() -> int:
    top, bad = kit.sandbox(), []
    page = top.parent / (top.name + ".jsonl")
    ev = {"hook_event_name": "UserPromptSubmit", "cwd": str(top), "prompt": "go on", "transcript_path": str(page)}
    bad += ["spoke with no transcript"] * (reply(ev) is not None)
    row = lambda kind, text, at: json.dumps({"type": kind, "timestamp": datetime.fromtimestamp(at).astimezone().isoformat(),  # noqa: E731
                                             "message": {"role": kind, "content": [{"type": "text", "text": text}]}})
    now = time.time()

    def put(name: str, at: float) -> None:
        (top / name).parent.mkdir(exist_ok=True)
        (top / name).write_text("x", encoding="utf-8")
        os.utime(top / name, (at, at))

    put("price.txt", now - 100)
    put("sub/seen.txt", now - 100)
    put("unseen.txt", now)
    put("sub/README.md", now)
    page.write_text("\n".join([row("user", f"cat price.txt; read {top}/sub/seen.txt; see README.md", now - 60), row("assistant", "410", now - 50)]), encoding="utf-8")
    os.utime(top / "README.md", (now - 100, now - 100))
    bad += ["spoke when nothing it knows had changed"] * (reply(ev) is not None)
    put("price.txt", now - 10)
    put("sub/seen.txt", now - 10)
    said = json.dumps(reply(ev) or {})
    bad += [f"did not name {f}" for f in ("price.txt", "sub/seen.txt") if f not in said]
    bad += [f"named {f}, which the session never saw" for f in ("unseen.txt", "README.md") if f in said]
    if hasattr(os, "symlink") and os.name != "nt":        # macOS: /tmp is a link, and the session writes the link's path
        link = top.parent / (top.name + "-link")
        os.symlink(top, link)
        page.write_text("\n".join([row("user", f"read {link}/sub/seen.txt", now - 60), row("assistant", "x", now - 50)]), encoding="utf-8")
        bad += ["missed a file read through a link"] * ("sub/seen.txt" not in json.dumps(reply({**ev, "cwd": str(link)}) or {}))
    page.write_text("\n".join([row("user", "cat seen.txt", now - 60), row("assistant", "x", now - 50)]), encoding="utf-8")
    bad += ["missed a file named from the session's own folder"] * ("sub/seen.txt" not in json.dumps(reply({**ev, "cwd": str(top / "sub")}) or {}))
    page.write_text(page.read_text(encoding="utf-8") + "\n" + row("assistant", "455", now), encoding="utf-8")
    bad += ["said the same change twice"] * (reply(ev) is not None)
    for i in range(MOST + 3):
        put(f"many{i}.txt", now + 5)
    page.write_text(row("assistant", " ".join(f"many{i}.txt" for i in range(MOST + 3)), now), encoding="utf-8")
    bad += ["a long list is not cut and counted"] * ("and 3 more" not in json.dumps(reply(ev) or {}))
    page.write_text("not json\n{\"type\": \"assistant\"}\n", encoding="utf-8")
    bad += ["spoke on a broken transcript"] * (reply(ev) is not None)
    return kit.report("reads.changed", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
