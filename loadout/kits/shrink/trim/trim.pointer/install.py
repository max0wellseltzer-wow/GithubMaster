"""Keep a long shell output out of the session: head, tail and a path instead of the whole text.

    python <GithubMaster>/loadout/kits/shrink/trim/trim.pointer/install.py <repo>
    python install.py --selftest

Copies trim_pointer.py to .claude/hooks/ and adds it on the Bash and PowerShell tools, for a command that succeeds
(PostToolUse) and one that fails (PostToolUseFailure; not wired until 2026-12-24, so its evidence of a long failing
test run was never shown). Its docstring says exactly what it replaces and what it leaves alone. It changes what
the session reads, never what runs. One more hook process after every shell call; no tokens unless it acts, and then
fewer. The whole outputs pile up in scratch/out/: the sweep, or Max, clears them. Stacks on anything, rtk.base included
(RTK's shortened output is usually under the limit, so this stays silent). Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/trim_pointer.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "trim_pointer.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "trim_pointer.py", dest)
    settings_merge.unhook(repo, "trim_pointer.py", "Bash")   # its own Bash-only hook from before 2026-11-23, or the tool runs it twice
    settings_merge.merge(repo, {
        event: [{"matcher": "Bash|PowerShell", "hooks": [{"type": "command", "command": HOOK}]}]
        for event in ("PostToolUse", "PostToolUseFailure")      # a command that fails fires only the second
    })


def selftest() -> int:
    import tempfile
    want = {
        '.claude/hooks/trim_pointer.py': 'S:trim_pointer.py',
        '.claude/settings.json': 'trim_pointer.py',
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
    print("trim.pointer installed")
