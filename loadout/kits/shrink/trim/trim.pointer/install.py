"""Keep a long shell output out of the session: head, tail and a path instead of the whole text.

    python <GithubMaster>/loadout/kits/shrink/trim/trim.pointer/install.py <repo>

Copies trim_pointer.py to .claude/hooks/ and adds the same hook twice on the Bash and PowerShell tools: on
PostToolUse, where it may replace a long output, and on PostToolUseFailure (a command that exits non-zero fires
only that one), where it may only add a few lines of context (its docstring says exactly what it replaces, adds
and leaves alone). It changes what the session reads, never what runs. One more hook process after every shell
call; no tokens unless it acts. GHM_TRIM_KEEP in the settings' env sets the bytes it keeps (default 4000). The
whole outputs and its ledger pile up in scratch/out/: the sweep, or Max, clears them. Stacks on anything, rtk.base included
(RTK's shortened output is usually under the limit, so this stays silent). Safe to run again.
"""

import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/trim_pointer.py"'


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    dest = repo / ".claude" / "hooks" / "trim_pointer.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "trim_pointer.py", dest)
    settings_merge.unhook(repo, "trim_pointer.py", "Bash")   # its own Bash-only hook from before 2026-11-23, or the tool runs it twice
    settings_merge.merge(repo, {
        "PostToolUse": [{"matcher": "Bash|PowerShell", "hooks": [{"type": "command", "command": HOOK}]}],
        "PostToolUseFailure": [{"matcher": "Bash|PowerShell", "hooks": [{"type": "command", "command": HOOK}]}],
    })


if __name__ == "__main__":
    install(Path(sys.argv[1]))
    print("trim.pointer installed")
