"""guard.overlap: guard.injection that also sees a phrase wrapped onto two lines, cut by a window or split between blocks.

    python <GithubMaster>/loadout/guards/guard/guard.overlap/install.py <repo>

PostToolUse on every tool. Never refuses: one line of context when a result reads like a prompt injection, nothing
otherwise. Use it in place of guard.injection, whose signs it reads: both wired would say the same thing twice.
Copies guard_overlap.py, guard_injection.py and kits/hookkit.py to .claude/hooks/. Safe to run again.
Cost every session: 0 bytes at start; one python -S run per tool call; 0 tokens when clean, one line when flagged.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE.parent / "guard.injection", repo, "guard_injection.py")
    settings_merge.kit(HERE, repo, "guard_overlap.py", {"PostToolUse": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("guard.overlap installed")
