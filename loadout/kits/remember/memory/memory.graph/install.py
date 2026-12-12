"""memory.base, plus each note tied to the files it names: a session meets a file's notes when it touches it.

    python <GithubMaster>/loadout/kits/remember/memory/memory.graph/install.py <repo>

Needs memory.base installed first (its memory.py and config/memory-types.txt). Copies memory_links.py to
.claude/hooks/ and adds one SessionStart hook that rebuilds .claude/rules/memory/ (path-scoped rules, loaded
only when a matching file is read or edited) and, where graphify.base keeps a graph, the memory nodes in it.
Install it after graphify.base, so its hook runs after the graph is kept fresh. What it ties and how:
memory_links.py's docstring. .claude/rules/memory/ is rebuilt, never committed. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

FILE, RULES = ".claude/hooks/memory_links.py", ".claude/rules/memory/"
HOOK = f'python -S -B "$CLAUDE_PROJECT_DIR/{FILE}" --start'


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    if not (repo / ".claude" / "hooks" / "memory.py").is_file():
        raise SystemExit("REFUSED: memory.graph needs memory.base installed first.")
    shutil.copyfile(HERE / "memory_links.py", repo / FILE)
    settings_merge.merge(repo, {"SessionStart": [{"hooks": [{"type": "command", "command": HOOK}]}]},
                         [f"Edit({FILE})", f"Write({FILE})"])
    settings_merge.ignore(repo, [RULES], "memory.graph: the notes tied to each file, rebuilt at every session start")
    sys.path.insert(0, str(repo / ".claude" / "hooks"))
    import memory_links
    memory_links.write(repo)


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("memory.graph installed")
