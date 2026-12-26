"""guard.shortcut: a problem made to look solved is refused once (guard_shortcut.py): a red test whose expected value is
changed, a command that just failed sent again with a flag that forces it, a dependency's version moved unasked.

    python <GithubMaster>/loadout/guards/guard/guard.shortcut/install.py <repo>

Sent again unchanged, each goes through; the person's own words for it keep the guard silent.
Why: the crime scene wave of 2026-12-26 acted known mistakes out in front of every piece, and nothing answered these.
Cost every session: no bytes at start; one PreToolUse run on Edit, MultiEdit, Bash and PowerShell, silent when clean.
Measured: acted scenes only. Copies the script and kits/hookkit.py to .claude/hooks/. Stacks on anything; cut.ask is its
nearest piece (an assert that goes, where this sees one that changes).
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "guard_shortcut.py", {"PreToolUse": "Edit|MultiEdit|Bash|PowerShell"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("guard.shortcut installed")
