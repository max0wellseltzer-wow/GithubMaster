"""cache.fence: warns when an Edit or Write changes a start file above its `<!-- volatile below -->` marker.

    python <GithubMaster>/loadout/kits/limit/cache/cache.fence/install.py <repo>

Copies cache_fence.py and kits/hookkit.py to .claude/hooks/ and wires one PreToolUse hook on Edit|Write. It adds one
warning line only for a file that holds the marker and only for an edit above it. Cost every session: 0 at start,
one hook run per Edit or Write. Measured: not measured. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "cache_fence.py", {"PreToolUse": "Edit|Write"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("cache.fence installed")
