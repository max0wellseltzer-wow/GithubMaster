"""Install the silence watch (watch_silence.py): after 5 silent minutes the session tells the owner what it is doing.

    python <GithubMaster>/loadout/kits/watch/watch/watch.silence/install.py <repo>

Copies watch_silence.py and kits/hookkit.py to .claude/hooks/ and adds it as a PostToolUse hook. Reads only the
transcript's last 512 KB; one line of context per silence. GHM_SILENCE_MINUTES changes the 5. Stacks on
anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "watch_silence.py", {"PostToolUse": ""})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("watch.silence installed")
