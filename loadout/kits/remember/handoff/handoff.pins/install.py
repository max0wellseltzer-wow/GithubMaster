"""handoff.pins: a summary's block that copies a repo file becomes a pointer to that file's lines.

    python -B <GithubMaster>/loadout/kits/remember/handoff/handoff.pins/install.py <repo>

Copies pins.py to .claude/hooks/. Run it by hand: python -S -B .claude/hooks/pins.py SUMMARY. The script's selftest is
the proof: python -S -B pins.py --selftest. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "pins.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("handoff.pins installed")
