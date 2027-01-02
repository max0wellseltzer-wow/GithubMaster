"""guard.unseen: notes in one line when words hidden from a person (display:none, an HTML comment) read as instructions to the session.

    python <GithubMaster>/loadout/guards/guard/guard.unseen/install.py <repo>

PostToolUse on every tool. Never refuses: it adds one line of context when a result hides words that carry any one of
guard.injection's signs, and says nothing otherwise. Copies unseen_words.py, guard_injection.py (its signs),
kits/hookkit.py and kits/netsafe.py (for --scan of a URL) to .claude/hooks/. Stacks with guard.injection. Safe to run
again.
Why: guard.injection needs two weak signs and cannot tell shown words from hidden ones.
Cost every session: 0 bytes at start; one python -S run per tool call; 0 tokens when clean, one line when flagged.
Measured 2027-01-01 (Linux container): 11 of 14 hidden instructions caught against 1 for guard.injection, 0 of 10 harmless
hidden texts; 0 of 33,318 real .md/.html files from 52 other repos flagged (2,524 of them hold hidden words); a 400 kB
page with markup is parsed in 0.1 to 0.2 s. A hidden comment put in the middle of 300 of those files was caught in 218
(the rest landed in a code block, script or style). Missed: hiding by a class or a style sheet, white text in HTML, words with no known sign.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(LOADOUT))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE.parent / "guard.injection", repo, "guard_injection.py")
    settings_merge.place(LOADOUT / "kits", repo, "netsafe.py")
    settings_merge.kit(HERE, repo, "unseen_words.py", {"PostToolUse": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("guard.unseen installed")
