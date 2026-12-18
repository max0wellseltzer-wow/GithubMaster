"""handoff.ask: a hook that the questions the last session left open.

    python -B <GithubMaster>/loadout/kits/remember/handoff/handoff.ask/install.py <repo>

Copies handoff_ask.py and hookkit.py to .claude/hooks/ and wires Stop, SessionStart (startup|clear) to run it with --hook. Its selftest is the proof:
python -S -B handoff_ask.py --selftest. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "handoff_ask.py", {"Stop": "", "SessionStart": "startup|clear"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("handoff.ask installed")
