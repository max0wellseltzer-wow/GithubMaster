"""cache.resume: Says once when a resumed or cleared session starts with a different start set from the first start.

    python -B install.py <repo>          copies cache_resume.py and hookkit.py to .claude/hooks/, wires SessionStart
    python -B cache_resume.py --selftest   the proof; exit 0 means it works

Why: card 156 (bred from `cache.handoff` x `cache.freeze`). Cost every session: 0 at start unless different. Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

SCRIPT = "cache_resume.py"


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, SCRIPT, {"SessionStart": ""}, "--hook")



if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("cache.resume installed")
