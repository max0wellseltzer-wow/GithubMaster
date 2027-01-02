"""Install quarantine.run (quarantine_run.py): a remote script is saved unrun and shown with its dependencies.

    python <GithubMaster>/loadout/checks/quarantine/quarantine.run/install.py <repo>
    python install.py --selftest

Copies quarantine_run.py and kits/hookkit.py to .claude/hooks/ and wires no hook: a session runs it when it has a
script's URL. Nothing at start, nothing per command. Pairs with guard.curlpipe. Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "loadout")))
from plain_install import installer  # noqa: E402

install = installer(__file__, "quarantine_run.py", {})


def selftest() -> int:
    return install.selftest()


if __name__ == "__main__":
    install.main(__doc__)
