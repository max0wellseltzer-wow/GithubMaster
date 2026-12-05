"""Install the doctor at session start: a workspace says for itself when one of its pieces is not working.

    python <GithubMaster>/loadout/checks/doctor/doctor.base/install.py <repo>
    python install.py --selftest

One SessionStart hook that runs loadout/doctorGHM.py --start on the workspace. It prints nothing while every
piece is present, current and running, so it costs a session no context then; a fault is one line each
(what the lines mean: the docstring of loadout/doctorGHM.py), told to one session and not again to the next
ones until a day has passed. It never blocks a session from starting.
Nothing is copied into the workspace: the hook runs the doctor where GithubMaster keeps it, at the path this
installer was run from, because the doctor compares the workspace with GithubMaster and is nothing without it.
Stacks on anything. In GithubMaster's own settings the hook names the doctor under $CLAUDE_PROJECT_DIR, so a
clone of GithubMaster on another PC or in the cloud runs it too (settings_merge.start_hook).
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    settings_merge.unhook(repo, "stacks/doctorGHM.py")      # its own hook from before the doctor moved to loadout/
    settings_merge.start_hook(repo, G / "doctorGHM.py")


def selftest() -> int:
    import tempfile

    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        assert [p.relative_to(repo).as_posix() for p in repo.rglob("*") if p.is_file()] == [".claude/settings.json"]
        settings = (repo / ".claude" / "settings.json").read_text(encoding="utf-8")
        assert settings.count("doctorGHM.py") == 1 and "SessionStart" in settings and "--start" in settings, settings
        install(repo)
        assert (repo / ".claude" / "settings.json").read_text(encoding="utf-8") == settings
        try:
            install(repo / "ghost")
        except SystemExit as e:
            assert str(e).startswith("REFUSED"), e
        else:
            raise AssertionError("a path that is no folder was not refused")
        assert not (repo / "ghost").exists()
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("doctor.base installed")
