"""graphify.base, plus one graph across repos: a session is told when another repo already has what it is about to build.

    python "<GithubMaster>/loadout/kits/find/graphify/graphify.base+repos/install.py" <repo> [--repo <path> ...]
    python install.py --selftest

Needs graphify.base installed first (this repo's own graph, kept fresh). --repo adds another repo to
config/repos.txt; each must have its own graph (graphify.base there too). graph_repos.py merges them into
one file under ~/.graphify/merged/, outside every repo, again whenever one of the graphs is newer, tells
every session how to ask it, and names, when a new code file is written, what another repo already
defines. Sessions cannot edit the list. Merging existing repos into one starts here: this is the piece that
shows what two repos both hold.
"""

import argparse
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

FILE = "config/repos.txt"
HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/graph_repos.py"'


def install(repo: Path, others: list) -> None:
    if not Path(repo).is_dir():                # a mistyped path, or `--help` taken for one, is not made
        raise SystemExit(f"REFUSED: {repo} is not a folder. Nothing was written.")
    repo = Path(repo).resolve()
    if not (repo / ".claude" / "hooks" / "graph_fresh.py").is_file():
        raise SystemExit("REFUSED: graphify.base+repos needs graphify.base installed first.")
    shutil.copyfile(HERE / "graph_repos.py", repo / ".claude" / "hooks" / "graph_repos.py")
    settings_merge.append_lines(repo / FILE, ["# One repo path per line. Their graphs and this repo's are kept as one.",
                                              f"# {settings_merge.owner()} adds a line; a stack adds one with --repo. Sessions cannot edit this file."])
    settings_merge.append_lines(repo / FILE, [Path(other).resolve().as_posix() for other in others])
    settings_merge.append_lines(repo / "config" / "do-not-edit.txt", [FILE])
    settings_merge.allow_new(repo, [FILE], "graphify.base+repos")
    settings_merge.merge(repo, {
        "SessionStart": [{"hooks": [{"type": "command", "command": HOOK + " --start"}]}],
        "PreToolUse": [{"matcher": "Write", "hooks": [{"type": "command", "command": HOOK}]}],
    }, [f"Edit({FILE})", f"Write({FILE})"])


def selftest() -> int:
    import json
    import importlib.util
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo, other = Path(t) / "repo", Path(t) / "other"
        repo.mkdir()
        other.mkdir()
        try:
            install(repo, [])
        except SystemExit as e:
            assert str(e.code).startswith("REFUSED"), e.code   # needs graphify.base first
        else:
            raise AssertionError("installed without graphify.base")
        assert not (repo / "config").exists() and not (repo / ".claude").exists()
        spec = importlib.util.spec_from_file_location("graphify_base", settings_merge.find_piece("graphify.base") / "install.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.install(repo, build=False)
        install(repo, [other])
        hooks = repo / ".claude" / "hooks"
        assert (hooks / "graph_repos.py").read_bytes() == (HERE / "graph_repos.py").read_bytes()
        lines = (repo / FILE).read_text(encoding="utf-8").splitlines()
        assert other.resolve().as_posix() in lines and lines.count(other.resolve().as_posix()) == 1
        assert FILE in (repo / "config" / "do-not-edit.txt").read_text(encoding="utf-8").splitlines()
        before = {p: p.read_bytes() for p in repo.rglob("*") if p.is_file()}
        install(repo, [other])                           # twice is safe: nothing changes
        assert before == {p: p.read_bytes() for p in repo.rglob("*") if p.is_file()}
    with tempfile.TemporaryDirectory() as t:
        ghost = Path(t) / "ghost-dir"
        try:
            install(ghost, [])
        except SystemExit as e:
            assert str(e.code).startswith("REFUSED"), e.code
        else:
            raise AssertionError("a path that is no folder was not refused")
        assert not ghost.exists() and not list(Path(t).iterdir())
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("--repo", dest="others", action="append", default=[], help="another repo whose code this one must know about")
    a = ap.parse_args()
    install(a.repo, a.others)
    print("graphify.base+repos installed")
