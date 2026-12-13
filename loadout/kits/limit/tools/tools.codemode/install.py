"""tools.codemode: After N like tool calls in a row it says once: write one script.

Card 038, resting on ticket 16 item 29 and S9. Why: thirty like edits cost thirty turns where one script costs one.
Speaks at most once a session (N is GHM_CODEMODE_N, default 8). Cost every session: 0 at start, one hook run a tool call.
Measured: not measured (it dies if turns do not drop on a task of 30 like edits).

    python <GithubMaster>/loadout/kits/limit/tools/tools.codemode/install.py <repo>      copies tools_codemode.py to .claude/hooks/tools_codemode.py and
hookkit.py, wires the hook; safe to run again
    python -B tools_codemode.py --selftest      must print OK
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "tools_codemode.py", {'PostToolUse': ''}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("tools.codemode installed")
