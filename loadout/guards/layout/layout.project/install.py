"""Install the layout guard with the project layout (the folders starts/project/project.base lays out), and wire it.

    python <GithubMaster>/loadout/guards/layout/layout.project/install.py <repo>

There is one layout guard, ../guard.py. This piece holds no guard code: it copies that file to
.claude/hooks/session_guard.py, and the guard picks the project layout because of where it sits.
One layout guard per workspace: refuses a repo that already has one (.claude/guard.py, from seed).
Safe to run again; it only adds. Run again on an older workspace, it replaces the old guard file.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/session_guard.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    if (repo / ".claude" / "guard.py").is_file():
        raise SystemExit("REFUSED: " + str(repo) + " already has a layout guard (.claude/guard.py, from seed).")
    dest = repo / ".claude" / "hooks" / "session_guard.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE.parent / "guard.py", dest)
    settings_merge.merge(repo, {
        "SessionStart": [{"hooks": [{"type": "command", "command": HOOK + " --start"}]}],
        "PreToolUse": [{"matcher": "Edit|Write|MultiEdit|NotebookEdit", "hooks": [{"type": "command", "command": HOOK}]},
                       {"matcher": "Bash", "hooks": [{"type": "command", "command": HOOK}]},
                       {"matcher": "Read", "hooks": [{"type": "command", "command": HOOK}]}],
    }, ["Edit(.claude/hooks/session_guard.py)", "Write(.claude/hooks/session_guard.py)",
        "Edit(config/do-not-edit.txt)", "Write(config/do-not-edit.txt)"])


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("layout.project installed")
