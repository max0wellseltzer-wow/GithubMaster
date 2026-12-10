"""cache.startfile: Warn once a file a session before an edit rewrites a file loaded at start.

Card 013: editing a start file rewrites the cached prefix; warns once a file a session, with the price. Measured: not measured. The script's docstring says why and what is not built.
The hook itself is cache_startfile.py beside this file, built on loadout/kits/hookkit.py; its selftest is the proof.

    python -B install.py <repo>          copies cache_startfile.py and hookkit.py to .claude/hooks/, wires the hooks
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "cache_startfile.py", {'PreToolUse': 'Edit|Write|MultiEdit|Bash'}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("cache.startfile installed")
