"""Give a workspace the fractal recall: one small card per scale, the root card shown at session start.

    python <GithubMaster>/loadout/kits/find/fractal/fractal.base/install.py <repo>
    python install.py --selftest

Copies fractal.py to .claude/hooks/ and adds one SessionStart hook that prints the repo's card (under
1,300 bytes with its two help lines) and rebuilds the cards in the background when graph.json is newer.
It needs graphify.base: with no graphify-out/graph.json the hook prints nothing and costs nothing.
The cards are rebuilt from the graph into graphify-out/fractal-cards.db, beside it, and never committed
(graphify-out/ is ignored, as graphify.base ignores it).
Stacks on anything. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/fractal.py" hook'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "fractal.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "fractal.py", dest)
    settings_merge.merge(repo, {
        "SessionStart": [{"hooks": [{"type": "command", "command": HOOK}]}],
    })
    settings_merge.ignore(repo, ["graphify-out/"], "fractal.base: the cards are rebuilt from the graph, never committed")


def selftest() -> int:
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        dest = repo / ".claude" / "hooks" / "fractal.py"
        assert dest.read_bytes() == (HERE / "fractal.py").read_bytes()
        settings = repo / ".claude" / "settings.json"
        text = settings.read_text(encoding="utf-8")
        groups = json.loads(text)["hooks"]["SessionStart"]
        assert [g["hooks"][0]["command"] for g in groups] == [HOOK]
        ignore = repo / ".gitignore"
        assert ignore.read_text(encoding="utf-8").splitlines().count("graphify-out/") == 1
        install(repo)                                    # twice is safe: nothing added again
        assert settings.read_text(encoding="utf-8") == text
        assert dest.read_bytes() == (HERE / "fractal.py").read_bytes()
    with tempfile.TemporaryDirectory() as t:
        ghost = Path(t) / "ghost-dir"
        try:
            install(ghost)
        except SystemExit as e:
            assert str(e.code).startswith("REFUSED"), e.code
        else:
            raise AssertionError("a path that is no folder was not refused")
        assert not ghost.exists() and not list(Path(t).iterdir()), "refusal left something behind"
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("fractal.base installed")
