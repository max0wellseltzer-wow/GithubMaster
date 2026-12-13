"""Install the plugin drift note (plugins_drift.py): an edit a plugin is built from says which plugin to rebuild.

    python <GithubMaster>/loadout/kits/limit/plugins/plugins.drift/install.py <repo>

Copies plugins_drift.py and kits/hookkit.py to .claude/hooks/ and adds it as a PostToolUse hook on file edits.
Only speaks in a repo with loadout/plugins/pluginGHM.py (GithubMaster and its clones), once per plugin per
session. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "plugins_drift.py", {"PostToolUse": "Write|Edit|MultiEdit|NotebookEdit"})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("plugins.drift installed")
