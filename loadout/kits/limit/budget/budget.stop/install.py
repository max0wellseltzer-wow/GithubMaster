"""budget.stop: past the token limit in the meter's file, tell the session once to write its packet and stop.

    python -B install.py <repo>          copies budget_stop.py and hookkit.py to .claude/hooks/, wires Stop and PreToolUse
    python -B install.py --selftest      the hook's own selftest

Card 059 (limit/budget; bred from budget.cap, which tells the owner, and budget.meter, whose file it reads). Why: a long
task is re-read at every turn (budget.meter's price), and a session left past its limit costs more than a packet and a
fresh start; budget.cap only tells the owner, this one tells the session. Needs budget.meter installed to have a meter
file: without it, silent. The limit is GHM_STOP_TOKENS in the settings env, which the owner sets (unset = off).
It never cuts a task under its limit and never stops a write (PreToolUse is silent on Write/Edit).
Cost every session: one small file read at each Stop and each tool call (0 at start). Measured: not measured.
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "budget_stop.py", {"Stop": "", "PreToolUse": ""}, "--hook")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(subprocess.call([sys.executable, "-B", str(HERE / "budget_stop.py"), "--selftest"]))
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("budget.stop installed")
