"""trim.search: Replaces a search repeated with a byte-identical result with one line.

Card 034 (ticket 16, item 21). The hook is trim_search.py beside this file, built on loadout/kits/hookkit.py; its
selftest is the proof. Cost every session: one hook run a tool call. Measured: not measured.

    python -B install.py <repo>          copies trim_search.py and hookkit.py to .claude/hooks/,
                                         wires PostToolUse (Grep|Glob|Bash|PowerShell) and SessionStart (compact|clear)
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "trim_search.py", {'PostToolUse': 'Grep|Glob|Bash|PowerShell', 'SessionStart': 'compact|clear'}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("trim.search installed")
