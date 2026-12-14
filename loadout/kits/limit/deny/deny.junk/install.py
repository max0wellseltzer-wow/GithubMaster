"""Refuse Grep and Glob into generated folders (node_modules, .venv, dist, build ...) and Read of minified files and git objects.

    python <GithubMaster>/loadout/kits/limit/deny/deny.junk/install.py <repo>

PreToolUse on Read, Grep and Glob. Copies deny_junk.py and kits/hookkit.py to .claude/hooks/ and wires the hook.
GHM_JUNK_FOLDERS (comma list) in the environment replaces the folder names. Origin: Forge (max0wellseltzer-wow/forge),
forge/pieces/junk.py; Forge sources S553 S101 S123 S298 S100 S059 S052 S042. The hook's docstring says what it does
and costs. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "deny_junk.py", {"PreToolUse": "Read|Grep|Glob"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("deny.junk installed")
