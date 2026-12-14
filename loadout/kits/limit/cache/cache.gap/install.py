"""cache.gap: Says once a prompt starts after the prompt cache window has lapsed since the last Stop.

    python -B install.py <repo>          copies cache_gap.py and hookkit.py to .claude/hooks/, wires Stop and UserPromptSubmit
    python -B cache_gap.py --selftest   the proof; exit 0 means it works

Why: card 151 (bred from `cache.keep` x `timebox.minutes`). Cost every session: one line only on a lapse. Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

SCRIPT = "cache_gap.py"


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, SCRIPT, {"Stop": "", "UserPromptSubmit": ""}, "--hook")



if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("cache.gap installed")
