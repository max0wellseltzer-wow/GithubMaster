"""Connect a repo to the skill library GithubMaster holds: the skills its work needs are named to every session.

    python <GithubMaster>/loadout/kits/limit/skills/skills.base/install.py <repo> [--skill <name> ...] [--library <folder>]

The library is GithubMaster's own clone, workshop/vendor/skill-libraryGHM (Max, 2026-11-17: clone it, and
let it drift from the one it was cloned from). It is not installed in Claude Code, so it costs no context;
the price is that a session never uses a skill it was not told about. This kit keeps the telling in one
protected list, config/skills.txt, and skills_start.py prints it at session start with each skill's own
description and the library's finder (findGHM.py beside it, else its own librarian/find.py). With no skill
named, the finder line alone is printed: that line (the "lamp") took a median run -32%, 4 of 5 right, against
nothing, 5 v 5 (wayfinder 22, wave 3). --skill adds a name, and refuses one the
library does not have: that is how a stack says which skills its kind of work needs. Max adds a line for
one he wants. Sessions cannot edit the file. Where the library is, is a line of that file, written here
from where this GithubMaster is (--library names another, as on a PC whose library is elsewhere).
"""

import argparse
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

FILE = "config/skills.txt"
HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/skills_start.py"'
LIBRARY = G.parent / "workshop" / "vendor" / "skill-libraryGHM"


def install(repo: Path, skills: list, library: Path = LIBRARY) -> None:
    repo, library = Path(repo).resolve(), Path(library).resolve()
    missing = [name for name in skills if not (library / name / "SKILL.md").is_file()]
    if missing:
        raise SystemExit(f"REFUSED: not in {library}: {', '.join(missing)}.")
    dest = repo / ".claude" / "hooks" / "skills_start.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "skills_start.py", dest)
    settings_merge.append_lines(repo / FILE, ["# One skill name per line, from the library named below. Named to every session here.",
                                              f"# {settings_merge.owner()} adds a line; a stack adds one with --skill. Sessions cannot edit this file."], repo=repo)
    settings_merge.append_lines(repo / FILE, [f"library = {library.as_posix()}", *skills], repo=repo)
    settings_merge.append_lines(repo / "config" / "do-not-edit.txt", [FILE], repo=repo)
    settings_merge.allow_new(repo, [FILE], "skills.base")
    settings_merge.merge(repo, {"SessionStart": [{"hooks": [{"type": "command", "command": HOOK}]}]},
                         [f"Edit({FILE})", f"Write({FILE})"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("--skill", action="append", default=[], help="a library skill this repo's work needs")
    ap.add_argument("--library", type=Path, default=LIBRARY, help="the skill library folder, if not GithubMaster's own")
    a = ap.parse_args()
    install(a.repo, a.skill, a.library)
    print("skills.base installed")
