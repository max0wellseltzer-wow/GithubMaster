"""Make a long session's summary keep what matters: the owner's rulings in their own words, open questions, unfinished files.

    python <GithubMaster>/loadout/kits/remember/compact/compact.base/install.py <repo>
    python install.py --selftest

Adds compact_keep.py as a PreCompact hook, as the PostCompact hook (--note: what the summary did not keep, filed in
the git folder), and again with --after as the SessionStart hook for source
"compact", which gives back the owner's last messages word for word under the summary. Claude Code runs it just before it replaces a full conversation
with a summary, and uses what it prints as instructions for that summary. It costs nothing until a
session is long enough to be compacted, and then it is the difference between a session that continues
and one that starts guessing. What it tells the summary to keep, and the facts it adds itself:
compact_keep.py's docstring. Stacks on anything; it reads memory.base's notes when that kit is there and
does without when it is not. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/compact_keep.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "compact_keep.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "compact_keep.py", dest)
    settings_merge.merge(repo, {"PreCompact": [{"hooks": [{"type": "command", "command": HOOK}]}],
                                "SessionStart": [{"matcher": "compact",
                                                  "hooks": [{"type": "command", "command": HOOK + " --after"}]}],
                                "PostCompact": [{"hooks": [{"type": "command", "command": HOOK + " --note"}]}]})



def selftest() -> int:
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / "repo"
        repo.mkdir()
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ['compact_keep.py'], list(hooks.iterdir())
        assert (hooks / "compact_keep.py").read_bytes() == (HERE / "compact_keep.py").read_bytes()
        cfg = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
        assert sorted(cfg["hooks"]) == ['PostCompact', 'PreCompact', 'SessionStart'], cfg["hooks"]
        assert all("compact_keep.py" in json.dumps(cfg["hooks"][e]) for e in cfg["hooks"]), cfg["hooks"]
        snap = {p: p.read_bytes() for p in repo.rglob("*") if p.is_file()}
        install(repo)                                   # safe to run again: nothing changes
        assert {p: p.read_bytes() for p in repo.rglob("*") if p.is_file()} == snap
        ghost = repo / "ghost"
        try:
            install(ghost)
        except SystemExit as stop:
            assert str(stop).startswith("REFUSED"), stop
        else:
            raise AssertionError("a path that is no folder was not refused")
        assert not ghost.exists()
    print("selftest ok")
    return 0

if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("compact.base installed")
