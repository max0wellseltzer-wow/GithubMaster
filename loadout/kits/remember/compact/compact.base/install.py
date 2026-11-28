"""Make a long session's summary keep what matters: the owner's rulings in their own words, open questions, unfinished files.

    python <GithubMaster>/loadout/kits/remember/compact/compact.base/install.py <repo>

Adds compact_keep.py as a PreCompact hook, and again with --after as the SessionStart hook for source
"compact", which gives back the owner's last messages word for word under the summary, and with --note as
the PostCompact hook, which files each compaction's summary, trigger and sizes and what it did not keep verbatim
where it is not committed (see compact_keep.py). Claude Code runs the PreCompact one just before it replaces a full conversation
with a summary, and uses what it prints as instructions for that summary. It costs nothing until a
session is long enough to be compacted, and then it is the difference between a session that continues
and one that starts guessing. What it tells the summary to keep, and the facts it adds itself:
compact_keep.py's docstring. Stacks on anything; it reads memory.base's notes when that kit is there and
does without when it is not. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/compact_keep.py"'


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    dest = repo / ".claude" / "hooks" / "compact_keep.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "compact_keep.py", dest)
    settings_merge.merge(repo, {"PreCompact": [{"hooks": [{"type": "command", "command": HOOK}]}],
                                "SessionStart": [{"matcher": "compact",
                                                  "hooks": [{"type": "command", "command": HOOK + " --after"}]}],
                                "PostCompact": [{"hooks": [{"type": "command", "command": HOOK + " --note"}]}]})


if __name__ == "__main__":
    install(Path(sys.argv[1]))
    print("compact.base installed")
