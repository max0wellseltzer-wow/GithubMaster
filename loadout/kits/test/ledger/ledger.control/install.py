"""ledger.control: Prints the bench's verdict with a STALE or fresh mark on the control (card 010).


    python <GithubMaster>/loadout/kits/test/ledger/ledger.control/install.py <repo>
    python install.py --selftest

Copies control.py to .claude/hooks/. 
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
        raise SystemExit(f"ledger.control: {repo} is not a folder; nothing installed")
    dest = repo / ".claude" / "hooks" / "control.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "control.py", dest)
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
    nowhere = Path(tempfile.mkdtemp()) / "no-such-folder"
    try:
        install(nowhere)
        bad += ["install went on with a folder that is not there"]
    except SystemExit as stop:
        bad += ["install did not say it is not a folder, or made it"] * ("is not a folder" not in str(stop) or nowhere.exists())
    bad += settings_merge.unmade_repo(Path(__file__))    # no repo, a flag or no folder: refused, nothing written
    for item in bad:
        print("  " + item)
    print("ledger.control FAILED" if bad else "ledger.control OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("ledger.control installed" + "")
