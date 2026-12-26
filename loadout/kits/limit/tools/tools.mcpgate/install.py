"""tools.mcpgate: lists the MCP servers no session called in the last K sessions, with the rule-of-three bound (card 239).

    python -B <GithubMaster>/loadout/kits/limit/tools/tools.mcpgate/install.py <repo>

Copies tools_mcpgate.py to .claude/hooks/ and changes no setting: it is run by hand, against the transcripts. Its own
--selftest is the proof. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "tools_mcpgate.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", Path(repo), "hookkit.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("tools.mcpgate installed")
