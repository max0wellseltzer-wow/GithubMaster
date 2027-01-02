"""Install the fix-claim check (claims_red.py): "fixed" is not said without a command that failed before and passes after.

    python <GithubMaster>/loadout/checks/claims/claims.red/install.py <repo>
    python install.py --selftest

Copies claims_red.py, claims_tests.py (it reads a run's result with it; not wired by this) and kits/hookkit.py to
.claude/hooks/ and adds claims_red.py as a Stop, SubagentStop and SubagentHandback hook. No tokens unless it blocks.
Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "claims_red.py", {"Stop": "", "SubagentStop": "", "PreToolUse": "SubagentHandback"})
    settings_merge.place(HERE.parent / "claims.tests", repo, "claims_tests.py")


def selftest() -> int:
    import subprocess
    import tempfile

    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ["claims_red.py", "claims_tests.py", "hookkit.py"]
        settings = (repo / ".claude" / "settings.json").read_text(encoding="utf-8")
        assert settings.count("hooks/claims_red.py") == 3 and "hooks/claims_tests.py" not in settings, settings
        install(repo)                                                    # again: the same, not doubled
        assert (repo / ".claude" / "settings.json").read_text(encoding="utf-8") == settings
        ran = subprocess.run([sys.executable, "-S", "-B", str(hooks / "claims_red.py"), "--selftest"], capture_output=True, text=True)
        assert ran.returncode == 0, ran.stdout + ran.stderr              # the installed copy stands on its own
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("claims.red installed")
