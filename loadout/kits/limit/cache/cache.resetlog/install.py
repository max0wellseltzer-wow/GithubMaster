"""cache.resetlog: Logs the bytes of the start set before and after each compaction, to show what a compaction cost the cache.

    python -B install.py <repo>          copies cache_resetlog.py and hookkit.py to .claude/hooks/, wires PreCompact and SessionStart:compact
    python -B cache_resetlog.py --selftest   the proof; exit 0 means it works

Why: card 152 (bred from `cache.price` x `compact.probe`). Cost every session: 0 at start; two hook runs a compaction. Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

SCRIPT = "cache_resetlog.py"


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, SCRIPT, {"PreCompact": "", "SessionStart": "compact"}, "--hook")



if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("cache.resetlog installed")
