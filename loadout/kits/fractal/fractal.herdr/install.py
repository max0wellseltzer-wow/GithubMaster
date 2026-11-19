"""Let a lead hand one subtree of the fractal to a herdr helper and read one card back.

    python <GithubMaster>/loadout/kits/fractal/fractal.herdr/install.py <repo>

Copies fractal_helper.py to .claude/hooks/ (its docstring is the manual). No hook, so no cost per turn or
per command. Needs fractal.base (the cards) and, to start helpers, herdr-core's `hc`; with herdr.verbs
installed the line it prints is one that guard allows. scratch/briefs and scratch/reports hold what it
writes. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    hooks = repo / ".claude" / "hooks"
    hooks.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "fractal_helper.py", hooks / "fractal_helper.py")
    if not (hooks / "fractal.py").is_file():
        shutil.copyfile(HERE.parent / "fractal.base" / "fractal.py", hooks / "fractal.py")


if __name__ == "__main__":
    install(Path(sys.argv[1]))
    print("fractal.herdr installed")
