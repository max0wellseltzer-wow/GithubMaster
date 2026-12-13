"""route.returncap: saves a subagent report over 3,000 bytes whole to scratch/route/returns and hands the parent its head.

    python -B kits/find/route/route.returncap/install.py <repo>          copies route_returncap.py and hookkit.py to .claude/hooks/, wires the hook
    python -B kits/find/route/route.returncap/route_returncap.py --selftest   the proof: must print OK and exit 0

Card 173. Bred from route.reader x subagents.lean (heterosis). Why: a long report fills the parent's context; the rest is needed only sometimes. Copies the script and kits/hookkit.py to .claude/hooks/ and wires
SubagentStop: . State lives in the git folder through hookkit load/save, never tracked. Cost every session: one hook run per subagent stop; 0 at start.
Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "route_returncap.py", {'SubagentStop': ''}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.returncap installed")
