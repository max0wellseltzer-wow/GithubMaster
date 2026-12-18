"""spend.myth: Bytes and tokens of what loads at start versus on call.

    python <GithubMaster>/loadout/kits/limit/spend/spend.myth/install.py <repo>
    python install.py --selftest

Copies myth.py to <repo>/.claude/hooks/; no hook is wired. `python .claude/hooks/myth.py <path-or-skill-dir>` prints
the bytes and tokens (bytes/4) at start versus on call: a skill's name and description load at start, its body and
files on call. Why: card 123 (cost-myth-test x budget.count): a cost claim comes with a count. Cost every session:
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
    settings_merge.place(HERE, repo, "myth.py")


def selftest() -> int:
    repo, bad = Path(tempfile.mkdtemp()), []
    install(repo)
    install(repo)
    bad += ["myth.py not copied"] * (not (repo / ".claude" / "hooks" / "myth.py").is_file())
    run = subprocess.run([sys.executable, "-S", "-B", str(HERE / "myth.py"), "--selftest"], capture_output=True, text=True)
    bad += ["script selftest failed"] * (run.returncode != 0 or "spend.myth OK" not in run.stdout)
    for item in bad:
        print("  " + item)
    print("spend.myth FAILED" if bad else "spend.myth OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("spend.myth installed")
