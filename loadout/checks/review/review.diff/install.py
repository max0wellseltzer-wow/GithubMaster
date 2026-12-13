"""Install the diff review check (review_diff.py): 20 or more lines written since the last independent review, and
the session is sent back once to have a fresh helper review the diff.

    python <GithubMaster>/loadout/checks/review/review.diff/install.py <repo>
    python install.py --selftest

Copies review_diff.py and kits/hookkit.py to .claude/hooks/ and adds it as a Stop hook. One process per stop; when
it blocks, the review costs a helper run: usage spent on purpose to buy quality (quality 40, Q2). Stacks on
anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "review_diff.py", {"Stop": ""})


def selftest() -> int:
    import tempfile

    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ["hookkit.py", "review_diff.py"]
        assert (hooks / "review_diff.py").read_text(encoding="utf-8") == (HERE / "review_diff.py").read_text(encoding="utf-8")
        settings = (repo / ".claude" / "settings.json").read_text(encoding="utf-8")
        assert settings.count("hooks/review_diff.py") == 1 and '"Stop"' in settings, settings
        install(repo)                                                    # again: the same, not doubled
        assert (repo / ".claude" / "settings.json").read_text(encoding="utf-8") == settings
        assert sorted(p.name for p in hooks.iterdir()) == ["hookkit.py", "review_diff.py"]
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
    print("review.diff installed")
