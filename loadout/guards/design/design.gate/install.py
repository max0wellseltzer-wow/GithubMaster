"""design.gate: a new waiver of a design rule is refused once, then put to the owner.

Why: impeccable and stylelint let the checked file switch a finding off with a comment, and impeccable's hook hands
the model the command that does it; a session could report a clean page it never fixed. cut.ask's rule, for waivers.
What it adds: design_gate.py and hookkit.py in .claude/hooks/; a PreToolUse hook on Write, Edit, MultiEdit, Bash,
PowerShell and Monitor, and a UserPromptSubmit hook for `waive: ok`.
Cost every session: 0 bytes at start; ~400 bytes when a waiver is refused. Measured: not measured.

    python -B install.py <repo>          copies the scripts and hookkit.py to .claude/hooks/, wires the hooks
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "design_gate.py",
                       {"PreToolUse": "Write|Edit|MultiEdit|Bash|PowerShell|Monitor", "UserPromptSubmit": ""})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("design.gate installed")
