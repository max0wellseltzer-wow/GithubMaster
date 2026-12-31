"""Install savepoint.autosave: after each edit on a claude/* branch, that one file is committed as a WIP commit and
pushed to the session's own branch, so a reclaimed cloud container loses nothing.

Why: cloud containers are reclaimed and uncommitted work goes with them. Session cards
workshop/vaults/sessions/cards/2026-12-05_TfzWn69i.md (22 staged files never committed), 2026-12-04_DyMecvPp.md,
2026-12-04_wfqtkYSX.md, 2026-12-04_Gmes93R7.md, 2026-12-04_FPTyssuW.md, 2026-11-28_QUxzgFRq.md, 2026-11-29_EEsHCekd.md.
The same hook runs in the brain repo since max0wellseltzer-wow/brain#20; this is its port, not a second design.
Cost every session: 0 bytes at start; one PostToolUse run per Edit/Write/MultiEdit/NotebookEdit (four or five git
calls, one background push); one per Stop (commits only what was staged); one per startup (reads refs, may
print one line). Never on master/main: only a claude/* branch. Files on the keep list
(sweep.hookfiles `keep`) are never committed. Off: GHM_AUTOSAVE=0 (or AUTOSAVE=0, brain's switch).
Measured: not measured (the selftest is the proof).

    python -B install.py <repo>          copies savepoint_autosave.py and hookkit.py to .claude/hooks/, wires the hook
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "savepoint_autosave.py", {"PostToolUse": "Edit|Write|MultiEdit|NotebookEdit", "Stop": "", "SessionStart": "startup"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("savepoint.autosave installed")
