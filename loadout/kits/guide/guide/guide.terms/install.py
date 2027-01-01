"""Install guide_terms.py: words the README defines in its `| Word | Means |` tables are explained when a prompt uses them.

    python <GithubMaster>/loadout/kits/guide/guide/guide.terms/install.py <repo>
    python install.py --selftest

Adds guide_terms.py as a UserPromptSubmit hook. Silent unless a prompt uses a defined word. Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "loadout")))
from plain_install import installer  # noqa: E402

install = installer(__file__, "guide_terms.py", {"UserPromptSubmit": ""})


def selftest() -> int:
    return install.selftest()


if __name__ == "__main__":
    install.main(__doc__)
