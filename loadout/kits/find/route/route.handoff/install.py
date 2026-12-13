"""route.handoff: before a compaction writes scratch/route/handoff.md (model, open subagents, files given), at most 800 bytes; after one, shows it.

    python -B kits/find/route/route.handoff/install.py <repo>          copies route_handoff.py and hookkit.py to .claude/hooks/, wires the hook
    python -B kits/find/route/route.handoff/route_handoff.py --selftest   the proof: must print OK and exit 0

Card 174. Bred from model-at-resume-check x subagent-brief-memory (mediant). Why: after a compaction the next turn forgets which model and which helpers are running. Copies the script and kits/hookkit.py to .claude/hooks/ and wires
PreCompact: , SessionStart: compact. State lives in the git folder through hookkit load/save, never tracked. Cost every session: two hook runs per compaction; at most 800 bytes after it.
Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "route_handoff.py", {'PreCompact': '', 'SessionStart': 'compact'}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.handoff installed")
