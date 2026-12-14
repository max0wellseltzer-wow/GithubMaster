"""Install the falsify.cheap hook (falsify_cheap.py): names the failing tests from the last run, cheapest first.

    python <GithubMaster>/loadout/kits/test/falsify/falsify.cheap/install.py <repo>

Copies falsify_cheap.py and hookkit.py to <repo>/.claude/hooks/ and wires it to PostToolUse (Edit|Write). Never blocks the session.
Its selftest is the proof: python -S -B falsify_cheap.py --selftest. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "falsify_cheap.py", {'PostToolUse': 'Edit|Write'}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("falsify.cheap installed")
