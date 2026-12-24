"""Prints the runs of the fable-lead against opus-alone question before they start, then writes its verdict as one line.

    python <GithubMaster>/loadout/kits/find/route/route.bargain/install.py <repo>
    python .claude/hooks/bargain.py plan|verdict ...

Card 049. Rests on Max's answer 1 in ticket 18. Why: is a lead on fable with haiku helpers cheaper than opus alone with
no drop in grade? Adds one script to .claude/hooks/. Cost every session: 0 at start; the runs it plans cost what they
cost, printed first. Core only: it starts no run; the numbers come from benchGHM.py --paired. Verdict is DEAD past half of
opus's cost or on a lower grade. Measured: not measured.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "bargain.py")


def selftest() -> int:
    repo = Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad = [] if (repo / ".claude" / "hooks" / "bargain.py").is_file() else ["script not copied"]
    ran = subprocess.run([sys.executable, "-S", "-B", str(HERE / "bargain.py"), "--selftest"], capture_output=True, text=True)
    bad += [] if ran.returncode == 0 else ["script selftest failed: " + ran.stdout[-200:]]
    for item in bad:
        print("  " + item)
    print("route.bargain FAILED" if bad else "route.bargain OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.bargain installed")
