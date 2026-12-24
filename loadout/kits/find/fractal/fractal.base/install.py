"""Give a workspace the fractal recall: one small card per scale, the root card shown at session start.

    python <GithubMaster>/loadout/kits/find/fractal/fractal.base/install.py <repo>
    python install.py --selftest

Copies fractal.py to .claude/hooks/ and adds one SessionStart hook that prints the repo's card (the card, at most
1,200 bytes, and its two help lines) and rebuilds the cards in the background whenever graph.json or a note of Max's
changes. The hook runs python3, or python when there is no python3, and says so in the session when it cannot run.
It needs graphify.base: with no graphify-out/graph.json the hook prints nothing and costs nothing.
The cards are rebuilt from the graph into graphify-out/fractal-cards.db, beside it, and never committed
(graphify-out/ is ignored, as graphify.base ignores it).
test_autobuild.py is the piece's own test (python -I -B test_autobuild.py); it is not copied into a workspace.
Stacks on anything. Safe to run again.
"""

import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = ('PY=$(command -v python3 || command -v python) || { echo "fractal: neither python3 nor python is on PATH, '
        'so the card index cannot run"; exit 0; }; "$PY" -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/fractal.py" hook')
TAIL = '/.claude/hooks/fractal.py" hook'     # the end of every hook command this installer has written, any version


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    if not (shutil.which("python3") or shutil.which("python")):   # refused before anything is written: the hook could not run
        raise SystemExit("REFUSED: neither python3 nor python is on PATH, so the start hook could not run. Nothing was written.")
    dest = repo / ".claude" / "hooks" / "fractal.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "fractal.py", dest)
    target = repo / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}
    for group in settings.get("hooks", {}).get("SessionStart", []):   # an older hook line is rewritten, never doubled
        for hook in group.get("hooks", []):
            if hook.get("command", "").endswith(TAIL) and hook["command"] != HOOK:
                hook["command"] = HOOK
    if target.is_file():
        settings_merge.save(target, settings)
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
