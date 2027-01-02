"""Install the crewAI task guardrail (claims_crew.py): a task's "tests pass" needs a passing run in that task.

    python <GithubMaster>/loadout/checks/claims/claims.crew/install.py <repo>
    python install.py --selftest

Copies claims_crew.py, claims_tests.py (the judge; not wired as a hook by this) and kits/hookkit.py to .claude/hooks/
and prints the two lines a crew adds. No hook is wired and no settings change. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

USE = 'sys.path.insert(0, ".claude/hooks"); from claims_crew import guardrail\nTask(..., guardrail=guardrail)'


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "claims_crew.py")
    settings_merge.place(HERE.parent / "claims.tests", repo, "claims_tests.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")


def selftest() -> int:
    import subprocess
    import tempfile

    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ["claims_crew.py", "claims_tests.py", "hookkit.py"]
        assert not (repo / ".claude" / "settings.json").exists()
        install(repo)                                                    # again: the same
        assert len(list(hooks.iterdir())) == 3
        ran = subprocess.run([sys.executable, "-S", "-B", str(hooks / "claims_crew.py"), "--selftest"], capture_output=True, text=True)
        assert ran.returncode == 0, ran.stdout + ran.stderr              # the installed copy stands on its own
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("claims.crew installed. In the crew:\n" + USE)
