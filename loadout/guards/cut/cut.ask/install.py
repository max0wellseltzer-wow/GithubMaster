"""Install cut.ask (cut_ask.py): an edit that cuts a large part of an existing file, or weakens a test, is put to
the owner at Claude Code's permission prompt, with a warning in alarm emojis.

    python <GithubMaster>/loadout/guards/cut/cut.ask/install.py <repo>
    python install.py --selftest

Why: a session that reads a request too widely can make things worse while meaning well, by deleting most of a file
to "simplify" it or by getting a failing test to pass with a skip, a deleted assert or a deleted test file. Max,
2026-11-30: "we need an anti 'sabotage' code for our crazy claude sessions who are smarter then me but are overly
interpretive and wrong sometimes", then "sometimes big chunks of code have to go so just give the warning message
lots of alert emojis and proceed with putting it into the hands of the user".

Copies cut_ask.py and kits/hookkit.py to .claude/hooks/ and adds it as a UserPromptSubmit hook (reads `cut: ok`)
and a PreToolUse hook on Write, Edit, MultiEdit and the shell tools. Cost every session: nothing read at start; one hook run
per prompt and per matching tool call, no output while nothing is cut. Measured: not measured. Stacks on anything.
Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "cut_ask.py", {"UserPromptSubmit": "", "PreToolUse": "Write|Edit|MultiEdit|Bash|PowerShell|Monitor"})


def selftest() -> int:
    import json
    import tempfile
    want = ['.claude/hooks/cut_ask.py', '.claude/hooks/hookkit.py', '.claude/settings.json']
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        def tree() -> dict:
            return {p.relative_to(repo).as_posix(): p.read_bytes() for p in sorted(repo.rglob("*")) if p.is_file()}
        before = set(tree())
        install(repo)
        made = tree()
        assert sorted(set(made) - before) == sorted(set(want) - before), sorted(made)
        assert (repo / ".claude" / "hooks" / 'cut_ask.py').read_text(encoding="utf-8") == (HERE / 'cut_ask.py').read_text(encoding="utf-8")
        hooks = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
        assert 'cut_ask.py' in json.dumps(hooks), hooks
        install(repo)
        assert tree() == made, "a second run changed something"
        ghost = repo / "ghost-dir"
        try:
            install(ghost)
        except SystemExit as stop:
            assert str(stop.code).startswith("REFUSED"), stop.code
        else:
            raise AssertionError("a path that is no folder was not refused")
        assert not ghost.exists() and tree() == made
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("cut.ask installed")
