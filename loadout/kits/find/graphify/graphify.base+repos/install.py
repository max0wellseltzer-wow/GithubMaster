"""graphify.base, plus one graph across repos: a session is told when another repo already has what it is about to build.

    python "<GithubMaster>/loadout/kits/find/graphify/graphify.base+repos/install.py" <repo> [--repo <path> ...]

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
    repo = Path(repo).resolve()
    if not (repo / ".claude" / "hooks" / "graph_fresh.py").is_file():
        raise SystemExit("REFUSED: graphify.base+repos needs graphify.base installed first.")
    shutil.copyfile(HERE / "graph_repos.py", repo / ".claude" / "hooks" / "graph_repos.py")
    settings_merge.append_lines(repo / FILE, ["# One repo path per line. Their graphs and this repo's are kept as one.",
                                              f"# {settings_merge.owner()} adds a line; a stack adds one with --repo. Sessions cannot edit this file."], repo=repo)
    settings_merge.append_lines(repo / FILE, [Path(other).resolve().as_posix() for other in others], repo=repo)
    settings_merge.append_lines(repo / "config" / "do-not-edit.txt", [FILE], repo=repo)
    settings_merge.allow_new(repo, [FILE], "graphify.base+repos")
    settings_merge.merge(repo, {
        "SessionStart": [{"hooks": [{"type": "command", "command": HOOK + " --start"}]}],
        "PreToolUse": [{"matcher": "Write", "hooks": [{"type": "command", "command": HOOK}]}],
    }, [f"Edit({FILE})", f"Write({FILE})"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("--repo", dest="others", action="append", default=[], help="another repo whose code this one must know about")
    a = ap.parse_args()
    install(a.repo, a.others)
    print("graphify.base+repos installed")
