"""Refuses an edit of a new file while more than WIP files are changed or untracked; editing a changed file is allowed.

    PreToolUse hook (Write|Edit|MultiEdit):  python -S -B .claude/hooks/wip_cap.py
    python wip_cap.py --selftest

WIP is 12, or the environment's GHM_WIP. The count is `git status --porcelain -uall` (changed, staged, untracked).
A session that piles up uncommitted work loses it all to one bad step; the refusal asks for a savepoint commit.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]   # installed, then in GithubMaster
import hookkit as kit  # noqa: E402


def dirty(top: Path) -> set:
    """The paths git status lists, relative to the checkout (a rename counts as its new name)."""
    parts, out, skip = kit.git(top, "status", "--porcelain", "-z", "-uall").split("\0"), set(), False
    for part in parts:   # -z: no quoting; a rename/copy is "XY new" then a separate "old" entry
        if skip:
            skip = False
        elif len(part) > 3:
            out.add(part[3:])
            skip = part[0] in "RC" or part[1] in "RC"
    return out


def reply(ev: dict) -> dict | None:
    ask, top = ev.get("tool_input"), kit.root(ev)
    path = str(ask.get("file_path") or "") if isinstance(ask, dict) else ""
    if not path:
        return None
    cap = int(os.environ.get("GHM_WIP") or 12)
    files = dirty(top)
    try:
        rel = (Path(path) if Path(path).is_absolute() else top / path).resolve().relative_to(top.resolve()).as_posix()
    except (ValueError, OSError):
        return None
    if len(files) <= cap or rel in files:
        return None
    return kit.deny(f"[wip.cap] {len(files)} files are uncommitted: commit a savepoint before touching another file.")


def selftest() -> int:
    top, bad = kit.sandbox(), []
    os.environ["GHM_WIP"] = "3"

    def asks(name: str) -> bool:
        return reply({"cwd": str(top), "tool_input": {"file_path": str(top / name)}}) is not None

    for n in range(3):
        (top / f"f{n}.txt").write_text("x", encoding="utf-8")
    bad += ["refused at the cap"] * asks("new.txt")
    (top / "f3.txt").write_text("x", encoding="utf-8")
    bad += ["new file passed over the cap"] * (not asks("new.txt"))
    bad += ["changed file refused"] * asks("f1.txt")
    bad += ["refusal lost the count"] * ("4 files" not in reply({"cwd": str(top), "tool_input": {"file_path": "n"}})
                                          ["hookSpecificOutput"]["permissionDecisionReason"])
    kit.git(top, "add", ".")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "save")
    bad += ["refused after the commit"] * asks("new.txt")
    bad += ["spoke on no path"] * (reply({"cwd": str(top), "tool_input": {}}) is not None)
    bad += ["non-dict tool_input spoke"] * (reply({"cwd": str(top), "tool_input": "x"}) is not None)
    for name in ("é.txt", "g1.txt", "g2.txt", "g3.txt"):
        (top / name).write_text("x", encoding="utf-8")
    bad += ["non-ASCII changed file refused"] * asks("é.txt")
    bad += ["new file passed over the cap (non-ASCII)"] * (not asks("new.txt"))
    outside = Path(os.path.realpath(top)).parent / "outside-repo.txt"
    bad += ["outside path not None"] * (reply({"cwd": str(top), "tool_input": {"file_path": str(outside)}}) is not None)
    return kit.report("WIP.CAP", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
