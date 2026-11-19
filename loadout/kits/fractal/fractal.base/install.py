"""Give a workspace the fractal recall: one small card per scale, the root card shown at session start.

    python <GithubMaster>/loadout/kits/fractal/fractal.base/install.py <repo>

Copies fractal.py to .claude/hooks/ and adds one SessionStart hook that prints the repo's card (under
1,300 bytes with its two help lines) and rebuilds the cards in the background when graph.json is newer.
It needs graphify.base: with no graphify-out/graph.json the hook prints nothing and costs nothing.
fractal-out/ is rebuilt from the graph and is never committed (the line is added to .gitignore).
Stacks on anything. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G / "kits" / "settings" / "settings.base"))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/fractal.py" hook'


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    dest = repo / ".claude" / "hooks" / "fractal.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "fractal.py", dest)
    settings_merge.merge(repo, {
        "SessionStart": [{"hooks": [{"type": "command", "command": HOOK, "timeout": 10}]}],
    })
    ignore = repo / ".gitignore"
    lines = ignore.read_text(encoding="utf-8").splitlines() if ignore.is_file() else []
    if "fractal-out/" not in lines:
        ignore.write_text("\n".join([*lines, "# fractal: the cards are rebuilt from the code graph, never committed",
                                     "fractal-out/"]) + "\n", encoding="utf-8")


if __name__ == "__main__":
    install(Path(sys.argv[1]))
    print("fractal.base installed")
