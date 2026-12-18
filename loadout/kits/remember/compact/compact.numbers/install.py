"""compact.numbers: a hook that the numbers, paths and hashes a compaction summary lost.

    python -B <GithubMaster>/loadout/kits/remember/compact/compact.numbers/install.py <repo>

Copies compact_numbers.py and hookkit.py to .claude/hooks/ and wires SessionStart (compact) to run it with --hook. Its selftest is the proof:
python -S -B compact_numbers.py --selftest. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "compact_numbers.py", {"SessionStart": "compact"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("compact.numbers installed")
