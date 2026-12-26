"""mite.base: copies mite.py, its bots and what they call to <repo>/.claude/hooks/: Haiku bots with one small job each.

    python -B install.py <repo>          safe to run twice. Nothing is wired: a bot runs when a session or a person calls it
mite_breed.py (the tournament) and mite_sheets.py (writes the questions from GithubMaster's own code) stay here.
Then there: python .claude/hooks/mite.py jobs
The scripts' own selftests are the proof: python -B mite.py --selftest, mite_jobs.py --selftest, mite_breed.py --selftest
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path, flags: list | tuple = ()) -> None:
    kits = next(p for p in HERE.parents if p.name == "kits")
    settings_merge.place(HERE, Path(repo), "mite.py", "mite_jobs.py", "mites.json")
    settings_merge.place(kits / "hive" / "bee" / "bee.base", Path(repo), "hive.py")
    settings_merge.place(kits, Path(repo), "hookkit.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__, ()), sys.argv[2:])
    print("mite.base installed")
