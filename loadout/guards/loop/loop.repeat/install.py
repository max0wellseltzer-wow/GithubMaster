"""Refuse the third identical tool call in a row after two that got the same answer back: a loop, not a poll.

    python <GithubMaster>/loadout/guards/loop/loop.repeat/install.py <repo>

Copies loop_repeat.py and kits/hookkit.py to .claude/hooks/ and adds it as a PreToolUse and PostToolUse hook on every
tool, and a UserPromptSubmit hook (the person speaking starts the row over). Its docstring says what is counted and
what is not caught. One hook process before and after each tool call; no tokens unless it refuses. Stacks on
anything; beside loop.cycle, breaker.trip and reads.once it catches what they leave. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "loop_repeat.py", {'PreToolUse': '', 'PostToolUse': '', 'UserPromptSubmit': ''}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("loop.repeat installed")
