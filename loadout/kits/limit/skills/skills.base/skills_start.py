"""SessionStart hook, installed by skills.base as .claude/hooks/skills_start.py. Standard library only.

The skill library (thousands of skills) is not loaded by Claude Code, so a skill costs nothing until it is
read, and a session uses one only if it knows the name. config/skills.txt is this repo's list: one line
`library = <folder>` says where the library is (the installer writes it; no path is fixed in this file), and
every other line is a skill this repo's work needs. This prints each with what it is for, read from the
skill itself at that moment, and how to find any other. A skill is a line Max or a stack's --skill adds;
sessions cannot edit the file. A name with no skill behind it is said so, never dropped silently. At most CAP bytes.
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


def build() -> str:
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
