"""Names one preset for a task from a table of rules, before the first request. No model.

    python <GithubMaster>/loadout/kits/reflex/route/route.dispatch/install.py <repo>
    python .claude/hooks/dispatch.py "<task>"      -> the preset and why

Card 047. Rests on its bred child, the preset dispatcher (a later tool change breaks the cache, S2). Why: picking the
wrong preset (a long-task preset on a typo, a short one on a migration) costs a session. Adds one script to
.claude/hooks/; no hook, no setting. Cost every session: 0 at start; one process when asked. Core only: the rules
are a fixed table over the task's words and the tracked-file count; the floor (the preset with the lowest ledger median)
is not read, so it never says "no row". Dies if its picks cost more than always using lean-long. Measured: not measured.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "dispatch.py")


def selftest() -> int:
    repo = Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad = [] if (repo / ".claude" / "hooks" / "dispatch.py").is_file() else ["script not copied"]
    ran = subprocess.run([sys.executable, "-S", "-B", str(HERE / "dispatch.py"), "--selftest"], capture_output=True, text=True)
    bad += [] if ran.returncode == 0 else ["script selftest failed: " + ran.stdout[-200:]]
    for item in bad:
        print("  " + item)
    print("route.dispatch FAILED" if bad else "route.dispatch OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.dispatch installed")
