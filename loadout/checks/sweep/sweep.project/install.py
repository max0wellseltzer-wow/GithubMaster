"""Install the stray-file check (stray_check.py): no new file outside the layout when a session ends.

    python <GithubMaster>/loadout/checks/sweep/sweep.project/install.py <repo>
    python install.py --selftest

Needs layout.project installed first: the sweep is its guard's, and without it would sweep nothing.
Adds one line to config/checks.txt (and the gate, if it is not there). Safe to run again.

On a workspace set up before checks were a kind, it retires the old Stop hook (stop_check.py): the
commands that file carried move to config/checks.txt, then the file and its hook are removed.
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
import settings_merge  # noqa: E402

OLD = ".claude/hooks/stop_check.py"


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    gate = settings_merge.piece(HERE.parents[1] / "gate" / "gate.base" / "install.py")
    gate.add(repo, HERE / "stray_check.py", "sweep.project", needs=("session_guard.py", "layout.project"))
    if (repo / OLD).is_file():
        line = re.search(r"^CHECKS: list\[str\] = (\[.*\])", (repo / OLD).read_text(encoding="utf-8"), re.M)
        gate.install(repo, json.loads(line.group(1)) if line else [], by="sweep.project, carried from stop_check.py")
        (repo / OLD).unlink()
        settings_merge.unhook(repo, "stop_check.py")


def selftest() -> int:
    """Installed into a throwaway git repo: refused without layout.project; with it, stray_check.py copied, its line in
    config/checks.txt, an old stop_check.py retired with its commands carried over, a second install changes nothing."""
    import subprocess
    import tempfile

    bad = []
    tree = lambda repo: {p.relative_to(repo).as_posix(): p.read_bytes() for p in repo.rglob("*")
                         if p.is_file() and ".git" not in p.relative_to(repo).parts}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "repo"
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        try:
            install(repo)
            bad.append("installed without layout.project")
        except SystemExit as refusal:
            bad += ["the refusal does not name layout.project"] * ("layout.project" not in str(refusal))
        bad += ["a refused install wrote files"] * bool(tree(repo))
        settings_merge.piece(HERE.parents[2] / "guards" / "layout" / "layout.project" / "install.py").install(repo)
        old = repo / OLD
        old.write_text('CHECKS: list[str] = ["python -m pytest -q"]\n', encoding="utf-8")
        settings_merge.merge(repo, {"Stop": [{"hooks": [{"type": "command", "command": f"python {OLD}"}]}]})
        install(repo)
        copied = repo / ".claude" / "hooks" / "stray_check.py"
        bad += ["stray_check.py was not copied"] * (not copied.is_file() or copied.read_bytes() != (HERE / "stray_check.py").read_bytes())
        checks = (repo / "config" / "checks.txt").read_text(encoding="utf-8") if (repo / "config" / "checks.txt").is_file() else ""
        bad += ["config/checks.txt has no line for stray_check.py"] * ("stray_check.py" not in checks)
        bad += ["stop_check.py's command was not carried to config/checks.txt"] * ("python -m pytest -q" not in checks)
        bad += ["stop_check.py or its Stop hook was left"] * (old.exists() or "stop_check.py" in (repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
        before = tree(repo)
        install(repo)
        bad += ["a second install changed the workspace"] * (tree(repo) != before)
        check = lambda: subprocess.run([sys.executable, "-S", "-B", str(copied)], cwd=repo, capture_output=True, text=True, encoding="utf-8")
        git = ["git", "-C", str(repo), "-c", "user.name=selftest", "-c", "user.email=selftest@localhost",
               "-c", "core.autocrlf=false", "-c", "core.safecrlf=false", "-c", "commit.gpgsign=false"]   # a hostile machine turns line ends and signing on
        subprocess.run([*git, "add", "--all"], check=True)                       # what the installers wrote is committed,
        subprocess.run([*git, "commit", "-q", "--no-verify", "-m", "installed"], check=True)   # as in a real workspace
        clean = check()
        bad += [f"the installed check fails a repo with no stray file: {clean.stdout.strip()[:200]}"] * (clean.returncode != 0)
        (repo / "stray.txt").write_text("x\n", encoding="utf-8")
        found = check()
        bad += ["the installed check did not name a stray file"] * (found.returncode != 1 or "stray.txt" not in found.stdout)
    for item in bad:
        print("  " + item)
    print("SWEEP.PROJECT FAILED" if bad else "SWEEP.PROJECT OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("sweep.project installed")
