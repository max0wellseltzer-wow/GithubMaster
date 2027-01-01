"""Keeps the last 30 prompts, and after /clear or a compact reminds the session of the last three.

    python <GithubMaster>/loadout/kits/remember/prompts/prompts.log/install.py <repo>
    python install.py --selftest

UserPromptSubmit logs; SessionStart (clear, compact) shows three. Tool: prompts_log.py [N]. Copies the script and kits/hookkit.py to
.claude/hooks/. State lives in the git folder, never tracked. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "loadout")))
from plain_install import installer  # noqa: E402

install = installer(
    __file__, "prompts_log.py", {"UserPromptSubmit": "", "SessionStart": "clear|compact"}, "--hook")


def selftest() -> int:
    return install.selftest()


if __name__ == "__main__":
    install.main(__doc__)
