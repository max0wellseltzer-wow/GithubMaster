"""tools.codemode: After the same edit in N files it says once: do the rest with one command.

Card 038, resting on ticket 16 item 29 and S9. Why: thirty like edits cost thirty turns where one script costs one.
Speaks at most once a session (N is GHM_CODEMODE_N, default 4). Cost every session: 0 at start, one hook run an edit.
Seen in Claude Code with a scripted model (2026-12-24): one edit made in 12 files cost twice what stopping after 4 does.

    python <GithubMaster>/loadout/kits/limit/tools/tools.codemode/install.py <repo>      copies tools_codemode.py to .claude/hooks/tools_codemode.py and
hookkit.py, wires the hook; safe to run again
    python -B tools_codemode.py --selftest      must print OK
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "tools_codemode.py", {'PostToolUse': 'Edit'}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("tools.codemode installed")
