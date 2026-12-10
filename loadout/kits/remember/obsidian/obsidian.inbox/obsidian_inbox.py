"""obsidian.inbox: At session start, name each vault note the owner changed since the last session ended, and the code it points to, found through graphify's graph.

    SessionStart (startup), Stop hook:  python -S -B .claude/hooks/obsidian_inbox.py --hook
    python obsidian_inbox.py --selftest

Stop: notes the time (.claude/state/obsidian_inbox.json), says nothing. What a session wrote before it stopped is
then older than the mark, so only what changed between sessions (the owner, in Obsidian) is told.
SessionStart: every Markdown note changed after the mark, newest first, at most NOTES of them, one line each: the
note, how long ago, and the code it names, as `[[wikilinks]]` or `backticked` names, each looked up with
`graphify def <name>` (file:line). A name the graph does not hold is shown as it is; no graphify on this PC: names
only. Then the mark moves to now. Silent when nothing changed, and on the first start (it only sets the mark).
Folders never read: .git, .claude, .obsidian, graphify-out, node_modules, archived.
Standard library only (checkup's `stdlib` check): it runs as `python -S`. The helpers: loadout/kits/hookkit.py.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE = "obsidian_inbox.json"
SKIP = {".git", ".claude", ".obsidian", "graphify-out", "node_modules", "archived", "__pycache__"}
NOTES, NAMES, CAP = 8, 3, 1200
LINK = re.compile(r"\[\[([^\]|#]+)")
TICK = re.compile(r"`([A-Za-z_][\w.]{2,60})(?:\(\))?`")


def changed(top: Path, since: float) -> list[tuple[float, Path]]:
    found = []
    for folder, dirs, files in os.walk(top):
        dirs[:] = [d for d in dirs if d not in SKIP]
        for name in files:
            if name.endswith(".md"):
                path = Path(folder) / name
                try:
                    when = path.stat().st_mtime
                except OSError:
                    continue
                if when > since:
                    found.append((when, path))
    return sorted(found, reverse=True)


def names(text: str) -> list[str]:
    seen = [n.strip() for n in LINK.findall(text)] + TICK.findall(text)
    return list(dict.fromkeys(n for n in seen if n))[:NAMES]


def where(top: Path, name: str, tool: str | None) -> str:
    if not tool:
        return name
    try:
        out = subprocess.run([tool, "def", name], cwd=top, capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        return name
    first = out.splitlines()[0].split()[0] if out.strip() and not out.startswith("not found") else ""
    return f"{name} {first}" if ":" in first else name


def ago(seconds: float) -> str:
    return f"{int(seconds // 60)} min" if seconds < 3600 else f"{seconds / 3600:.0f} h" if seconds < 172800 \
        else f"{seconds / 86400:.0f} d"


def reply(ev: dict) -> dict | None:
    top, now = kit.root(ev), time.time()
    mark = kit.load(top, STATE).get("mark")
    kit.save(top, STATE, {"mark": now})
    if ev.get("hook_event_name") != "SessionStart" or not mark:
        return None
    notes = changed(top, float(mark))
    if not notes:
        return None
    tool = shutil.which("graphify")
    lines = []
    for when, path in notes[:NOTES]:
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        code = [where(top, n, tool) for n in names(text)]
        lines.append(f"- {path.relative_to(top).as_posix()} ({ago(now - when)} ago)"
                     + (f": names {', '.join(code)}" if code else ""))
    more = len(notes) - NOTES
    text = ("[obsidian.inbox] notes changed since the last session (the owner, in Obsidian): read one before "
            "asking about it\n" + "\n".join(lines) + (f"\n(+{more} more)" if more > 0 else ""))
    return kit.context("SessionStart", text[:CAP])


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda name, **kw: {"hook_event_name": name, "cwd": str(top), **kw}
    bad = ["spoke on the first start"] * (reply(ev("SessionStart")) is not None)
    bad += ["spoke with nothing changed"] * (reply(ev("SessionStart")) is not None)
    (top / "notes").mkdir()
    (top / "notes" / "session.md").write_text("old work", encoding="utf-8")
    bad += ["spoke at Stop"] * (reply(ev("Stop")) is not None)
    bad += ["told a note written before Stop"] * (reply(ev("SessionStart")) is not None)
    time.sleep(0.05)
    (top / "notes" / "rtk.md").write_text("Tried [[rtk_guard]], saved 0%. See `session_row()`.", encoding="utf-8")
    (top / ".claude" / "hidden.md").parent.mkdir(exist_ok=True)
    (top / ".claude" / "hidden.md").write_text("x", encoding="utf-8")
    said = reply(ev("SessionStart"))
    text = said["hookSpecificOutput"]["additionalContext"] if said else ""
    bad += [f"the owner's note not told ({text!r})"] * ("notes/rtk.md" not in text)
    bad += ["its names not told"] * ("rtk_guard" not in text or "session_row" not in text)
    bad += ["a skipped folder was read"] * ("hidden.md" in text)
    bad += ["a note before the mark was told"] * ("session.md" in text)
    bad += ["told twice"] * (reply(ev("SessionStart")) is not None)
    bad += ["names wrong"] * (names("[[A b|alias]] [[C#h]] `x.y()` `no space ok`") != ["A b", "C", "x.y"])
    return kit.report("OBSIDIAN INBOX", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
