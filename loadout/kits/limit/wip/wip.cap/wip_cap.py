"""Refuses an edit of a new file while more than WIP files of this session are uncommitted; editing a changed file is allowed.

    PreToolUse hook (Write|Edit|MultiEdit|NotebookEdit):  python -S -B .claude/hooks/wip_cap.py
    python wip_cap.py --selftest

WIP is 12, or the environment's GHM_WIP. The count is `git status --porcelain -uall` (changed, staged, untracked),
less the files that were already so at the session's first edit: those are the owner's own, and no session is asked to
commit them (kept by session in the git folder, wip-cap.json).
A session that piles up uncommitted work loses it all to one bad step; the refusal asks for a savepoint commit.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]   # installed, then in GithubMaster
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402


STATE = "wip-cap.json"


def dirty(top: Path) -> set:
    """The paths git status lists, relative to the checkout (a rename counts as its new name)."""
    return {line[3:].split(" -> ")[-1].strip('"') for line in kit.git(top, "status", "--porcelain", "-uall").splitlines()}


def reply(ev: dict) -> dict | None:
    ask, top = ev.get("tool_input"), kit.root(ev)
    path = str(ask.get("file_path") or ask.get("notebook_path") or "") if isinstance(ask, dict) else ""
    if not path:
        return None
    cap = int(os.environ.get("GHM_WIP") or 12)
    now, sid, state = dirty(top), str(ev.get("session_id") or ""), kit.load(top, STATE)
    if sid and not isinstance(state.get(sid), list):          # one entry a session: two at work here must not wipe each other's pile
        state = {**{k: v for k, v in list(state.items())[-9:] if isinstance(v, list)}, sid: sorted(now)}
        kit.save(top, STATE, state)
    files = now - set(state[sid]) if sid else now
    try:
        rel = (Path(path) if Path(path).is_absolute() else top / path).resolve().relative_to(top.resolve()).as_posix()
    except (ValueError, OSError):
        return None
    if len(files) <= cap or rel in now:
        return None
    return kit.deny(f"[wip.cap] {len(files)} files are uncommitted: commit a savepoint before touching another file.")


def selftest() -> int:
    top, bad = kit.sandbox(), []
    os.environ["GHM_WIP"] = "3"

    def asks(name: str, sid: str = "") -> bool:
        return reply({"cwd": str(top), "session_id": sid, "tool_input": {"file_path": str(top / name)}}) is not None

    for n in range(9):                                       # nine loose files of the owner's, there before the session
        (top / f"own{n}.txt").write_text("x", encoding="utf-8")
    bad += ["the owner's own loose files stopped a session's first edit"] * asks("one.txt", "s")
    for n in range(4):
        (top / f"mine{n}.txt").write_text("x", encoding="utf-8")
    bad += ["a session's own pile was not counted beside the owner's files"] * (not asks("one.txt", "s"))
    bad += ["a file of the owner's that is changed already was refused"] * asks("own1.txt", "s")
    bad += ["another session's edit"] * asks("one.txt", "s2")
    bad += ["another session at work here wiped this one's pile"] * (not asks("one.txt", "s"))
    bad += ["a new notebook passed over the cap"] * (reply({"cwd": str(top), "session_id": "s", "tool_name": "NotebookEdit", "tool_input": {"notebook_path": str(top / "n.ipynb")}}) is None)
    for f in [*top.glob("own*.txt"), *top.glob("mine*.txt")]:
        f.unlink()

    for n in range(3):
        (top / f"f{n}.txt").write_text("x", encoding="utf-8")
    bad += ["refused at the cap"] * asks("new.txt")
    (top / "f3.txt").write_text("x", encoding="utf-8")
    bad += ["new file passed over the cap"] * (not asks("new.txt"))
    bad += ["changed file refused"] * asks("f1.txt")
    bad += ["refusal lost the count"] * ("4 files" not in reply({"cwd": str(top), "tool_input": {"file_path": "n"}})
                                          ["hookSpecificOutput"]["permissionDecisionReason"])
    bad += ["spoke on no path over the cap"] * (reply({"cwd": str(top), "tool_input": {}}) is not None)
    bad += ["refused a file outside the checkout"] * (reply({"cwd": str(top), "tool_input": {"file_path": "/etc/hosts"}}) is not None)
    kit.git(top, "add", ".")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "save")
    bad += ["refused after the commit"] * asks("new.txt")
    os.environ.pop("GHM_WIP")                      # the default cap is 12: the 12th file is fine, the 13th is not
    for n in range(12):
        (top / f"g{n}.txt").write_text("x", encoding="utf-8")
    bad += ["refused at the default cap of 12"] * asks("new.txt")
    (top / "g12.txt").write_text("x", encoding="utf-8")
    bad += ["13 files passed the default cap"] * (not asks("new.txt"))
    bad += ["spoke on no path"] * (reply({"cwd": str(top), "tool_input": {}}) is not None)
    inst = HERE / "install.py"                      # in GithubMaster only: an installed copy has no installer
    if inst.is_file():
        repo = kit.sandbox()
        done = subprocess.run([sys.executable, "-B", str(inst), str(repo)], capture_output=True, text=True)
        cfg = repo / ".claude" / "settings.json"
        bad += [f"install.py did not wire the hook: {(done.stdout + done.stderr)[-120:]}"] * (
            "wip_cap.py" not in (cfg.read_text(encoding="utf-8") if cfg.is_file() else "")
            or not (repo / ".claude" / "hooks" / "wip_cap.py").is_file())
    return kit.report("WIP.CAP", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
