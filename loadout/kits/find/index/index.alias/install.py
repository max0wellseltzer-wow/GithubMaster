"""index.alias: card 197. Installs alias.py beside index.finder's files; it needs index.finder installed first.

    python -B install.py <repo>      copies alias.py to .claude/hooks/; refuses before writing when index.finder is not there
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    if not (Path(repo) / ".claude" / "hooks" / "index_finder.py").is_file():
        raise SystemExit("REFUSED: index.finder is not installed in this repo (.claude/hooks/index_finder.py). Install it first.")
    settings_merge.place(HERE, Path(repo), "alias.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("index.alias installed")
