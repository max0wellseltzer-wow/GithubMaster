"""SessionStart hook, installed by skills.base as .claude/hooks/skills_start.py. Standard library only.

The skill library (thousands of skills) is not loaded by Claude Code, so a skill costs nothing until it is
read, and a session uses one only if it knows the name. config/skills.txt is this repo's list: one line
`library = <folder>` says where the library is (the installer writes it; no path is fixed in this file), and
every other line is a skill this repo's work needs. This prints each with what it is for, read from the
skill itself at that moment, and how to find any other. A skill is a line Max or a stack's --skill adds;
sessions cannot edit the file. A name with no skill behind it is said so, never dropped silently. At most CAP bytes.
Opt-in: with $BRAIN_REPO set to a brain repo's folder, one more line names three skills its librarian find.py picks for
the first prose line of README.md, or says REFUSED and why (no find.py, or it gave no names). Unset: nothing changes.
Carries the brain librarian line from skills.librarian (folded 2026-12-18). Cost: one find.py run at start, only when set.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = next((p for p in HERE.parents if (p / ".git").exists() or (p / ".claude").is_dir()), HERE.parent)
OWNER = os.environ.get("GHM_OWNER") or "the owner"      # what this PC's owner is called: an installer writes it into the settings
PINNED = "config/skills.txt"
CAP, EACH = 1_500, 120
FINDERS = lambda library: (library.parent / "findGHM.py", library / "librarian" / "find.py")   # beside it, or its own


def purpose(library: Path, name: str) -> str:
    page = library / name / "SKILL.md"
    if not page.is_file():
        return "NOT IN THE LIBRARY: tell " + OWNER
    said = re.search(r"^description:\s*(.+?)(?=^\w[\w-]*:|^---)", page.read_text(encoding="utf-8", errors="replace")[:4000],
                     re.M | re.S)
    return " ".join(said.group(1).split()).strip("\"'")[:EACH] if said else "(no description)"


def brain_line() -> str:
    """Opt-in ($BRAIN_REPO): three skills named by the brain repo's librarian find.py on the README's purpose line."""
    import subprocess
    given = os.environ.get("BRAIN_REPO")
    if not given:
        return ""
    try:
        text = (ROOT / "README.md").read_text(encoding="utf-8").splitlines()
    except OSError:
        return ""
    goal = next((t.strip()[:300] for t in text if len(t.strip()) > 15 and not t.strip().startswith(("#", "[", "!", "<", "-", "=", "`", ">", "|"))), "")
    if not goal:
        return ""
    brain = Path(given)
    found = next((brain / f for f in (".claude/skills/librarian/find.py", "skill-library/librarian/find.py") if (brain / f).is_file()), None)
    if found is None:
        return f"[librarian] REFUSED: no librarian find.py in BRAIN_REPO {brain}. No skills named."
    try:
        done = subprocess.run([sys.executable, str(found), "-n", "3", goal], capture_output=True, text=True, timeout=30, cwd=found.parent)
    except (OSError, subprocess.TimeoutExpired) as err:
        return f"[librarian] REFUSED: {found} did not run: {err}"
    names = [p[1] for p in (x.split() for x in done.stdout.splitlines()) if len(p) > 1][:3]
    if done.returncode or not names:
        return f"[librarian] REFUSED: {found} gave no skill names (exit {done.returncode})."
    return "[librarian] skills for this repo's work: " + ", ".join(names) + f" (found by find.py on: {goal[:80]})"


def build() -> str:
    return "\n".join(part for part in (pinned(), brain_line()) if part)


def pinned() -> str:
    path = ROOT / PINNED
    lines = [line.strip() for line in (path.read_text(encoding="utf-8").splitlines() if path.is_file() else [])
             if line.strip() and not line.startswith("#")]
    where = [line.split("=", 1)[1].strip() for line in lines if line.startswith("library") and "=" in line]
    names = [line for line in lines if "=" not in line]
    library = Path(where[-1]) if where else None
    if library is None or not library.is_dir():
        return ""
    # The finder (the "lamp"): with no skill installed, one line naming it took a median run -32%, 4 of 5 right,
    # against no line, 5 v 5 (wayfinder 22, wave 3). So it is said even when no skill is pinned.
    finder = next((path for path in FINDERS(library) if path.is_file()), None)
    lamp = f"python {finder.as_posix()} <task words>, then Read the SKILL.md of one that fits" if finder else ""
    if not names:
        return f"SKILL LIBRARY (not installed). To find a skill for a task: {lamp}." if lamp else ""
    out = [f"SKILLS FOR THIS REPO. Before the job a line names, Read {library.as_posix()}/<name>/SKILL.md and follow it."
           + (f" For any other job: {lamp}." if lamp else "")]
    for name in names:
        line = f"  {name} - {purpose(library, name)}"
        if sum(len(text.encode()) + 1 for text in out) + len(line.encode()) > CAP:
            out.append(f"  (+{len(names) - len(out) + 1} more in {PINNED})")
            break
        out.append(line)
    return "\n".join(out)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        print(build())
    except Exception as error:          # a list that cannot be printed must never stop a session from starting
        print(f"(skills for this repo unavailable: {type(error).__name__}: {error})")
