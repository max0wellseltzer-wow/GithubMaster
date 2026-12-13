"""Install the hook-file sweep (sweep_hookfiles.py): files hooks write under .claude/ stop showing in `git status`.

    python <GithubMaster>/loadout/checks/sweep/sweep.hookfiles/install.py <repo>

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

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "sweep_hookfiles.py", {"Stop": "", "SessionStart": ""})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("sweep.hookfiles installed")
