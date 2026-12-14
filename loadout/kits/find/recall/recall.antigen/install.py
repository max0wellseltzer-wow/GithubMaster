"""recall.antigen: card 201. Installs recall_antigen.py as a PostToolUse hook on Bash (with hookkit.py beside it).

    python -B install.py <repo>      copies recall_antigen.py and hookkit.py to .claude/hooks/, wires PostToolUse Bash; safe to run twice
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, Path(repo), "recall_antigen.py", {"PostToolUse": "Bash"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("recall.antigen installed")
