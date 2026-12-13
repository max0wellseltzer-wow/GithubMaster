"""cache.mcporder: Says once when the key order of the MCP server and settings files changes, since a reorder rewrites the prompt prefix.

    python -B install.py <repo>          copies cache_mcporder.py and hookkit.py to .claude/hooks/, wires SessionStart
    python -B cache_mcporder.py --selftest   the proof; exit 0 means it works

Why: card 153 (bred from `cache.lint` x `json.skeleton`). Cost every session: 0 at start unless changed. Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

SCRIPT = "cache_mcporder.py"


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, SCRIPT, {"SessionStart": ""}, "--hook")



if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("cache.mcporder installed")
