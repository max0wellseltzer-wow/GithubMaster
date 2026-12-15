"""route.tierbook: keeps one book of measured rows (job, model, effort, cost, passed) and answers a job with the cheapest setting that passed.

Card 177, bred from agent-model-effort-ladder x route.helpcost (crossover): the ladder is the method and helpcost holds
the prices; the child keeps one book of measured rows and answers from it.

    python -B install.py <repo>          adds tierbook.py and hookkit.py to .claude/hooks/; safe to run twice
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works

Adds: tierbook.py and hookkit.py in .claude/hooks/. No hook is wired, so nothing runs at session start.
Cost every session: 0 at start; disk only. Measured: not measured.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "tierbook.py")
    settings_merge.place(G / "kits", Path(repo), "hookkit.py")


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    subprocess.run(["git", "init", "-q", str(repo)], capture_output=True)
    install(repo)
    install(repo)
    hooks = repo / ".claude" / "hooks"
    bad += ["tierbook.py was not copied"] * (not (hooks / "tierbook.py").is_file())
    bad += ["hookkit.py was not copied"] * (not (hooks / "hookkit.py").is_file())
    ran = subprocess.run([sys.executable, "-S", "-B", str(hooks / "tierbook.py"), "--selftest"], capture_output=True, text=True)
    bad += [f"installed copy failed: {ran.stdout.strip()[-120:]}"] * (ran.returncode != 0)
    print("  " + "\n  ".join(bad) if bad else "", end="")
    print("ROUTE TIERBOOK INSTALL FAILED" if bad else "ROUTE TIERBOOK INSTALL OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.tierbook installed")
