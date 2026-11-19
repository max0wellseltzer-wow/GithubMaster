"""Keep a long shell output out of the session: head, tail and a path instead of the whole text.

    python <GithubMaster>/loadout/kits/trim/trim.pointer/install.py <repo>

Copies trim_pointer.py to .claude/hooks/ and adds one PostToolUse hook on the Bash tool (its docstring
says exactly what it replaces and what it leaves alone). It changes what the session reads, never what
runs. One more hook process after every Bash call; no tokens unless it acts, and then fewer. The whole
outputs pile up in scratch/out/: the sweep, or Max, clears them. Stacks on anything, rtk.base included
(RTK's shortened output is usually under the limit, so this stays silent). Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G / "kits" / "settings" / "settings.base"))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/trim_pointer.py"'


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    dest = repo / ".claude" / "hooks" / "trim_pointer.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "trim_pointer.py", dest)
    settings_merge.merge(repo, {
        "PostToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": HOOK, "timeout": 10}]}],
    })


if __name__ == "__main__":
    install(Path(sys.argv[1]))
    print("trim.pointer installed")
