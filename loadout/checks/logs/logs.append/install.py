"""Install the append-only check (append_check.py): a listed file never loses a line it had at HEAD.

    python <GithubMaster>/loadout/checks/logs/logs.append/install.py <repo> PATH...

Copies append_check.py and kits/hookkit.py to .claude/hooks/ and adds one line to config/checks.txt (and the
gate, if it is not there) naming the PATHs, from the repo root. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path, paths: list) -> None:
    repo = Path(repo).resolve()
    settings_merge.place(HERE, repo, "append_check.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")
    settings_merge.piece(HERE.parents[1] / "gate" / "gate.base" / "install.py").install(repo, ["python -S -B .claude/hooks/append_check.py " + " ".join(paths)], by="logs.append")


if __name__ == "__main__":
    repo = settings_merge.repo_arg(sys.argv[1:], __doc__)
    if len(sys.argv) < 3:
        sys.exit("usage: install.py <repo> PATH...  (the append-only files, from the repo root)")
    install(repo, sys.argv[2:])
    print("logs.append installed")
