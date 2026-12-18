"""spend.rates: checks that rates.json is under 30 days old (card 132).

    python <GithubMaster>/loadout/kits/limit/spend/spend.rates/install.py <repo>
    python <GithubMaster>/loadout/kits/limit/spend/spend.rates/install.py --selftest

Copies rates.py to <repo>/.claude/hooks/. It adds no hook and no settings, and writes no rates.json: the dated file is
Max's. Run `python -S -B .claude/hooks/rates.py check`: exit 1 when .claude/rates.json is older than 30 days or has no
date. Cost every session: 0 at start; one script run when called. Measured: not measured. Safe to run again.
"""

import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "rates.py")


def selftest() -> int:
    repo = Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad = ["rates.py not placed"] * (not (repo / ".claude" / "hooks" / "rates.py").is_file())
    bad += ["wrote settings it should not"] * (repo / ".claude" / "settings.json").exists()
    for item in bad:
        print("  " + item)
    print("spend.rates FAILED" if bad else "spend.rates OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("spend.rates installed")
