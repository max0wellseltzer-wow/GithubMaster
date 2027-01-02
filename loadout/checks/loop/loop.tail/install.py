"""Name a command stuck going round: output that ends in the same failing block six times or more.

    python <GithubMaster>/loadout/checks/loop/loop.tail/install.py <repo>

Copies loop_tail.py and kits/hookkit.py to .claude/hooks/ and adds it as a PostToolUse and PostToolUseFailure hook on
the shell tools and the background-output tools, and a UserPromptSubmit hook. loop.repeat counts calls; this reads
inside one call. It only tells, never refuses. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "loadout")))
from plain_install import installer  # noqa: E402

SHELL = "Bash|PowerShell|Monitor|BashOutput|TaskOutput"
install = installer(
    __file__, "loop_tail.py", {"PostToolUse": SHELL, "PostToolUseFailure": SHELL, "UserPromptSubmit": ""}, "--hook")


def selftest() -> int:
    return install.selftest()


if __name__ == "__main__":
    install.main(__doc__)
