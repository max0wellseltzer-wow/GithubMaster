"""reads.since: wires reads_since.py as a PreToolUse hook on Read, with hookkit beside it.
Card 223 of breed batch 03; bred from reads.once x trim.diff (a re-read of a changed file gets only the change).

    python <GithubMaster>/loadout/kits/find/reads/reads.since/install.py <repo>

The first read of a file passes whole; a re-read gets one line if unchanged, or a 3-line-context diff if changed.
Last texts are kept in the git folder (one copy per file read). Cost every session: one hook run per Read.
Measured: not measured. Safe to run again. The script's --selftest is the proof.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, Path(repo), "reads_since.py", {"PreToolUse": "Read"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("reads.since installed")
