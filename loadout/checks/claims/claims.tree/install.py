"""Install claims.tree (claims_tree.py): "tests pass" is judged by a hash of the files the last test run saw.

    python <GithubMaster>/loadout/checks/claims/claims.tree/install.py <repo>
    python install.py --selftest

Use it instead of claims.tests, not beside it: it holds that check's whole judgement, and claims.tests wired next to it
still sends back its own false alarms. Copies claims_tree.py, claims_tests.py (read, not wired) and kits/hookkit.py to
.claude/hooks/ and adds claims_tree.py after each Bash or PowerShell command, at Stop, SubagentStop and
SubagentHandback. No tokens unless it blocks, and then once; one process per shell command, which does nothing unless
the command runs tests. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE.parent / "claims.tests", repo, "claims_tests.py")
    settings_merge.kit(HERE, repo, "claims_tree.py", {"PostToolUse": "Bash|PowerShell", "Stop": "", "SubagentStop": "",
                                                      "PreToolUse": "SubagentHandback"})


def selftest() -> int:
    import json
    import subprocess
    import tempfile

    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ["claims_tests.py", "claims_tree.py", "hookkit.py"]
        settings = (repo / ".claude" / "settings.json").read_text(encoding="utf-8")
        assert settings.count("hooks/claims_tree.py") == 4 and "hooks/claims_tests.py" not in settings, settings
        install(repo)
        assert (repo / ".claude" / "settings.json").read_text(encoding="utf-8") == settings
        done = subprocess.run([sys.executable, "-S", "-B", str(hooks / "claims_tree.py")], input=json.dumps({"hook_event_name": "Stop"}),
                              capture_output=True, text=True, cwd=repo)          # the installed copy imports its neighbours
        assert (done.returncode, done.stdout, done.stderr) == (0, "", ""), done
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("claims.tree installed")
