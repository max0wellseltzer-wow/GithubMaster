"""Install the CI explainer (watch_ci.py): at session start, why CI failed on HEAD, in one line, once per reason.

    python <GithubMaster>/loadout/kits/watch/watch/watch.ci/install.py <repo>

Copies watch_ci.py and kits/hookkit.py to .claude/hooks/ and adds it as a SessionStart hook. It needs the `gh` CLI
and a github.com origin; without them it stays silent. Billing stops ("spending limit", "payments have failed")
are named as billing, not as broken code. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "watch_ci.py", {"SessionStart": "startup|clear|resume"})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("watch.ci installed")
