"""timebox.turns: Once a session passes N tool calls, says once: more turns do not make the answer more right; stop, name what blocks Done, re-brief or ask.

The hook itself is timebox_turns.py beside this file, built on loadout/kits/hookkit.py; its selftest is the proof.

    python -B install.py <repo>          copies timebox_turns.py and hookkit.py to .claude/hooks/, wires the hooks
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "timebox_turns.py", {'PostToolUse': ''}, "--hook")
    settings_merge.place(HERE, repo, "timebox_turns.json")        # the threshold; edit `after` there


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("timebox.turns installed")
