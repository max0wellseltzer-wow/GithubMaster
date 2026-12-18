"""receipts.recall: Show the last failed claim whose words match the prompt.

    python <GithubMaster>/loadout/kits/test/receipts/receipts.recall/install.py <repo>

UserPromptSubmit: reads config/claims.jsonl, prints at most one failed row (200 bytes) sharing 3 or more words with the prompt. Copies receipts_recall.py and kits/hookkit.py to .claude/hooks/. State lives in the git folder, never tracked.
Why: card 115 (bred from `old-lesson-resurface` x `recall.ledger`): a claim like one that failed before should show the failure before it is made again.
Cost every session: 0 at start; up to 200 bytes on a matching prompt; one hook run a prompt. Stacks on anything. Safe to run again. Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "receipts_recall.py", {"UserPromptSubmit": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("receipts.recall installed")
