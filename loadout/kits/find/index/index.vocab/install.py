"""index.vocab: card 198. Installs index_vocab.py as a Stop hook (with hookkit.py beside it).

    python -B install.py <repo>      copies index_vocab.py and hookkit.py to .claude/hooks/, wires Stop; safe to run twice
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, Path(repo), "index_vocab.py", {"Stop": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("index.vocab installed")
