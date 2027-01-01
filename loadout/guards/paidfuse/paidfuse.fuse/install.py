"""Install paidfuse.fuse (paidfuse_fuse.py): a shell command that starts a paid Claude call (`claude -p`, api.anthropic.com) is refused in a loop, and past GHM_PAIDFUSE_LIMIT calls since the person last spoke when that is set. Deck lesson 2026-12-06: a runaway loop made 14 paid calls before anyone saw it. Forge's paidfuse piece, ported.

    python -B install.py <repo>

Why: the same words as the docstring of paidfuse_fuse.py; it holds for the session what Forge held as a piece.
Copies paidfuse_fuse.py and kits/hookkit.py to .claude/hooks/ and adds it as a PreToolUse on Bash and PowerShell. Cost every session: nothing read
at start; one hook run per shell call; no state. Measured: not measured. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "paidfuse_fuse.py", {'PreToolUse': 'Bash|PowerShell'}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("paidfuse.fuse installed")
