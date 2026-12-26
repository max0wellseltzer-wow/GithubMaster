"""guard.fence: before an edit removes lines, says in one line which commit put them there (Chesterton's fence).

    python <GithubMaster>/loadout/guards/guard/guard.fence/install.py <repo>

PreToolUse on Edit and MultiEdit. Never refuses: once per commit per session it adds one line naming the commit (sha,
subject, author, date) that added the lines the edit takes out, so the reason is read beside the edit's result.
Silent on additions and changed lines, on files outside git and on lines not committed yet. Copies guard_fence.py and kits/hookkit.py
to .claude/hooks/. Stacks on anything. Safe to run again.
Why: ported from Deck (deck/handoff/fence.py) in the 2026-12-18 Deck x GHM cross-pollination
(workshop/research/2026-12-18_deck-graft/): three library skills reached it on their own, and no GHM piece showed why
a line was there before a session deleted it.
Cost every session: 0 bytes at start; one python -S run per Edit/MultiEdit (one git blame of one line); 0 tokens when
silent, one line once per commit. Measured: selftest only (no bench row).
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "guard_fence.py", {"PreToolUse": "Edit|MultiEdit"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("guard.fence installed")
