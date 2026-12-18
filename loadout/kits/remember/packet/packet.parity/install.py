"""A note ends with one code-made line (decisions, number sum, negations) that `check` recomputes.

    python <GithubMaster>/loadout/kits/remember/packet/packet.parity/install.py <repo>
    python .claude/hooks/parity.py make|check FILE

Card 056. Rests on far parent surity and Max's write-up (one flipped decision). Why: a reader cannot tell it misread a
compressed note; a flipped negation or a changed number changes the line. Cost every session: 0 at start; one line a
note. Floor: a flipped negation or a changed number is caught, 20 of 20. Dies if the line costs more tokens than sutra
saved. Measured: not measured.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "parity.py")


def selftest() -> int:
    repo = Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad = [] if (repo / ".claude" / "hooks" / "parity.py").is_file() else ["script not copied"]
    ran = subprocess.run([sys.executable, "-S", "-B", str(HERE / "parity.py"), "--selftest"], capture_output=True, text=True)
    bad += [] if ran.returncode == 0 else ["script selftest failed: " + ran.stdout[-200:]]
    for item in bad:
        print("  " + item)
    print("packet.parity FAILED" if bad else "packet.parity OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("packet.parity installed")
