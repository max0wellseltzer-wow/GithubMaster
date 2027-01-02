"""Install guard.downhill (guard_downhill.py): an edit that loosens a linter, type checker or coverage config is
refused once, then put to the owner.

    python <GithubMaster>/loadout/guards/guard/guard.downhill/install.py <repo>
    python install.py --selftest

Why: a session told to make the checks green can change the checks instead of the code. Edits that tighten, or change
something else in the file, pass without a word.

Copies guard_downhill.py and kits/hookkit.py to .claude/hooks/ and adds it as a UserPromptSubmit hook (reads
`loosen: ok`) and a PreToolUse hook on Write, Edit, MultiEdit and the shell tools. Cost every session: nothing read at
start; one hook run per prompt and per matching tool call, no output while nothing is loosened. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "guard_downhill.py",
                       {"UserPromptSubmit": "", "PreToolUse": "Write|Edit|MultiEdit|Bash|PowerShell|Monitor"})


def selftest() -> int:
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        copied, settings = repo / ".claude" / "hooks" / "guard_downhill.py", repo / ".claude" / "settings.json"
        assert copied.read_bytes() == (HERE / "guard_downhill.py").read_bytes() and (copied.parent / "hookkit.py").is_file()
        once = settings.read_text(encoding="utf-8")
        assert "guard_downhill.py" in json.dumps(json.loads(once)["hooks"])
        install(repo)
        assert settings.read_text(encoding="utf-8") == once, "a second run changed the settings"
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("guard.downhill installed")
