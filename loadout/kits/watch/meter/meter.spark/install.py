"""meter.spark: the last 20 turns' cost in one line, META turns marked (card 135).

    python <GithubMaster>/loadout/kits/watch/meter/meter.spark/install.py <repo>
    python <GithubMaster>/loadout/kits/watch/meter/meter.spark/install.py --selftest

Copies spark.py to <repo>/.claude/hooks/. No hook, no settings. Run `python -S -B .claude/hooks/spark.py`. It reads
scratch/spend/turns.csv, which spend.perturn writes (install that piece beside it). Cost every session: 0 at start.
Measured: not measured. Safe to run again.
"""

import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "spark.py")


def selftest() -> int:
    repo = Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad = ["spark.py not placed"] * (not (repo / ".claude" / "hooks" / "spark.py").is_file())
    bad += ["wrote settings it should not"] * (repo / ".claude" / "settings.json").exists()
    for item in bad:
        print("  " + item)
    print("meter.spark FAILED" if bad else "meter.spark OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("meter.spark installed")
