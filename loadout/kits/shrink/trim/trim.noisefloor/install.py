"""trim.noisefloor: copies noisefloor.py and trim.quiet's trim_quiet.py to .claude/hooks/, where a person runs the check.
Card 225 of breed batch 03; bred from trim.quiet x noise-floor-run (a saving counts only past the run-to-run gap).

    python <GithubMaster>/loadout/kits/shrink/trim/trim.noisefloor/install.py <repo>

Then: python -S -B .claude/hooks/noisefloor.py trim.quiet <untrimmed run A> <untrimmed run B>. The verdict is "real" or
"noise"; only trim.quiet is replayed here. Nothing is wired to a hook and no settings are written.
Cost every session: 0 at start. Measured: not measured. Safe to run again. The script's --selftest is the proof.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "noisefloor.py")
    settings_merge.place(settings_merge.find_piece("trim.quiet"), Path(repo), "trim_quiet.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("trim.noisefloor installed")
