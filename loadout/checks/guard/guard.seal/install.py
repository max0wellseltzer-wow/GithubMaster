"""guard.seal: the backstop behind the text guards: a session that changed config/checks.txt, twins-allowed.txt,
do-not-edit.txt or a file do-not-edit.txt names, by any route, is sent back at once and cannot stop (config_seal.py).

    python -B install.py <repo>          copies config_seal.py and hookkit.py to .claude/hooks/, wires PostToolUse and Stop
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "config_seal.py", {"PostToolUse": "Edit|Write|MultiEdit|NotebookEdit|Bash|PowerShell",
                                                      "Stop": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("guard.seal installed")
