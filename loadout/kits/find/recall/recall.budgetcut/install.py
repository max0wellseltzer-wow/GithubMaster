"""recall.budgetcut: copies budgetcut.py to .claude/hooks/, where a session or a person can run it.
Card 220 of breed batch 03; bred from recall.pack x ic-decay (pack by rule, rank by use per byte).

    python <GithubMaster>/loadout/kits/find/recall/recall.budgetcut/install.py <repo>

Nothing is wired to a hook: it runs when called (`python -S -B .claude/hooks/budgetcut.py --bytes N --notes DIR
--transcripts DIR`). Read only. Cost every session: 0 bytes at start, no hook, no settings written.
Measured: not measured (the card's comparison with recall.pack at 2000 bytes is not run here).
Safe to run again. The script's own --selftest is the proof.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "budgetcut.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("recall.budgetcut installed")
