"""Install rule_guard.py: sessions cannot write a CLAUDE.md-type file; protected files reported at Stop.

    python C:/GithubMaster/loadout/guards/rules/rules.base/install.py <repo>

Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rule_guard  # noqa: E402

if __name__ == "__main__":
    rule_guard.install(Path(sys.argv[1]))
    print("rules.base installed")
