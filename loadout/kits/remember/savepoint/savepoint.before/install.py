"""savepoint.before: work that is not committed is copied aside before it can be lost, and can be put back (save_before.py).

    python <GithubMaster>/loadout/kits/remember/savepoint/savepoint.before/install.py <repo>

At the owner's message, when Claude is done, and before a shell command that can throw files away. It refuses nothing and says nothing.
Cost every session: 0 bytes, ever. Computer time: about 30 ms a message where nothing changed, 0.1 to 0.3 s in a repo of 13,000 files.
Copies save_before.py, savepoint.prompt's save_point.py and kits/hookkit.py to .claude/hooks/. Needs git. Stacks on anything but
savepoint.prompt, whose copies it makes itself.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE.parent / "savepoint.prompt", repo, "save_point.py")
    settings_merge.kit(HERE, repo, "save_before.py", {"UserPromptSubmit": "", "PreToolUse": "Bash|PowerShell|Monitor", "Stop": ""})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("savepoint.before installed")
