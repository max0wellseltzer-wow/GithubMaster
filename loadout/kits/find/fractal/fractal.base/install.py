"""Give a workspace the fractal recall: one small card per scale, the root card shown at session start.

    python <GithubMaster>/loadout/kits/find/fractal/fractal.base/install.py <repo>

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


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("fractal.base installed")
