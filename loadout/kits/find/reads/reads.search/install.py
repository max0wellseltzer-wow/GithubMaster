"""A Glob or Grep asked again, with the same answer, in the same context: one line instead of the list.

    python <GithubMaster>/loadout/kits/find/reads/reads.search/install.py <repo>

Copies read_search.py to .claude/hooks/ and adds it as a PostToolUse hook on Glob and Grep and as a SessionStart and
PreCompact hook (a compaction or /clear makes it forget, because the earlier copy is gone). It changes what the
session reads, never what runs. One hook process after every search; no tokens unless it acts, and then fewer.
Stacks on anything, reads.once and trim.same included. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/read_search.py"'


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "read_search.py")
    hook = [{"type": "command", "command": HOOK}]
    settings_merge.merge(Path(repo).resolve(), {
        "PostToolUse": [{"matcher": "Glob|Grep", "hooks": hook}],
        "SessionStart": [{"matcher": "compact|clear", "hooks": hook}],
        "PreCompact": [{"hooks": hook}],
    })


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("reads.search installed")
