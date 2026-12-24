"""Install the doctor at session start: a workspace says for itself when one of its pieces is not working.

    python <GithubMaster>/loadout/checks/doctor/doctor.base/install.py <repo>
    python install.py --selftest

One SessionStart hook that runs loadout/doctorGHM.py --start on the workspace. It prints nothing while every
piece is present, current and running, so it costs a session no context then; a fault is one line each
(what the lines mean: the docstring of loadout/doctorGHM.py), told to one session and not again to the next
ones until a day has passed. It never blocks a session from starting. A fault `ghm fix` mends (a piece missing or
broken, in a workspace that records its stack or preset) it has ghm fix repair, then says so in one line
(doctorGHM.start_fix(): at most 30 s, and only when there is such a fault).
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
    """Installed into a throwaway git repo: one SessionStart hook that names the doctor where GithubMaster keeps it,
    nothing copied in, an old stacks/ hook retired, another piece's hook left first, a second install changes nothing."""
    import json
    import subprocess
    import tempfile

    bad = []
    tree = lambda repo: {p.relative_to(repo).as_posix(): p.read_bytes() for p in repo.rglob("*")
                         if p.is_file() and ".git" not in p.relative_to(repo).parts}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "repo"
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        other = {"hooks": [{"type": "command", "command": "python other.py", "timeout": 1800}]}
        old = {"hooks": [{"type": "command", "command": 'python -B "C:/GithubMaster/stacks/doctorGHM.py" --start "$CLAUDE_PROJECT_DIR"'}]}
        (repo / ".claude").mkdir()
        (repo / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"SessionStart": [other, old]}}), encoding="utf-8")
        install(repo)
        starts = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["SessionStart"]
        want = f'python -B "{(G / "doctorGHM.py").as_posix()}" --start "$CLAUDE_PROJECT_DIR"'
        commands = [hook["command"] for group in starts for hook in group["hooks"]]
        bad += ["the doctor's hook is not written as one hook naming GithubMaster's doctor"] * (commands.count(want) != 1)
        bad += ["the old stacks/doctorGHM.py hook was not retired"] * any("stacks/doctorGHM.py" in c for c in commands)
        bad += ["another piece's SessionStart hook was moved or changed"] * (starts[0] != other)
        bad += ["a file was copied into the workspace"] * (set(tree(repo)) != {".claude/settings.json"})
        before = tree(repo)
        install(repo)
        bad += ["a second install changed the workspace"] * (tree(repo) != before)
    for item in bad:
        print("  " + item)
    print("DOCTOR.BASE FAILED" if bad else "DOCTOR.BASE OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("doctor.base installed")
