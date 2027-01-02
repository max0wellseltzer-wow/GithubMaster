"""Install the task proof ledger (proof_ledger.py): "task N is done" is said only with a test run on record for it.

    python <GithubMaster>/loadout/checks/claims/claims.ledger/install.py <repo>
    python install.py --selftest

Copies proof_ledger.py, claims.tests' claims_tests.py (its patterns for what a test run printed) and kits/hookkit.py
to .claude/hooks/ and adds a Stop, SubagentStop and SubagentHandback hook. Record a task's run with
`python .claude/hooks/proof_ledger.py run N -- <test command>`. No tokens unless it blocks. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

EVENTS = {"Stop": "", "SubagentStop": "", "PreToolUse": "SubagentHandback"}


def install(repo: Path) -> None:
    settings_merge.place(HERE.parent / "claims.tests", repo, "claims_tests.py")
    settings_merge.kit(HERE, repo, "proof_ledger.py", EVENTS)


def selftest() -> int:
    import subprocess
    import tempfile

    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ["claims_tests.py", "hookkit.py", "proof_ledger.py"]
        settings = (repo / ".claude" / "settings.json").read_text(encoding="utf-8")
        assert settings.count("hooks/proof_ledger.py") == 3 and '"Stop"' in settings, settings
        done = subprocess.run([sys.executable, "-S", "-B", str(hooks / "proof_ledger.py"), "list"], cwd=repo,
                              capture_output=True, text=True)
        assert done.returncode == 0 and "no task recorded" in done.stdout, done.stderr    # the copy runs from its folder
        install(repo)
        assert (repo / ".claude" / "settings.json").read_text(encoding="utf-8") == settings
        try:
            install(repo / "ghost")
        except SystemExit as e:
            assert str(e).startswith("REFUSED"), e
        else:
            raise AssertionError("a path that is no folder was not refused")
        assert not (repo / "ghost").exists()
    print("claims.ledger selftest OK")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("claims.ledger installed")
