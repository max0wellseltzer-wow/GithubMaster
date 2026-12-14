"""deny.widesearch: refuses a Grep or Glob that would return over 200 hits, and says how many it counted.

    python -B install.py <repo>

Card 230, bred from deny.base x reads.fence. The hook is deny_widesearch.py beside this file, built on
loadout/kits/hookkit.py; its selftest is the proof (python -B deny_widesearch.py --selftest). Adds one PreToolUse hook on
Grep|Glob. Changes what the session reads, never what runs. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "deny_widesearch.py", {"PreToolUse": "Grep|Glob"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("deny.widesearch installed")
