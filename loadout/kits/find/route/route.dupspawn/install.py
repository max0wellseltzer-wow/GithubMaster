"""route.dupspawn: refuses a helper (Agent, once named Task) whose brief, with ids and spaces removed, was already sent this session, with nothing changed since.

    python -B kits/find/route/route.dupspawn/install.py <repo>          copies route_dupspawn.py and hookkit.py to .claude/hooks/, wires the hook
    python -B kits/find/route/route.dupspawn/route_dupspawn.py --selftest   the proof: must print OK and exit 0

Card 172. Bred from route.dispatch x route.cardpatch (mediant). Why: the same job sent twice doubles its cost and its answers disagree. Copies the script and kits/hookkit.py to .claude/hooks/ and wires
PreToolUse: Agent|Task. State lives in the git folder through hookkit load/save, never tracked. Cost every session: one hook run per spawn; 0 at start.
Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "route_dupspawn.py", {'PreToolUse': 'Agent|Task'}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.dupspawn installed")
