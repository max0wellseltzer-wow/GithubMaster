"""Install the duplicate guard (dupes_guard.py): no second copy of a file, folder, function or class the repo has.

    python <GithubMaster>/loadout/guards/dupes/dupes.graph/install.py <repo>

Needs nothing else: what exists is read from the repo's code files at each write (it read graphify's graph
until 2026-12-04, which went stale; the name stays). Creates
config/twins-allowed.txt, empty, which sessions cannot edit: a deliberate twin is one line Max adds there.
What it refuses and what it cannot catch: dupes_guard.py's docstring. Its verdict half is two checks,
checks/dupes/dupes.clones and checks/rebuild/rebuild.island. Safe to run again; it only adds.

On a workspace that has the older guard, the Stop hook that guard carried is retired: install
dupes.clones for the check that replaced it.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

FILE = ".claude/hooks/dupes_guard.py"
HOOK = f'python -S -B "$CLAUDE_PROJECT_DIR/{FILE}"'
LIST = "config/twins-allowed.txt"


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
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
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("dupes.graph installed")
