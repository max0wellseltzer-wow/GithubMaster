"""Install the proof line (claims_receipt.py): "tests pass" in a note that a later session can check.

    python <GithubMaster>/loadout/checks/claims/claims.receipt/install.py <repo>
    python install.py --selftest

Copies claims_receipt.py, claims_tests.py (its judge of a test run) and kits/hookkit.py to .claude/hooks/. It wires no
hook and costs nothing until run:  python .claude/hooks/claims_receipt.py run --note HANDOFF.md -- <the test command>
Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(LOADOUT))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "claims_receipt.py")
    settings_merge.place(HERE.parent / "claims.tests", repo, "claims_tests.py")
    settings_merge.place(LOADOUT / "kits", repo, "hookkit.py")


def selftest() -> int:
    import subprocess
    import tempfile

    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        hooks = repo / ".claude" / "hooks"
        install(repo)                                                    # again: the same, not doubled
        assert sorted(p.name for p in hooks.iterdir()) == ["claims_receipt.py", "claims_tests.py", "hookkit.py"]
        assert not (repo / ".claude" / "settings.json").exists()
        ran = subprocess.run([sys.executable, "-S", "-B", str(hooks / "claims_receipt.py"), "check", "no-such.md"], cwd=repo,
                             capture_output=True, text=True)
        assert ran.returncode == 1 and "cannot read" in ran.stdout, ran.stderr      # the copy runs with what lies beside it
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
    print("claims.receipt installed")
