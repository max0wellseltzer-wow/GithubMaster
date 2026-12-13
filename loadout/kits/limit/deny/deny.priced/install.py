"""deny.priced: copies priced.py to .claude/hooks/, where a person runs it over a repo's transcripts.
Card 224 of breed batch 03; bred from tools.unused x hook-cost-ledger (price each tool by schema bytes per call made).

    python <GithubMaster>/loadout/kits/limit/deny/deny.priced/install.py <repo>

Then: python -S -B .claude/hooks/priced.py <transcripts folder> --write <file>, and the file's names are merged into the
repo's deny list (deny.tools or settings_merge.merge). priced.py writes no settings. Where a transcript carries no
tool schema the table counts the name's bytes only, and says so. Cost every session: 0 at start; the list only shrinks
the start. Measured: not measured. Safe to run again. The script's --selftest is the proof.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "priced.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("deny.priced installed")
