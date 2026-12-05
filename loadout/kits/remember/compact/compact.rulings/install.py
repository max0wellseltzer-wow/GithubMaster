"""After a compaction, give back the owner's own rulings (never, always, only, must, don't) from his last 30 prompts, word for word.

    python <GithubMaster>/loadout/kits/remember/compact/compact.rulings/install.py <repo>

SessionStart, source compact only. Copies compact_rulings.py and kits/hookkit.py to .claude/hooks/ and wires the hook.
Nothing at start-up; after a compaction at most 1500 bytes once. Origin: Forge (max0wellseltzer-wow/forge),
forge/pieces/keep.py; Forge sources S130 S144 S155 S156 S157 S444 S270. The hook's docstring says what it does.
Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "compact_rulings.py", {"SessionStart": "compact"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("compact.rulings installed")
