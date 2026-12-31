"""route.stoploss: tells one subagent once when its tool-result bytes pass its cap (200,000).

    python -B kits/find/route/route.stoploss/install.py <repo>          copies route_stoploss.py and hookkit.py to .claude/hooks/, wires the hook
    python -B kits/find/route/route.stoploss/route_stoploss.py --selftest   the proof: must print OK and exit 0

Card 170. Bred from route.allowance x subagent-loadout-trim (mediant). Why: one helper that reads far more than its share can use up a session's budget without anyone seeing it. Copies the script and kits/hookkit.py to .claude/hooks/ and wires
PostToolUse: . State lives in the git folder through hookkit load/save, never tracked. Cost every session: one hook run per tool call inside a subagent; 0 at start.
Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "route_stoploss.py", {'PostToolUse': ''}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.stoploss installed")
