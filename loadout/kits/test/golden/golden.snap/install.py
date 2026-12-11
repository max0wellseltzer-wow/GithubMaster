"""Give a repo golden snapshots: a command's output stored in tests/golden/, rechecked before every session end.

    python <GithubMaster>/loadout/kits/test/golden/golden.snap/install.py <repo>

Copies golden_snap.py and kits/hookkit.py to .claude/hooks/, installs the gate and adds `golden_snap.py check` to its check list
(config/checks.txt, protected from edits by sessions) and registers tests/golden/* as new files sessions may add.
Silent while tests/golden/ holds nothing. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "golden_snap.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")
    # through the gate's own install: a line in the list alone never runs, nothing at session end reads it (live, 2026-12-11)
    settings_merge.piece(settings_merge.find_piece("gate.base") / "install.py").install(
        repo, ["python -S -B .claude/hooks/golden_snap.py check"], by="golden.snap")
    settings_merge.allow_new(repo, ["tests/golden/*"], "golden.snap")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("golden.snap installed")
