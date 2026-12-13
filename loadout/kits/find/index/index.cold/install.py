"""Folders no commit has touched in a year, kept out of a session's Glob and Grep through ripgrep's own .ignore.

    python <GithubMaster>/loadout/kits/find/index/index.cold/install.py <repo>

Copies cold_files.py to .claude/hooks/ and prints its plan for <repo>: the cold folders it would hide. It writes no
.ignore: that is `python .claude/hooks/cold_files.py . --write`, run when the owner has read the plan, and taken back
with `--undo`. Refuses, before writing, a folder that is not a git repository. Cost every session: nothing; no hook.
Safe to run again.
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    if not (repo / ".git").exists():
        raise SystemExit(f"index.cold: {repo} is not a git repository; nothing installed")
    tool = settings_merge.place(HERE, repo, "cold_files.py")
    subprocess.run([sys.executable, "-B", str(tool), str(repo)])


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("index.cold installed")
