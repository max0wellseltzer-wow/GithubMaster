"""route.reader: Past N distinct files read in a task, it tells the lead once to hand the rest to a helper.

Card 041, resting on F4 ($0.060 plus about $0.022 against $0.206, one run each: a lead). Why: a lead that reads a
dozen files itself pays for every one of them in every later turn. N is GHM_READER_N, default 12. Needs
fractal.herdr's fractal_helper.py to act on the advice. Cost every session: 0 at start, one hook run a read or shell call.
Measured: not measured (it dies if lead plus helper costs more than the lead alone, three runs a side).

    python <GithubMaster>/loadout/kits/find/route/route.reader/install.py <repo>      copies route_reader.py to .claude/hooks/route_reader.py and
hookkit.py, wires the hook; safe to run again
    python -B route_reader.py --selftest      must print OK
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "route_reader.py", {'PostToolUse': 'Read|Bash', 'PreToolUse': 'Task'}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.reader installed")
