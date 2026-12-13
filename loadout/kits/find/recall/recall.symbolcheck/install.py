"""recall.symbolcheck: copies symbolcheck.py to .claude/hooks/, where a session or a person can run it.
Card 217 of breed batch 03; bred from recall.walk x memory.recipes (checks that a note's function names still exist).

    python <GithubMaster>/loadout/kits/find/recall/recall.symbolcheck/install.py <repo>

Nothing is wired to a hook: the script runs when called (`python -S -B .claude/hooks/symbolcheck.py <repo> <notes>`).
Cost every session: 0 bytes at start, no hook, no settings written. Measured: not measured.
Safe to run again. The script's own --selftest is the proof.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "symbolcheck.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("recall.symbolcheck installed")
