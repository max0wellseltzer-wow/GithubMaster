"""route.rolecard: adds the per-role card from route/roles.toml to a Task brief that names the role; `route_rolecard.py <role>` prints it.

    python -B kits/find/route/route.rolecard/install.py <repo>          copies route_rolecard.py and hookkit.py to .claude/hooks/, wires the hook
    python -B kits/find/route/route.rolecard/route_rolecard.py --selftest   the proof: must print OK and exit 0

Card 171. Bred from subagents.lean x subagent-brief-memory (grafting). Why: a reviewer, a searcher and a builder need different minimum files and rules; a brief rarely lists them. Copies the script and kits/hookkit.py to .claude/hooks/ and wires
PreToolUse: Task. State lives in the git folder through hookkit load/save, never tracked. Cost every session: one hook run per spawn; card at most 500 bytes.
Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "route_rolecard.py", {'PreToolUse': 'Task'}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.rolecard installed")
