"""The bookkeeping of a haiku-first ladder: each attempt is recorded, a failed grade names the next rung, the sum is shown.

    python <GithubMaster>/loadout/kits/find/route/route.ladder/install.py <repo>
    python .claude/hooks/ladder.py try|sum ...

Card 048. Rests on ticket 16, items 34 and 36. Why: a cheap model may take a whole task and a dearer one only what
failed, never a switch inside a session. Adds one script to .claude/hooks/. Cost every session: 0 at start. Core only:
it starts no session and grades nothing; the caller runs each rung and reports pass or fail and the cost. The sum is
printed against the top model alone and the piece says DEAD past 10 tasks if it is dearer. Measured: not measured.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "ladder.py")


def selftest() -> int:
    repo = Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad = [] if (repo / ".claude" / "hooks" / "ladder.py").is_file() else ["script not copied"]
    ran = subprocess.run([sys.executable, "-S", "-B", str(HERE / "ladder.py"), "--selftest"], capture_output=True, text=True)
    bad += [] if ran.returncode == 0 else ["script selftest failed: " + ran.stdout[-200:]]
    for item in bad:
        print("  " + item)
    print("route.ladder FAILED" if bad else "route.ladder OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.ladder installed")
