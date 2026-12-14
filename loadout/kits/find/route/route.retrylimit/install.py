"""route.retrylimit: counts failed reports per job and says stop and ask at the third.

    python -B kits/find/route/route.retrylimit/install.py <repo>          copies route_retrylimit.py and hookkit.py to .claude/hooks/, wires the hook
    python -B kits/find/route/route.retrylimit/route_retrylimit.py --selftest   the proof: must print OK and exit 0

Card 176. Bred from route.bargain x broadcast-spawn (meiosis). Why: a job re-spawned again and again after failing spends without end. Copies the script and kits/hookkit.py to .claude/hooks/ and wires
SubagentStop: . State lives in the git folder through hookkit load/save, never tracked. Cost every session: one hook run per subagent stop; 0 at start.
Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "route_retrylimit.py", {'SubagentStop': ''}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.retrylimit installed")
