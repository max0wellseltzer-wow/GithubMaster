"""packet.scar: logs each failed shell command and its first error line; the next session is shown the last five.

The hook itself is packet_scar.py beside this file, built on loadout/kits/hookkit.py; its selftest is the proof.

    python -B install.py <repo>          copies packet_scar.py and hookkit.py to .claude/hooks/, wires PostToolUse and SessionStart
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "packet_scar.py", {"PostToolUse": "Bash", "SessionStart": "startup|clear"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("packet.scar installed")
