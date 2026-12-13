"""route.delegid: stamps each Task spawn with an id, logs it, and adds [d:<id>] to the brief.

    python -B kits/find/route/route.delegid/install.py <repo>          copies route_delegid.py and hookkit.py to .claude/hooks/, wires the hook
    python -B kits/find/route/route.delegid/route_delegid.py --selftest   the proof: must print OK and exit 0

Card 168. Bred from approval-under-delegation-gap x route.dispatch (symbiogenesis). Why: a decision made under a delegation cannot be traced to it afterwards without an id written at the spawn. Copies the script and kits/hookkit.py to .claude/hooks/ and wires
PreToolUse: Task. State lives in the git folder through hookkit load/save, never tracked. Cost every session: one hook run per spawn; 13 bytes added to each brief.
Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "route_delegid.py", {'PreToolUse': 'Task'}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.delegid installed")
