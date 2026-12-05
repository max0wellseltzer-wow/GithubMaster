"""Install the architecture canvas (canvas_map.py): the repo drawn for Obsidian, redrawn when a session starts.

    python <GithubMaster>/loadout/kits/remember/obsidian/obsidian.base+canvas/install.py <repo>

Needs graphify.base+map (its graph and its list of skipped folders) and obsidian.base (a vault to show it in).
The picture is architecture.canvas at the repo root. It is redrawn, never edited, so it is gitignored and
registered in config/allowed-new.txt. One line about it goes in VAULT.md. Safe to run again; it only adds.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

FILE, PICTURE = ".claude/hooks/canvas_map.py", "architecture.canvas"
HOOK = f'python -S -B "$CLAUDE_PROJECT_DIR/{FILE}"'
LINE = (f"- `{PICTURE}` is the code drawn from graphify's graph: a box per file, an arrow where one uses another. "
        "It is redrawn at every session start; nobody edits it.")


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    for needed, piece in ((".claude/hooks/graph_map.py", "graphify.base+map"), ("VAULT.md", "obsidian.base")):
        if not (repo / needed).is_file():
            raise SystemExit(f"REFUSED: obsidian.base+canvas needs {piece} installed first.")
    shutil.copyfile(HERE / "canvas_map.py", repo / FILE)
    settings_merge.merge(repo, {"SessionStart": [{"hooks": [{"type": "command", "command": HOOK}]}]},
                         [f"Edit({FILE})", f"Write({FILE})"])
    settings_merge.allow_new(repo, [PICTURE], "obsidian.base+canvas")
    settings_merge.ignore(repo, [PICTURE], "obsidian.base+canvas: the picture is redrawn, never committed")
    settings_merge.append_lines(repo / "VAULT.md", [LINE])



def _snap(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(Path(root).rglob("*")) if p.is_file()}


def _load(name):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name.replace(".", "_"), settings_merge.find_piece(name) / "install.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def selftest() -> int:
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        _load("obsidian.base")._refused(install, t)
        bare = Path(t) / "bare"
        bare.mkdir()
        try:
            install(bare)
            raise AssertionError("an install without its needs was not refused")
        except SystemExit as e:
            assert str(e).startswith("REFUSED"), e
        assert not any(bare.iterdir()), "a refused install made something"
        repo = Path(t) / "repo"
        repo.mkdir()
        _load("graphify.base+map").install(repo, False)          # no graph build
        _load("obsidian.base").install(repo, "tpl", "notes", [])
        before = _snap(repo)
        install(repo)
        first = _snap(repo)
        assert sorted(set(first) - set(before)) == [FILE], sorted(set(first) - set(before))
        assert first[FILE] == (HERE / "canvas_map.py").read_bytes()
        hooks = json.loads(first[".claude/settings.json"])["hooks"]["SessionStart"]
        assert sum("canvas_map.py" in h["command"] for g in hooks for h in g["hooks"]) == 1, hooks
        assert PICTURE in first[".gitignore"].decode() and PICTURE in first["config/allowed-new.txt"].decode()
        assert LINE.encode() in first["VAULT.md"]
        install(repo)
        assert _snap(repo) == first, "the second run changed something"
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("obsidian.base+canvas installed")
