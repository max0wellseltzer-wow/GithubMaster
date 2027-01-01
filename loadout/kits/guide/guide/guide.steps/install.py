"""Install guide_steps.py: a prompt that asks how to do something gets told to answer in exact numbered steps.

    python <GithubMaster>/loadout/kits/guide/guide/guide.steps/install.py <repo>
    python install.py --selftest

Adds guide_steps.py as a UserPromptSubmit hook. A few words of context only on a how-to prompt. Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "loadout")))
from plain_install import installer  # noqa: E402

install = installer(__file__, "guide_steps.py", {"UserPromptSubmit": ""})


def selftest() -> int:
    return install.selftest()


if __name__ == "__main__":
    install.main(__doc__)
