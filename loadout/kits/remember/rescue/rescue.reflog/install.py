"""After a Bash command that throws work away (reset --hard, branch -D, stash drop, rm -rf...), the way back is said.

    python <GithubMaster>/loadout/kits/remember/rescue/rescue.reflog/install.py <repo>
    python install.py --selftest

Copies rescue_reflog.py and kits/hookkit.py to .claude/hooks/ and adds it as a PostToolUse hook on Bash. The
guards' opposite: never refuses, speaks after, one line. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "loadout")))
from plain_install import installer  # noqa: E402

install = installer(__file__, "rescue_reflog.py", {"PostToolUse": "Bash"})


def selftest() -> int:
    return install.selftest()


if __name__ == "__main__":
    install.main(__doc__)
