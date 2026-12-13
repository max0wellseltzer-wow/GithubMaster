"""recall.seen: seen.py searches this session's chunk store and prints the chunk and the turn it entered.

Card 039, resting on system 2 and S20. Why: a session that cannot find where it saw a line thirty turns ago reads the
file again. The hook stores each output's lines in the git folder; `python .claude/hooks/recall_seen.py <words>`
prints the chunk and its turn. Cost every session: 0 at start, one hook run a tool call, a store capped at 6000 lines.
Measured: not measured.

    python <GithubMaster>/loadout/kits/find/recall/recall.seen/install.py <repo>      copies recall_seen.py to .claude/hooks/recall_seen.py and
hookkit.py, wires the hook; safe to run again
    python -B recall_seen.py --selftest      must print OK
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "recall_seen.py", {'PostToolUse': ''}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("recall.seen installed")
