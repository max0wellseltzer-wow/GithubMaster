"""edit.near: an Edit that would fail gets the file's own text back before it runs, so the next try lands.

    python <GithubMaster>/loadout/guards/edit/edit.near/install.py <repo>
    python install.py --selftest

When old_string is not in the file but the same lines are there with other spacing, or one block is clearly the one
meant, the edit is refused with that exact text to use. An edit that would work, and one with nothing near, pass in
silence. A `sed -i` whose text is in none of its files is refused too: it would change nothing and not say so. Copies edit_near.py and kits/hookkit.py to .claude/hooks/. Stacks on anything; its nearest piece is
tests.syntax (kits/test/tests/tests.syntax), which looks at a file after an edit landed. Safe to run again.
Why: Deck's `nearmiss` (workshop/research/2026-12-24_deck-ideas/edits.md).
Cost every session: 0 bytes at start, one python -S run per Edit or command; tokens only on an edit that would have failed or a sed that matches nothing.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

EVENTS = {"PreToolUse": "Edit|MultiEdit|Bash"}


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "edit_near.py", EVENTS, "--hook")


def selftest() -> int:
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / "repo"
        repo.mkdir()
        install(repo)
        cfg = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
        assert sorted(cfg["hooks"]) == sorted(EVENTS), cfg["hooks"]
        assert (repo / ".claude" / "hooks" / "edit_near.py").read_bytes() == (HERE / "edit_near.py").read_bytes()
        snap = {p: p.read_bytes() for p in repo.rglob("*") if p.is_file()}
        install(repo)
        assert {p: p.read_bytes() for p in repo.rglob("*") if p.is_file()} == snap, "a second install changed something"
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("edit.near installed")
