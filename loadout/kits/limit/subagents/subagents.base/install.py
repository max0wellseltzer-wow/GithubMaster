"""Tell every subagent what the session was told at its start: the rules, what exists, what waits on the owner.

    python <GithubMaster>/loadout/kits/limit/subagents/subagents.base/install.py <repo>

A subagent begins with a blank page. Whatever the workspace's SessionStart hooks print for the session
(house rules, the map of what exists, what the vault is for, memory, questions for Max) a subagent never
sees, so it is the instance most likely to build a second copy or decide what was Max's to decide.
subagent_start.py runs those same hooks when a subagent starts and gives it their output, cut to 4,000
bytes. It holds no rule of its own, so it stacks on anything and stays right as pieces are added.
Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/subagent_start.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "subagent_start.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "subagent_start.py", dest)
    settings_merge.merge(repo, {"SubagentStart": [{"hooks": [{"type": "command", "command": HOOK}]}]})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("subagents.base installed")
