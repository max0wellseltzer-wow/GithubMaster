"""route.scopefence: flags a write by a subagent outside the paths its delegation row named; exits as a refusal in strict mode.

    python -B kits/find/route/route.scopefence/install.py <repo>          copies route_scopefence.py and hookkit.py to .claude/hooks/, wires the hook
    python -B kits/find/route/route.scopefence/route_scopefence.py --selftest   the proof: must print OK and exit 0

Card 175. Bred from approval-under-delegation-gap x route.reader (pollination). Why: a worker can write outside the files its brief named and nobody sees it. Copies the script and kits/hookkit.py to .claude/hooks/ and wires
PreToolUse: Write|Edit. State lives in the git folder through hookkit load/save, never tracked. Cost every session: one hook run per write; 0 at start.
Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "route_scopefence.py", {'PreToolUse': 'Write|Edit'}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.scopefence installed")
