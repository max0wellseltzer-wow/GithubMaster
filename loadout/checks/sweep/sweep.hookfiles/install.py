"""Install the hook-file sweep (sweep_hookfiles.py): files hooks write under .claude/ stop showing in `git status`.

    python <GithubMaster>/loadout/checks/sweep/sweep.hookfiles/install.py <repo>
    python install.py --selftest

Copies sweep_hookfiles.py and kits/hookkit.py to .claude/hooks/ and adds it as a Stop and a SessionStart hook.
Untracked hook files directly in .claude/ (error-atlas.jsonl, prompts.log, *-state.json, names in GHM_HOOKFILES)
go to .git/info/exclude: this clone's own ignore list, never committed. Tracked files are never touched. One line
of context per file, once. Files a session leaves uncommitted on purpose: `python .claude/hooks/sweep_hookfiles.py
keep PATH...` lists them in <git dir>/info/keep-uncommitted and hides them from git status (untracked: exclude;
tracked: skip-worktree), so no Stop check sends the session back for them; `unkeep` undoes it.
Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "loadout")))
from plain_install import installer  # noqa: E402

install = installer(__file__, "sweep_hookfiles.py", {"Stop": "", "SessionStart": ""})


def selftest() -> int:
    return install.selftest()


if __name__ == "__main__":
    install.main(__doc__)
