"""budget.tide+hold: after a long break, hold the first message once when it would pay for a big conversation again.

    python -B install.py <repo>          copies tide_hold.py and hookkit.py to .claude/hooks/, wires UserPromptSubmit
    python -B install.py --selftest      the hook's own selftest, and an install run twice

Why: in 14 days of real sessions on Max's PC (rewindGHM.py, 2026-12-26: 238 sessions, 20,192 requests) 23% of the bill
at list prices was conversations written to the cache again, 207 of the 241 times after a pause. budget.tide advises in
the context, after that is paid; this asks the owner before. Cost: one hook run a prompt, 0 tokens, ever: a held message
reaches no model, and what it says is shown to the owner only.
Measured: not how often he then starts fresh. GHM_TIDE_HOLD sets the size it holds at (150000), -1 switches it off.
Stacks on anything, budget.tide included. Safe to run again.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "tide_hold.py", {"UserPromptSubmit": ""}, "--hook")


def selftest() -> int:
    with tempfile.TemporaryDirectory() as t:
        for _ in range(2):
            install(Path(t))
        hooks = json.loads((Path(t) / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
        if [len(g["hooks"]) for g in hooks.get("UserPromptSubmit", [])] != [1]:
            print(f"  two installs left {hooks}")
            return 1
    return subprocess.call([sys.executable, "-B", str(HERE / "tide_hold.py"), "--selftest"])


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("budget.tide+hold installed")
