"""Before a compaction, name the tool outputs nothing later referred to, so the summary leaves them out.

    python <GithubMaster>/loadout/kits/remember/compact/compact.drop/install.py <repo>

Copies compact_drop.py to .claude/hooks/ and adds one PreCompact hook. It reads the session's transcript and prints
instructions for the summary; it never changes the transcript. Cost: nothing but at a compaction. Stacks on
compact.base and compact.indra (what to keep; this says what to drop). Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/compact_drop.py"'


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "compact_drop.py")
    settings_merge.merge(Path(repo).resolve(), {"PreCompact": [{"hooks": [{"type": "command", "command": HOOK}]}]})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("compact.drop installed")
