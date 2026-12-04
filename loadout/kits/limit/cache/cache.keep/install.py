"""Have /model ask, with the cost, before a mid-session switch empties a warm prompt cache.

    python <GithubMaster>/loadout/kits/limit/cache/cache.keep/install.py <repo>

Copies cache_keep.py to .claude/hooks/ and adds one PreModelSwitch hook (its docstring says when it asks
and when it stays silent). It runs only when a model switch is attempted: no cost per turn, per command
or at session start. Needs a Claude Code that has the PreModelSwitch event; on an older one the hook is
never called and nothing changes. Stacks on anything. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/cache_keep.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "cache_keep.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "cache_keep.py", dest)
    settings_merge.merge(repo, {
        "PreModelSwitch": [{"hooks": [{"type": "command", "command": HOOK}]}],
    })


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("cache.keep installed")
