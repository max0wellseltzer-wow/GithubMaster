"""spend.tags: Cost per prompt tag and the META share, from turns.csv.

    python <GithubMaster>/loadout/kits/limit/spend/spend.tags/install.py <repo>
    python install.py --selftest

Copies tags.py to <repo>/.claude/hooks/; no hook is wired. `python .claude/hooks/tags.py` prints the tokens and share
of each tag (META, WORK, -) in scratch/spend/turns.csv (spend.perturn writes it) and the META share of the bill.
Why: card 122 (budget.bill x turn-cost-by-tag): META cost shows as a share of the bill. Cost every session: nothing
at start, no hook; one script run when asked. Measured: not measured. Stacks on anything. Safe to run again.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "tags.py")


def selftest() -> int:
    repo, bad = Path(tempfile.mkdtemp()), []
    install(repo)
    install(repo)
    bad += ["tags.py not copied"] * (not (repo / ".claude" / "hooks" / "tags.py").is_file())
    run = subprocess.run([sys.executable, "-S", "-B", str(HERE / "tags.py"), "--selftest"], capture_output=True, text=True)
    bad += ["script selftest failed"] * (run.returncode != 0 or "spend.tags OK" not in run.stdout)
    for item in bad:
        print("  " + item)
    print("spend.tags FAILED" if bad else "spend.tags OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("spend.tags installed")
