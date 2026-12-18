"""cache.fence: one marker line in a start file; an edit above it is warned, an edit below it is allowed.

    PreToolUse hook (Edit|Write):  python -S -B .claude/hooks/cache_fence.py --hook
    python cache_fence.py --selftest

Card 149, bred from cache.startfile (warns on edits) x cache.tail (moves volatile text last). A file holding the line
`<!-- volatile below -->` has a stable top and a volatile bottom. Edit: warns when old_string sits above the marker.
Write: warns when the text above the marker would change or the marker would go. One warning line, as context; it never
refuses. Silent for files without the marker, files that do not exist, other tools, and edits below the marker.
Cost: one marker line per fenced file; one hook run per Edit or Write. Core only: advice, not a block; it does not
move text (that is cache.tail). Measured: not measured.
Standard library only.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

MARK = "<!-- volatile below -->"


def reply(ev: dict) -> dict | None:
    ask = ev.get("tool_input") or {}
    if ev.get("tool_name") not in ("Edit", "Write") or not isinstance(ask, dict):
        return None
    path = Path(str(ask.get("file_path") or ""))
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, ValueError):
        return None
    cut = text.find(MARK)
    if cut < 0:
        return None
    if ev["tool_name"] == "Edit":
        old = str(ask.get("old_string") or "")
        hit = text.find(old) if old else -1
        above = 0 <= hit < cut + len(MARK)
    else:
        new = str(ask.get("content") or "")
        above = new.find(MARK) < 0 or new[:new.find(MARK)] != text[:cut]
    if not above:
        return None
    return kit.context("PreToolUse", f"[cache.fence] {path.name}: this edit is above '{MARK}' and changes the cached prefix; "
                                     "put volatile text below the marker.")


def selftest() -> int:
    top = kit.sandbox()
    f = top / "CLAUDE.md"
    f.write_text(f"stable one\nstable two\n{MARK}\ntail line\n")
    plain = top / "plain.md"
    plain.write_text("no marker here\n")
    edit = lambda p, old: {"tool_name": "Edit", "cwd": str(top), "tool_input": {"file_path": str(p), "old_string": old}}
    bad = ["no warning above"] * ("[cache.fence]" not in str((reply(edit(f, "stable two")) or {})))
    bad += ["warned below"] * (reply(edit(f, "tail line")) is not None)
    bad += ["warned without marker"] * (reply(edit(plain, "no marker")) is not None)
    bad += ["warned on missing file"] * (reply(edit(top / "gone.md", "x")) is not None)
    write = lambda body: {"tool_name": "Write", "cwd": str(top), "tool_input": {"file_path": str(f), "content": body}}
    bad += ["warned on write keeping top"] * (reply(write(f"stable one\nstable two\n{MARK}\nnew tail\n")) is not None)
    bad += ["no warning on write changing top"] * (reply(write(f"CHANGED\n{MARK}\nv\n")) is None)
    bad += ["spoke on Read"] * (reply({"tool_name": "Read", "tool_input": {"file_path": str(f)}}) is not None)
    return kit.report("cache.fence", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
