"""compact.young: A PreCompact text names the tool outputs never referred to again as droppable.

Card 040, bred from far parent `corbage` (prior art: Pichay). Why: a compaction keeps what the summary writer guesses
matters; the transcript shows which outputs were never used again. Hooks cannot remove anything from a live context:
this acts only when a compaction happens. Cost every session: runs at compaction only.
Measured: not measured (it dies if tokens after compaction are no fewer than with compact.base).

    python <GithubMaster>/loadout/kits/remember/compact/compact.young/install.py <repo>      copies compact_young.py to .claude/hooks/compact_young.py and
hookkit.py, wires the hook; safe to run again
    python -B compact_young.py --selftest      must print OK
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "compact_young.py", {'PreCompact': ''}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("compact.young installed")
