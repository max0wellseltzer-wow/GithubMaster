"""Commit timeline on demand: a sparkline of commits per day, first and last commit, longest streak.

    python <GithubMaster>/loadout/kits/watch/watch/watch.timeline/install.py <repo>
    python install.py --selftest

Copies watch_timeline.py, watch_churn.py (shared git-history helpers) and kits/hookkit.py to .claude/hooks/. Run `python .claude/hooks/watch_timeline.py [repo]`. No hook.
Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "watch_timeline.py")
    settings_merge.place(HERE.parent / "watch.churn", repo, "watch_churn.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")


def selftest() -> int:
    import tempfile
    import json
    import os
    srcs = {"watch_timeline.py": HERE, "watch_churn.py": HERE.parent / "watch.churn", "hookkit.py": settings_merge.LOADOUT / "kits"}
    hooks = {}
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / "repo"
        repo.mkdir()
        install(repo)
        dest = repo / ".claude" / "hooks"
        assert sorted(f.name for f in dest.iterdir()) == sorted(srcs), sorted(f.name for f in dest.iterdir())
        for name, src in srcs.items():
            body = (Path(src) / name).read_bytes()
            assert body and (dest / name).read_bytes() == body, name
        cfg = repo / ".claude" / "settings.json"
        def wired() -> dict:
            got = json.loads(cfg.read_text(encoding="utf-8")).get("hooks", {}) if cfg.is_file() else {}
            return {e: [g for g in gs if any("watch_timeline.py" in h["command"] for h in g["hooks"])] for e, gs in got.items()}
        if hooks:
            assert {e for e, gs in wired().items() if gs} == set(hooks), wired()
        else:
            assert not cfg.exists()
        before = wired()
        install(repo)                                   # twice is safe: same files, no doubled hook
        assert sorted(f.name for f in dest.iterdir()) == sorted(srcs)
        assert wired() == before
        assert all(len(gs) == 1 for e, gs in before.items() if e in hooks), before
        ghost = Path(t) / "ghost"
        try:
            install(ghost)
            raise AssertionError("a path that is no folder was not refused")
        except SystemExit as e:
            assert str(e).startswith("REFUSED"), e
        assert not ghost.exists()
        assert sorted(os.listdir(t)) == ["repo"]
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("watch.timeline installed")
