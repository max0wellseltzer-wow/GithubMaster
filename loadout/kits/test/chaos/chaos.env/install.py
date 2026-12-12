"""Give a repo's sessions a tool that finds what a command quietly depends on: time zone, locale, hash seed, cwd, HOME.

    python <GithubMaster>/loadout/kits/test/chaos/chaos.env/install.py <repo>

Copies chaos_env.py and kits/hookkit.py to .claude/hooks/. No hook: a session runs
`python -S -B .claude/hooks/chaos_env.py -- <command>`. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "chaos_env.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("chaos.env installed")
