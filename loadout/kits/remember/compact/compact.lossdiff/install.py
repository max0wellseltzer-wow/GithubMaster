"""compact.lossdiff: after a compaction, names what the summary dropped from the talk (card 243).

    python -B <GithubMaster>/loadout/kits/remember/compact/compact.lossdiff/install.py <repo>

Copies compact_lossdiff.py and hookkit.py to .claude/hooks/ and adds it as a PreCompact, PostCompact,
UserPromptSubmit and PostToolUse hook (the first two look, the last two are the first moments Claude can hear it).
The script's own --selftest is the proof. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "compact_lossdiff.py", {"PreCompact": "", "PostCompact": "", "UserPromptSubmit": "", "PostToolUse": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("compact.lossdiff installed")
