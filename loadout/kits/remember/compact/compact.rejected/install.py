"""The counterfactual ledger: approaches turned down, kept through compaction and /clear so they are not weighed again.

    python <GithubMaster>/loadout/kits/remember/compact/compact.rejected/install.py <repo>

Copies rejected.py to .claude/hooks/ and adds it as a SessionStart and a PreCompact hook. The ledger is
.claude/state/rejected.jsonl in the repo. Cost every session: one line at start (about 50 tokens); after a compaction
the last day's refusals. Stacks on compact.base, compact.drop and goal.line. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/rejected.py"'


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "rejected.py")
    hook = [{"type": "command", "command": HOOK}]
    settings_merge.merge(Path(repo).resolve(), {"SessionStart": [{"hooks": hook}], "PreCompact": [{"hooks": hook}]})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("compact.rejected installed")
