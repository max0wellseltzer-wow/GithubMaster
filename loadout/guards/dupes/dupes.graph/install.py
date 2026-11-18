"""Install the duplicate guard (dupes_guard.py): no second copy of a file, folder, function or class the repo has.

    python <GithubMaster>/loadout/guards/dupes/dupes.graph/install.py <repo>

Needs graphify.base (or graphify.base+map) installed first: what exists is read from its graph. Creates
config/twins-allowed.txt, empty, which sessions cannot edit: a deliberate twin is one line Max adds there.
What it refuses and what it cannot catch: dupes_guard.py's docstring. Its verdict half is two checks,
checks/dupes/dupes.clones and checks/rebuild/rebuild.island. Safe to run again; it only adds.

On a workspace that has the older guard, the Stop hook that guard carried is retired: install
dupes.clones for the check that replaced it.
"""

import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G / "kits" / "settings" / "settings.base"))
import settings_merge  # noqa: E402

FILE = ".claude/hooks/dupes_guard.py"
HOOK = f'python -S -B "$CLAUDE_PROJECT_DIR/{FILE}"'
LIST = "config/twins-allowed.txt"


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    mcp = repo / ".mcp.json"
    if not (mcp.is_file() and "graphify" in json.loads(mcp.read_text(encoding="utf-8")).get("mcpServers", {})):
        raise SystemExit("REFUSED: dupes.graph needs graphify.base installed first.")
    dest = repo / FILE
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "dupes_guard.py", dest)
    settings_merge.unhook(repo, 'dupes_guard.py" --stop')
    settings_merge.append_lines(repo / LIST, [
        f"# One name, file or folder pattern per line: a twin {settings_merge.owner()} decided to allow. Sessions cannot edit this file."])
    settings_merge.append_lines(repo / "config" / "do-not-edit.txt", [LIST])
    settings_merge.allow_new(repo, [LIST], "dupes.graph")
    settings_merge.merge(repo, {
        "PreToolUse": [{"matcher": "Edit|Write|MultiEdit", "hooks": [{"type": "command", "command": HOOK}]}],
    }, [f"Edit({LIST})", f"Write({LIST})", f"Edit({FILE})", f"Write({FILE})"])


if __name__ == "__main__":
    install(Path(sys.argv[1]))
    print("dupes.graph installed")
