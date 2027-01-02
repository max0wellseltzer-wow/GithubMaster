"""ghost.rerun: rerun the tests as they were against the code as it is (ghost_rerun.py).

    python <GithubMaster>/loadout/checks/ghost/ghost.rerun/install.py <repo>
    python install.py --selftest

Copies ghost_rerun.py to .claude/hooks/. Wires no hook and adds no check, as it needs the repo's own test command:
run `python -B .claude/hooks/ghost_rerun.py -- <test command>` when tests are green and test files changed.
Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "ghost_rerun.py")


def selftest() -> int:
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        install(repo)
        assert (repo / ".claude" / "hooks" / "ghost_rerun.py").read_bytes() == (HERE / "ghost_rerun.py").read_bytes()
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("ghost.rerun installed")
