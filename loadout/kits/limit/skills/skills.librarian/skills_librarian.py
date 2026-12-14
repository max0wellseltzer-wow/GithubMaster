"""skills.librarian: at session start, names three skills found by the brain repo's find.py on the repo's purpose line.

    SessionStart hook (startup|clear):  python -S -B .claude/hooks/skills_librarian.py --hook
    python skills_librarian.py --selftest

The purpose line is the first prose line of README.md (not a heading, badge or rule). The brain repo is found in
$BRAIN_REPO, else ../brain, else ~/brain; its find.py is <brain>/.claude/skills/librarian/find.py or
<brain>/skill-library/librarian/find.py, run as `find.py -n 3 <purpose>`; find.py's lines are `score name path - description`.
Where the brain repo or find.py is missing it says REFUSED, loudly, and why. Silent only when the repo has no
README purpose line. Standard library only.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

FINDER = (".claude/skills/librarian/find.py", "skill-library/librarian/find.py")


def purpose(top: Path) -> str:
    try:
        lines = (top / "README.md").read_text(encoding="utf-8").splitlines()
    except OSError:
        return ""
    for line in lines:
        s = line.strip()
        if s and not s.startswith(("#", "[", "!", "<", "-", "=", "`", ">", "|")) and len(s) > 15:
            return s[:300]
    return ""


def brains(top: Path) -> list:
    given = os.environ.get("BRAIN_REPO")
    return [Path(given)] if given else [top.parent / "brain", Path.home() / "brain"]


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    goal = purpose(top)
    if not goal:
        return None
    where = brains(top)
    found = next((b / f for b in where for f in FINDER if (b / f).is_file()), None)
    if found is None:
        return kit.context("SessionStart", "[librarian] REFUSED: the brain repo is not cloned (looked in "
                           + ", ".join(str(b) for b in where) + "); set BRAIN_REPO to its folder. No skills named.")
    try:
        done = subprocess.run([sys.executable, str(found), "-n", "3", goal], capture_output=True, text=True, timeout=30, cwd=found.parent)
    except (OSError, subprocess.TimeoutExpired) as err:
        return kit.context("SessionStart", f"[librarian] REFUSED: {found} did not run: {err}")
    names = [p[1] for p in (x.split() for x in done.stdout.splitlines()) if len(p) > 1][:3]
    if done.returncode or not names:
        return kit.context("SessionStart", f"[librarian] REFUSED: {found} gave no skill names (exit {done.returncode}).")
    return kit.context("SessionStart", "[librarian] skills for this repo's work: " + ", ".join(names)
                       + f" (found by find.py on: {goal[:80]})")


def selftest() -> int:
    top = kit.sandbox()
    ev = {"hook_event_name": "SessionStart", "cwd": str(top)}
    brain = Path(tempfile.mkdtemp(prefix="brain-"))
    saved = os.environ.get("BRAIN_REPO")
    bad = []
    try:
        os.environ["BRAIN_REPO"] = str(brain / "missing")
        bad += ["spoke with no README purpose"] * (reply(ev) is not None)
        (top / "README.md").write_text("# t\n\nA workspace for sessions that check their own claims.\n", encoding="utf-8")
        said = (reply(ev) or {})["hookSpecificOutput"]["additionalContext"]
        bad += ["no loud refusal without the brain repo"] * ("REFUSED" not in said or "not cloned" not in said)
        os.environ["BRAIN_REPO"] = str(brain)
        (brain / "skill-library" / "librarian").mkdir(parents=True)
        (brain / "skill-library" / "librarian" / "find.py").write_text(
            "print('0.9  alpha  /p/alpha  - a')\nprint('0.8  beta  /p/beta  - b')\nprint('0.7  gamma  /p/gamma  - c')\nprint('0.1  delta  /p  - d')\n", encoding="utf-8")
        first = reply(ev)["hookSpecificOutput"]["additionalContext"]
        bad += ["three names not told"] * ("alpha, beta, gamma" not in first or "delta" in first)
        bad += ["two starts named different skills"] * (reply(ev)["hookSpecificOutput"]["additionalContext"] != first)
        (brain / "skill-library" / "librarian" / "find.py").write_text("print('nothing')\n", encoding="utf-8")
        bad += ["a finder with no names was not refused"] * ("REFUSED" not in reply(ev)["hookSpecificOutput"]["additionalContext"])
    finally:
        os.environ.pop("BRAIN_REPO", None) if saved is None else os.environ.update(BRAIN_REPO=saved)
    return kit.report("skills.librarian", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
