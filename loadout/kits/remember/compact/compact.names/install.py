"""compact.names: a hook that the 30 most-used identifiers before a compaction, so the summary keeps them.

    python -B <GithubMaster>/loadout/kits/remember/compact/compact.names/install.py <repo>

Copies compact_names.py and hookkit.py to .claude/hooks/ and wires PreCompact to run it with --hook. Its selftest is the proof:
python -S -B compact_names.py --selftest. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "compact_names.py", {"PreCompact": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("compact.names installed")
