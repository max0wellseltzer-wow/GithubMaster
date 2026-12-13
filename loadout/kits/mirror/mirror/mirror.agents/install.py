"""Other agents (Codex, Cursor, Gemini) get the rules this workspace's Claude follows, as a block for AGENTS.md.

    python <GithubMaster>/loadout/kits/mirror/mirror/mirror.agents/install.py <repo>

Copies mirror_agents.py and kits/hookkit.py to .claude/hooks/. No hook: run
`python .claude/hooks/mirror_agents.py` and paste what it prints into AGENTS.md. It never writes AGENTS.md itself,
because rules.base refuses a session that writes a rule file. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "mirror_agents.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("mirror.agents installed: python .claude/hooks/mirror_agents.py prints the block for AGENTS.md")
