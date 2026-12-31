"""trim.jsonkeys: a big JSON answer from a connected app (MCP) becomes its key skeleton, with the whole kept in the git folder.

    python -B install.py <repo>

Card 232, bred from trim.novel x tools.codemode. The hook is trim_jsonkeys.py beside this file, built on
loadout/kits/hookkit.py; its selftest is the proof (python -B trim_jsonkeys.py --selftest). Adds one PostToolUse hook on
mcp__.* (json.skeleton does the shell). Changes what the session reads, never what runs. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "trim_jsonkeys.py", {"PostToolUse": "mcp__.*"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("trim.jsonkeys installed")
