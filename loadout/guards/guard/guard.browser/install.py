"""guard.browser: names the page element a browser snapshot must not be obeyed on, asks before it is clicked, and keeps a browser off secret files.

    python <GithubMaster>/loadout/guards/guard/guard.browser/install.py <repo>

PostToolUse and PreToolUse on Bash, PowerShell, Monitor, Read and MCP tools. Copies guard_browser.py,
guard_injection.py (whose signs it reads) and kits/hookkit.py to .claude/hooks/. Stacks on guard.injection, which
reads the whole result; this one reads each element and stands before the click. Safe to run again.
Cost every session: 0 bytes at start; one python -S run before and one after each matched call; 0 tokens when clean.
Measured on planted snapshots (not a bench row): see guard_browser.py's limits; it misses what guard.injection's signs miss.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

TOOLS = "Bash|PowerShell|Monitor|Read|mcp__.*"


def install(repo: Path) -> None:
    settings_merge.place(HERE.parent / "guard.injection", repo, "guard_injection.py")
    settings_merge.kit(HERE, repo, "guard_browser.py", {"PreToolUse": TOOLS, "PostToolUse": TOOLS}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("guard.browser installed")
