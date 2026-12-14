"""budget.spend: a call to a paid generation service is refused until the owner sets a spend allowance.

Why: Max's notes of 2026-12-02 (the shipping video): the builder tells Claude "use Higgsfield to generate any
images or videos that might be impactful" and trusts it to "ask you first before spending your money". Nothing in a
workspace made that true: a session with a key and a loose instruction can call a per-call-billed generator in a loop.
This makes the ask real and the number explicit: `spend: <n>` allows n calls, counted down.
What it adds: one hook script on PreToolUse (Bash, WebFetch, mcp__.*) and UserPromptSubmit; state in the git folder.
Cost every session: 0 bytes at start; ~100 bytes on a paid call; a refusal names how to allow it. Measured: not measured.

    python -B install.py <repo>          copies budget_spend.py and hookkit.py to .claude/hooks/, wires the hooks
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "budget_spend.py", {"PreToolUse": "Bash|WebFetch|mcp__.*", "UserPromptSubmit": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("budget.spend installed")
