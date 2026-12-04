"""budget.startgate: Fails when a preset's start bytes pass its json budget, through the bench's --startgate (card 011).


    python <GithubMaster>/loadout/kits/limit/budget/budget.startgate/install.py <repo>
    python install.py --selftest

Copies startgate.py to .claude/hooks/. Prints the line for config/checks.txt; Max adds it.
Cost every session: 0 at start, no hook wired. Measured: not measured. Safe to run again.
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> Path:
    repo = Path(repo).resolve()
    if not repo.is_dir():
        raise SystemExit(f"budget.startgate: {repo} is not a folder; nothing installed")
    dest = repo / ".claude" / "hooks" / "startgate.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "startgate.py", dest)
    return dest


def selftest() -> int:
    repo = Path(tempfile.mkdtemp())
    bad = []
    try:
        tool = install(repo)
        install(repo)
    except SystemExit as stop:
        print("  install refused: " + str(stop))
        return 1
    bad += ["script not installed"] * (not tool.is_file())
    done = subprocess.run([sys.executable, "-S", "-B", str(tool), "--selftest"], capture_output=True, text=True)
    bad += [f"installed copy's selftest failed: {done.stdout[-150:]}{done.stderr[-150:]}"] * (done.returncode != 0)
    bad += settings_merge.unmade_repo(Path(__file__))    # no repo, a flag or no folder: refused, nothing written
    for item in bad:
        print("  " + item)
    print("budget.startgate FAILED" if bad else "budget.startgate OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("budget.startgate installed" + "\nadd to config/checks.txt (Max does):\n  python -S -B .claude/hooks/startgate.py")
