"""guard.taint: after a turn has read outside text, a push, a send or a write to standing instructions is asked about.

    python <GithubMaster>/loadout/guards/guard/guard.taint/install.py <repo>

UserPromptSubmit (a person's message ends the turn), PostToolUse (marks a turn that read the web, a connector or a
GitHub issue) and PreToolUse on the tools that can send or write. Asks, never refuses: where no one can answer, Claude
Code takes that as a refusal, so leave it off unattended runs that must push. Copies guard_taint.py and
kits/hookkit.py to .claude/hooks/. Stacks on anything; guard.injection beside it still names attack wording.
Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

SEEN = "Bash|PowerShell|Monitor|WebFetch|WebSearch|mcp__.*"
STOPPED = "Bash|PowerShell|Monitor|Write|Edit|MultiEdit|NotebookEdit|mcp__.*"


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "guard_taint.py", {"UserPromptSubmit": "", "PostToolUse": SEEN, "PreToolUse": STOPPED}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("guard.taint installed")
