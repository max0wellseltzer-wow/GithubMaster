"""Give a workspace the fractal recall: one small card per scale, the root card shown at session start.

    python <GithubMaster>/loadout/kits/find/fractal/fractal.base/install.py <repo>

Copies fractal.py to .claude/hooks/ and adds one SessionStart hook that prints the repo's card (the card, at most
1,200 bytes, and its two help lines) and rebuilds the cards in the background whenever graph.json or a note of Max's
changes. The hook runs python3, or python when there is no python3, and says so in the session when it cannot run.
It needs graphify.base: with no graphify-out/graph.json the hook prints nothing and costs nothing.
The cards are rebuilt from the graph into graphify-out/fractal-cards.db, beside it, and never committed
(graphify-out/ is ignored, as graphify.base ignores it).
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


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("fractal.base installed")
