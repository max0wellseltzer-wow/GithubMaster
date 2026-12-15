"""spend.bank: Counts log lines that record a token figure against lines that do not.

    python <GithubMaster>/loadout/kits/limit/spend/spend.bank/install.py <repo>
    python install.py --selftest

Copies bank.py to <repo>/.claude/hooks/; no hook is wired. `python .claude/hooks/bank.py <log>` prints how many
progress lines hold a token figure ('12k tokens', 'tokens: 800') and how many only record work.
Why: card 125 (token-bank-balance-check x budget.bill): a log shows which entries record budget. Cost every session:
nothing at start, no hook. Measured: not measured. Stacks on anything. Safe to run again.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "bank.py")


def selftest() -> int:
    repo, bad = Path(tempfile.mkdtemp()), []
    install(repo)
    install(repo)
    bad += ["bank.py not copied"] * (not (repo / ".claude" / "hooks" / "bank.py").is_file())
    run = subprocess.run([sys.executable, "-S", "-B", str(HERE / "bank.py"), "--selftest"], capture_output=True, text=True)
    bad += ["script selftest failed"] * (run.returncode != 0 or "spend.bank OK" not in run.stdout)
    for item in bad:
        print("  " + item)
    print("spend.bank FAILED" if bad else "spend.bank OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("spend.bank installed")
