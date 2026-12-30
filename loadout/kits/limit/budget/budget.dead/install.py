"""The dead weight of a session, measured from its transcript: the file reads it never named again, in bytes x turns.

    python <GithubMaster>/loadout/kits/limit/budget/budget.dead/install.py <repo>
    python install.py --selftest

Copies dead_weight.py to <repo>/.claude/hooks/. Run it by hand: `python .claude/hooks/dead_weight.py <transcript.jsonl>`.
No hook is wired and nothing is read at start, so it costs no tokens in a session. Running it again overwrites the
copy in .claude/hooks/ with this folder's file: an edit made there is lost. The repo must exist already.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    if not repo.is_dir():
        raise SystemExit(f"budget.dead: no folder at {repo}; nothing was created")
    dest = repo / ".claude" / "hooks"
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "dead_weight.py", dest / "dead_weight.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", Path(repo), "hookkit.py")


def selftest() -> int:
    """install copies the meter into a repo that has no .claude yet, and refuses a missing repo, creating nothing."""
    import tempfile
    sys.path.insert(0, str(HERE))
    import dead_weight
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        install(Path(tmp))
        copy = Path(tmp) / ".claude" / "hooks" / "dead_weight.py"
        if not copy.is_file() or copy.read_bytes() != (HERE / "dead_weight.py").read_bytes():
            bad.append("install did not copy dead_weight.py into .claude/hooks of a fresh repo")
        gone = Path(tmp) / "missing"
        try:
            install(gone)
            bad.append("install into a missing folder did not refuse")
        except SystemExit:
            pass
        if gone.exists():
            bad.append("a refused install created the folder")
    for line in bad:
        print("  " + line)
    print("BUDGET.DEAD INSTALL FAILED" if bad else "BUDGET.DEAD INSTALL OK")
    return 1 if bad else dead_weight.selftest()


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("budget.dead installed: python .claude/hooks/dead_weight.py <transcript.jsonl>")
