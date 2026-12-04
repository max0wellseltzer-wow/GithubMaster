"""Tells a session to commit a savepoint when 8 turns passed since the last commit and files are still uncommitted.

    Stop hook:  python -S -B .claude/hooks/breath_commit.py
    python breath_commit.py --selftest

Counts Stop events per session since HEAD last changed (kept in the git folder as breath-commit.json). With
uncommitted changes and 8 or more turns, it prints a Stop JSON with a systemMessage (never a block), then says
it again after 8 more turns. A new commit resets the count. Silent otherwise.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]   # installed, then in GithubMaster
import hookkit as kit  # noqa: E402

STATE = "breath-commit.json"
TURNS = 8


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "Stop":
        return None
    top, sid = kit.root(ev), str(ev.get("session_id") or "-")
    head = kit.git(top, "rev-parse", "HEAD").strip()
    marks = {k: v for k, v in kit.load(top, STATE).items()
             if k == sid or (isinstance(v, dict) and v.get("head") == head)}   # drop sessions from older commits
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
    stop = lambda sid="s1", name="Stop": reply({"cwd": str(top), "session_id": sid, "hook_event_name": name})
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
    bad += ["a new commit left stale sessions"] * (set(kit.load(top, STATE)) != {"s1"})
    (top / "c.txt").write_text("z\n", encoding="utf-8")
    bad += ["s2 was not counted on its own"] * any(stop("s2") for _ in range(7))
    bad += ["s2 did not speak on its 8th turn"] * (not stop("s2"))
    bad += ["s1 count was shared with s2"] * (kit.load(top, STATE)["s1"]["turns"] != 8)
    bad += ["a non-Stop event spoke or counted"] * any(stop("s3", "UserPromptSubmit") for _ in range(10))
    bad += ["a non-Stop event made an entry"] * ("s3" in kit.load(top, STATE))
    kit.git(top, "add", "-A")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "two")
    stop("s3")
    bad += ["old sessions were not pruned"] * (set(kit.load(top, STATE)) != {"s3"})
    return kit.report("BREATH COMMIT", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
