"""A Python traceback reaches the session with its own frames whole and the library frames counted.

    python <GithubMaster>/loadout/kits/shrink/trace/trace.frames/install.py <repo>

Copies trace_frames.py and kits/hookkit.py to .claude/hooks/ and adds it as a PostToolUse hook for Bash and
PowerShell. Silent unless the cut saves 1,000 bytes or more. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "trace_frames.py", {"PostToolUse": "Bash|PowerShell"})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("trace.frames installed")
