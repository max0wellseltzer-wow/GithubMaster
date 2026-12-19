"""Tells a session to commit a savepoint when 8 turns passed since the last commit and files are still uncommitted.

    Stop hook:  python -S -B .claude/hooks/breath_commit.py
    python breath_commit.py --selftest

Counts Stop events per session since HEAD last changed (kept in the git folder as breath-commit.json). With
uncommitted changes and 8 or more turns, it prints a Stop JSON with a systemMessage (never a block), then says
it again after 8 more turns. A new commit resets the count. Silent otherwise, and silent where breath.ladder
(save_ladder.py) is installed beside it: the ladder says the same and more, once.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]   # installed, then in GithubMaster
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE = "breath-commit.json"
TURNS = 8


def reply(ev: dict) -> dict | None:
    if (HERE / "save_ladder.py").is_file():          # breath.ladder installed: it tells the commit rung itself
        return None
    top, sid = kit.root(ev), str(ev.get("session_id") or "-")
    head = kit.git(top, "rev-parse", "HEAD").strip()
    marks = kit.load(top, STATE)
    mark = marks.get(sid) or {}
    if mark.get("head") != head:
        mark = {"head": head, "turns": 0, "said": 0}
    mark["turns"] += 1
    marks[sid] = mark
    changed = len([ln for ln in kit.git(top, "status", "--porcelain").splitlines() if ln.strip()])
    speak = bool(changed) and mark["turns"] - mark["said"] >= TURNS
    if speak:
        mark["said"] = mark["turns"]
    kit.save(top, STATE, marks)
    return {"systemMessage": f"[breath.commit] {mark['turns']} turns since the last commit with {changed} files "
                             "changed: commit a savepoint."} if speak else None


def selftest() -> int:
    top = kit.sandbox()
    stop = lambda: reply({"cwd": str(top), "session_id": "s1", "hook_event_name": "Stop"})
    bad = ["spoke on a clean tree"] * any(stop() for _ in range(10))
    (top / "a.txt").write_text("x\n", encoding="utf-8")
    said = stop()
    bad += ["first message wrong"] * (not said or "11 turns" not in said["systemMessage"] or "1 files" not in said["systemMessage"]
                                      or "decision" in said)
    bad += ["repeated too soon"] * any(stop() for _ in range(7))
    bad += ["no second message after 8 more"] * (not stop())
    kit.git(top, "add", "a.txt")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "save")
    (top / "b.txt").write_text("y\n", encoding="utf-8")
    bad += ["commit did not reset"] * any(stop() for _ in range(7))
    bad += ["no message after 8 turns"] * (not stop())
    ladder = HERE / "save_ladder.py"
    if not ladder.exists():                         # in GithubMaster the ladder is in another folder: try it here
        ladder.write_text("", encoding="utf-8")
        try:
            bad += ["spoke beside breath.ladder"] * any(stop() for _ in range(9))
        finally:
            ladder.unlink()
    inst = HERE / "install.py"                      # in GithubMaster only: an installed copy has no installer
    if inst.is_file():
        repo = kit.sandbox()
        done = subprocess.run([sys.executable, "-B", str(inst), str(repo)], capture_output=True, text=True)
        cfg = repo / ".claude" / "settings.json"
        bad += [f"install.py did not wire the hook: {(done.stdout + done.stderr)[-120:]}"] * (
            "breath_commit.py" not in (cfg.read_text(encoding="utf-8") if cfg.is_file() else "")
            or not (repo / ".claude" / "hooks" / "breath_commit.py").is_file())
    return kit.report("BREATH COMMIT", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
