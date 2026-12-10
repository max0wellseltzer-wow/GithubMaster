"""Refuse a Read of a file part whose bytes are unchanged since this session last read it (and no compaction since).

    python <GithubMaster>/loadout/kits/find/reads/reads.hash/install.py <repo>

PreToolUse on Read. Copies reads_hash.py and kits/hookkit.py to .claude/hooks/ and wires the hook. State (a hash per
file part and session) lives in the git folder, never tracked. Origin: Forge (max0wellseltzer-wow/forge), forge/pieces/reread.py;
Forge sources S060 S062 S017 S180 S067 S183 S174. The hook's docstring says what it does and costs. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "reads_hash.py", {"PreToolUse": "Read"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("reads.hash installed")
