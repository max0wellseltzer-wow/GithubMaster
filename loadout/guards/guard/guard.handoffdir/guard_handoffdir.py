"""guard.handoffdir: refuses a handoff note written anywhere in the repo but its one handoff folder.

    PreToolUse hook (every tool):  python -S -B .claude/hooks/guard_handoffdir.py --hook
    python guard_handoffdir.py --selftest

Why: 2026-12-18, GithubMaster's handoffs had split across two folders (handoffs/ with 4 notes, and
workshop/vaults/perm handoffs/ with 44), so a session reading one folder missed the other's notes. The one folder is
GHM_HANDOFF_DIR (in .claude/settings.json env). Refused: a write by Write, Edit or the shell to a file named
*_handoff.md, or to any file in a top-level handoffs/ folder, inside the repo but outside GHM_HANDOFF_DIR. A write
outside the repo is let through. No GHM_HANDOFF_DIR: the guard does nothing.
Cost every session: 0 at start; one path check per write.
Measured: not measured.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

NOTE = re.compile(r"[_-]handoff\.md$", re.I)


def stray_handoff(path: str, top: Path, folder: str) -> str:
    """The repo-relative path of a handoff written outside `folder`, or "" when the write is fine."""
    if not folder or path.startswith("("):
        return ""
    full = (top / os.path.expanduser(path)).resolve()
    try:
        rel = PurePosixPath(full.relative_to(top.resolve()).as_posix())
    except ValueError:
        return ""
    if rel.parts[:2] == (".claude", "worktrees") and len(rel.parts) > 3:
        rel = PurePosixPath(*rel.parts[3:])
    home = PurePosixPath(folder.strip("/"))
    if rel.parent == home or home in rel.parents:
        return ""
    if NOTE.search(rel.name) and re.match(r"\d{4}-\d{2}-\d{2}", rel.name) or rel.parts[:1] == ("handoffs",):
        return str(rel)
    return ""


def reply(ev: dict) -> dict | None:
    folder = os.environ.get("GHM_HANDOFF_DIR") or ""
    top = kit.root(ev)
    for path in kit.writes(ev.get("tool_name") or "", ev.get("tool_input") or {}):
        where = stray_handoff(path, top, folder)
        if where:
            return kit.deny(f"guard.handoffdir: {where} is a handoff outside the one handoff folder. Write it in "
                            f"{folder}/ (name: YYYY-MM-DD_HHMM_<session 8>_handoff.md).")
    return None


def selftest() -> int:
    top, home = Path("/r").resolve(), "workshop/vaults/perm handoffs"
    refused = ["handoffs/2026-12-18_1000_aaaaaaaa_handoff.md", "/r/handoffs/README.md",
               "memory/2026-12-18_1000_aaaaaaaa_handoff.md", "/r/.claude/worktrees/w/handoffs/x.md",
               ".claude/worktrees/w/docs/2026-12-18_handoff.md"]
    allowed = [f"{home}/2026-12-18_1000_aaaaaaaa_handoff.md", f"/r/.claude/worktrees/w/{home}/2026-12-18_x_handoff.md",
               "/tmp/2026-12-18_handoff.md", "loadout/kits/limit/cache/cache.handoff/idle_handoff.py",
               "loadout/kits/x/handoff.md", "memory/decisions/2026-12-16_1605_x-handoff-closed.md", "README.md", "(python)", "workshop/vaults/handoffs-old.txt"]
    bad = [f"not refused: {p}" for p in refused if not stray_handoff(p, top, home)]
    bad += [f"refused: {p}" for p in allowed if stray_handoff(p, top, home)]
    bad += ["refused with no folder set"] * bool(stray_handoff(refused[0], top, ""))
    ev = {"tool_name": "Bash", "tool_input": {"command": "echo hi > handoffs/2026-12-18_1000_aaaaaaaa_handoff.md"},
          "cwd": str(top)}
    held = os.environ.get("GHM_HANDOFF_DIR")
    os.environ["GHM_HANDOFF_DIR"] = home
    bad += ["a shell write was not refused"] * (not reply(ev))
    os.environ.pop("GHM_HANDOFF_DIR")
    if held is not None:
        os.environ["GHM_HANDOFF_DIR"] = held
    return kit.report("guard.handoffdir", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
