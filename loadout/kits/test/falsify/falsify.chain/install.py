"""Install the falsify.chain script (falsify_chain.py): prints the gap queue, falsifier-backed gaps first.

    python <GithubMaster>/loadout/kits/test/falsify/falsify.chain/install.py <repo>

Copies falsify_chain.py to <repo>/.claude/hooks/. Adds nothing to settings: the script is run on demand. Its selftest is the proof:
`python -S -B falsify_chain.py --selftest`. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "falsify_chain.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("falsify.chain installed")
