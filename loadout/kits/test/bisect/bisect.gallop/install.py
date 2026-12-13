"""Give a repo's sessions a tool that finds the commit that broke a command, by code, in one call (the first-bad skill).

    python <GithubMaster>/loadout/kits/test/bisect/bisect.gallop/install.py <repo>

Writes one skill, .claude/skills/first-bad/: first_bad.py (its docstring says how it searches and what it assumes)
and the SKILL.md below, which is all a session is told: when to run it and how to read its answer. No hook. The
skill's name and one-sentence description ride in every session's skill list; the rest is read only when it is used.
Needs a git repo with history; with none the tool says so. Stacks on anything. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

FOLDER = ".claude/skills/first-bad"
SKILL = """---
name: first-bad
description: Find the commit that broke a test or command, by code, in one call. Use when something that passed before fails now and the cause is not in sight.
---

Run, from the repo:

    python .claude/skills/first-bad/first_bad.py "<the failing command>"

It runs the command in a throwaway worktree at HEAD, then 1, 2, 4, 8 ... commits back until it passes, then
halves the gap. Your folder is not touched. Read the first line of the answer:

- `FIRST BAD: <commit>`: the commit that broke it, the files it changed and the failure's last lines. Read that
  commit's diff (`git show <commit>`) before anything else.
- `PASSES AT HEAD`: the break is in uncommitted work. Look at `git diff`.
- `FAILS IN EVERY COMMIT`: it never passed, or it needs a file git does not track (a virtual environment, .env).
- `COULD NOT RUN`: the reason follows.

Give the narrowest command that shows the failure (one test, not the suite): it is run once per step.
`--timeout SECONDS` bounds one run (600 by default). A command that fails at random gives a wrong commit.
"""


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / FOLDER
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "first_bad.py", dest / "first_bad.py")
    (dest / "SKILL.md").write_text(SKILL, encoding="utf-8", newline="\n")
    settings_merge.allow_new(repo, [FOLDER + "/*"], "bisect.gallop")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("bisect.gallop installed")
