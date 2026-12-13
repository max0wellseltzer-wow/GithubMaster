"""budget.tide: after a pause longer than the cache's lifetime, price re-reading the context against a fresh start.

    python -B install.py <repo>          copies budget_tide.py and hookkit.py to .claude/hooks/, wires UserPromptSubmit
    python -B install.py --selftest      the hook's own selftest

Card 060 (limit/budget; bred from budget.meter, whose file prices the cold turn, and the far parent tiche; S1: a
1-hour cache write is 2 times input). Why: after a pause the cache is gone and the next turn writes the whole
context again; a packet and a fresh start may cost far less. Advice only, in one line of context at that prompt.
Needs budget.meter for its file; without it, silent. Cost every session: one hook run a prompt (a small file read and
write); 0 at start. Measured: not measured (the card's kill test, a planted 70-minute pause, has not been run).
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "budget_tide.py", {"UserPromptSubmit": ""}, "--hook")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(subprocess.call([sys.executable, "-B", str(HERE / "budget_tide.py"), "--selftest"]))
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("budget.tide installed")
