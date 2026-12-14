"""handoff.redact: masks secret-looking keys in a handoff before it is kept.

The hook itself is handoff_redact.py beside this file, built on loadout/kits/hookkit.py; its selftest is the proof.

    python -B install.py <repo>          copies handoff_redact.py and hookkit.py to .claude/hooks/, wires the Stop hook
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "handoff_redact.py", {"Stop": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("handoff.redact installed")
