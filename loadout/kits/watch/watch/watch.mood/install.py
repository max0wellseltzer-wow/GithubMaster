"""When the owner sounds frustrated or repeats a prompt, the session is told to stop, restate and change approach.

    python <GithubMaster>/loadout/kits/watch/watch/watch.mood/install.py <repo>
    python install.py --selftest

Copies watch_mood.py and kits/hookkit.py to .claude/hooks/ and adds it as a UserPromptSubmit hook. Speaks at
most once per 3 prompts, silent otherwise. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "loadout")))
from plain_install import installer  # noqa: E402

install = installer(__file__, "watch_mood.py", {"UserPromptSubmit": ""})


def selftest() -> int:
    return install.selftest()


if __name__ == "__main__":
    install.main(__doc__)
