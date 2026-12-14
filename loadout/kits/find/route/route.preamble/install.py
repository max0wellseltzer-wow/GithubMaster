"""route.preamble: Puts the session's rules block once, at the top of each subagent brief that lacks it.

Card 163, bred from subagents.lean x subagent-preamble (grafting). Why: each worker needs the session's rules, and briefs
repeat them by hand or leave them out; one block, added once by the hook, covers both. Evidence: none yet; the card's
dies-if is the test. Cost every session: one hook run per Task spawn; at most 600 bytes added per spawn. The block's
text is preamble.txt, shipped as one generic line: the owner replaces it with the session's own rules. Core only: the
block is fixed text, not chosen per task. Measured: not measured.
The hook itself is route_preamble.py beside this file, built on loadout/kits/hookkit.py; its selftest is the proof.

    python -B install.py <repo>             copies route_preamble.py, preamble.txt and hookkit.py, wires the hook
    python -B install.py --selftest         must print OK and exit 0
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "preamble.txt")
    settings_merge.kit(HERE, repo, "route_preamble.py", {"PreToolUse": "Task"}, "--hook")


def selftest() -> int:
    repo = Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    hooks = repo / ".claude" / "hooks"
    bad = [] if (hooks / "route_preamble.py").is_file() and (hooks / "preamble.txt").is_file() else ["script not copied"]
    ran = subprocess.run([sys.executable, "-S", "-B", str(HERE / "route_preamble.py"), "--selftest"],
                         capture_output=True, text=True)
    bad += [] if ran.returncode == 0 else ["script selftest failed: " + ran.stdout[-200:]]
    for item in bad:
        print("  " + item)
    print("route.preamble FAILED" if bad else "route.preamble OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.preamble installed")
