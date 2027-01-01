"""Refuse Grep and Glob into generated folders (node_modules, .venv, dist, build ...) and Read of minified files and git objects.

    python <GithubMaster>/loadout/kits/limit/deny/deny.junk/install.py <repo>

PreToolUse on Read, Grep and Glob. Copies deny_junk.py and kits/hookkit.py to .claude/hooks/ and wires the hook.
GHM_JUNK_FOLDERS (comma list) in the environment replaces the folder names. Origin: Forge (max0wellseltzer-wow/forge),
forge/pieces/junk.py; Forge sources S553 S101 S123 S298 S100 S059 S052 S042. The hook's docstring says what it does
and costs. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "loadout")))
from plain_install import installer  # noqa: E402

install = installer(__file__, "deny_junk.py", {"PreToolUse": "Read|Grep|Glob"}, "--hook")


def selftest() -> int:
    return install.selftest()


if __name__ == "__main__":
    install.main(__doc__)
