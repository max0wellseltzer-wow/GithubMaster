"""A shell command that prints again exactly what it printed last time gives the session one line, not the output.

    python <GithubMaster>/loadout/kits/shrink/trim/trim.same/install.py <repo>
    python install.py --selftest

Copies trim_same.py to .claude/hooks/ and adds it as a PostToolUse hook on Bash and PowerShell and as a SessionStart
and PreCompact hook (a compaction or /clear makes it forget, because the first copy is gone). It changes what the
session reads, never what runs. One hook process after every shell command; no tokens unless it acts, and then fewer.
Stacks on anything, trim.pointer included (its docstring says what the two do with one long repeated output).
Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/trim_same.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "trim_same.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "trim_same.py", dest)
    hook = [{"type": "command", "command": HOOK}]
    settings_merge.merge(repo, {
        "PostToolUse": [{"matcher": "Bash|PowerShell", "hooks": hook}],
        "SessionStart": [{"matcher": "compact|clear", "hooks": hook}],
        "PreCompact": [{"hooks": hook}],
    })


def selftest() -> int:
    import tempfile
    want = {
        '.claude/hooks/trim_same.py': 'S:trim_same.py',
        '.claude/settings.json': 'trim_same.py',
    }
    with tempfile.TemporaryDirectory() as tmp:
        ghost = Path(tmp) / "ghost"
        try:
            install(ghost)
        except SystemExit as e:
            assert str(e).startswith("REFUSED"), e
        else:
            raise AssertionError("a path that is no folder was not refused")
        assert not ghost.exists() and not list(Path(tmp).iterdir())   # nothing created
        repo = Path(tmp) / "repo"
        repo.mkdir()
        install(repo)
        made = sorted(p.relative_to(repo).as_posix() for p in repo.rglob("*") if p.is_file())
        assert made == sorted(want), made
        for rel, how in want.items():
            text = (repo / rel).read_bytes()
            if how.startswith(("S:", "K:")):
                src = (HERE if how[0] == "S" else settings_merge.LOADOUT / "kits") / how[2:]
                assert text == src.read_bytes() and text, rel
            else:
                assert how.encode() in text, (rel, how)
        before = {rel: (repo / rel).read_bytes() for rel in want}
        install(repo)   # again: same files, same bytes, nothing doubled
        after = sorted(p.relative_to(repo).as_posix() for p in repo.rglob("*") if p.is_file())
        assert after == made and {rel: (repo / rel).read_bytes() for rel in want} == before
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("trim.same installed")
