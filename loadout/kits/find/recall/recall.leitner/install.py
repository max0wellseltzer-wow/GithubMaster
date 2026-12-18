"""recall.leitner: wires recall_leitner.py as a PostToolUse and PostToolUseFailure hook on every tool call, with hookkit.
Card 218 of breed batch 03; bred from memory.tiers x spaced-repetition (Leitner boxes move by success, not count).

    python <GithubMaster>/loadout/kits/find/recall/recall.leitner/install.py <repo>

The hook must see the call after a memory Read, so its matcher is every tool; a failed call fires only
PostToolUseFailure, so without it no note ever moves down. Boxes live in the git folder.
Cost every session: 0 bytes at start; one hook run per tool call (a state read and write only on a memory read or a
pending settle). Measured: not measured. Safe to run again. The script's --selftest is the proof.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, Path(repo), "recall_leitner.py", {"PostToolUse": "", "PostToolUseFailure": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("recall.leitner installed")
