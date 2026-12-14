"""Lines up two handoffs and marks only the lines that have no mate in the other.

    python <GithubMaster>/loadout/kits/remember/packet/packet.pair/install.py <repo>
    python .claude/hooks/pair.py A B

Card 055. Rests on far parent raiff. Why: where two independent handoffs (one by code, one by a small model) disagree
is where the next session should look. Core only: it lines two files up by shared words and numbers; making the second
handoff is the caller's, and costs what it costs, printed. Cost every session: 0 at start; one script run. Floor: a
planted false line shows as a disagreement, 8 of 10. Measured: not measured.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "pair.py")


def selftest() -> int:
    repo = Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad = [] if (repo / ".claude" / "hooks" / "pair.py").is_file() else ["script not copied"]
    ran = subprocess.run([sys.executable, "-S", "-B", str(HERE / "pair.py"), "--selftest"], capture_output=True, text=True)
    bad += [] if ran.returncode == 0 else ["script selftest failed: " + ran.stdout[-200:]]
    for item in bad:
        print("  " + item)
    print("packet.pair FAILED" if bad else "packet.pair OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("packet.pair installed")
