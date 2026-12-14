"""compact.flip: names a decision whose value changed between two compaction summaries (card 244).

    python -B <GithubMaster>/loadout/kits/remember/compact/compact.flip/install.py <repo>

Copies compact_flip.py and hookkit.py to .claude/hooks/ and adds one SessionStart hook for the compact source. The
script's own --selftest is the proof. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "compact_flip.py", {"SessionStart": "compact"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("compact.flip installed")
