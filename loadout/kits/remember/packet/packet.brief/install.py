"""Counts a handoff against 600 tokens and fails it over, or without its closed/never words.

    python <GithubMaster>/loadout/kits/remember/packet/packet.brief/install.py <repo>
    python .claude/hooks/brief_check.py FILE      "<n> tokens: ok|FAIL (why)"

Card 051. Rests on language assignment 4 (14 of 14 against 12 of 14, Max's test). Why: a handoff held to 600 tokens by
code has a fixed price at a resume. Core only: front end over packet.handbrief, which writes the packet in that shape;
this is the checker. Tokens are bytes / 2.45, not the real counter. Cost every session: 0 at start; one script run when
called. Dies if session 2 costs more turns than with packet.state. Measured: not measured.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "brief_check.py")


def selftest() -> int:
    repo = Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad = [] if (repo / ".claude" / "hooks" / "brief_check.py").is_file() else ["script not copied"]
    ran = subprocess.run([sys.executable, "-S", "-B", str(HERE / "brief_check.py"), "--selftest"], capture_output=True, text=True)
    bad += [] if ran.returncode == 0 else ["script selftest failed: " + ran.stdout[-200:]]
    for item in bad:
        print("  " + item)
    print("packet.brief FAILED" if bad else "packet.brief OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("packet.brief installed")
