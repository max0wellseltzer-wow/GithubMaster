"""Refuse a third identical tool call, or a third round of the same few calls, with the same answers: a loop, not a poll.

    python <GithubMaster>/loadout/guards/loop/loop.repeat/install.py <repo>

Copies loop_repeat.py and kits/hookkit.py to .claude/hooks/ and adds it as a PreToolUse, PostToolUse and
PostToolUseFailure hook on every tool, and a UserPromptSubmit hook (the person speaking starts the row over). Its docstring says what is counted and
what is not caught. One hook process before and after each tool call; no tokens unless it refuses. Stacks on
anything; beside loop.cycle and breaker.trip it catches what they leave. Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "loadout")))
from plain_install import installer  # noqa: E402

install = installer(
    __file__, "loop_repeat.py", {'PreToolUse': '', 'PostToolUse': '', 'PostToolUseFailure': '', 'UserPromptSubmit': ''}, "--hook")


def selftest() -> int:
    return install.selftest()


if __name__ == "__main__":
    install.main(__doc__)
