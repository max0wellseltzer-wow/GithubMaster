"""Give a repo RTK: shell commands are rewritten to their `rtk` form, so their output reaches the session
filtered and shorter (`rtk gain` shows what was saved).

    python C:/GithubMaster/loadout/kits/rtk/rtk.base/install.py <repo>

Needs rtk on PATH. Adds two PreToolUse Bash hooks:
  `rtk hook claude`   rtk's own processor. It leaves a command alone when a deny rule covers it and never
                      auto-approves one an ask rule covers (probed 2026-11-16, rtk 1.2.0).
  rtk_guard.py        closes the hole rtk opens: `rtk git reset --hard` is matched by no rule written for
                      `git reset --hard`. It applies the deny and ask rules to the command with `rtk` taken
                      off, at run time, so install order does not matter. See its docstring.
`rtk run` and `rtk bypass` execute any command string, so they are denied outright.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G / "kits" / "settings" / "settings.base"))
import settings_merge  # noqa: E402

GUARD = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/rtk_guard.py"'


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    if not shutil.which("rtk"):
        raise SystemExit("REFUSED: rtk.base needs rtk installed first (winget install rtk-ai.rtk).")
    dest = repo / ".claude" / "hooks" / "rtk_guard.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "rtk_guard.py", dest)
    settings_merge.merge(repo, {"PreToolUse": [
        {"matcher": "Bash", "hooks": [{"type": "command", "command": GUARD}]},
        {"matcher": "Bash", "hooks": [{"type": "command", "command": "rtk hook claude"}]},
    ]}, ["Bash(rtk run*)", "Bash(rtk bypass*)"])


if __name__ == "__main__":
    install(Path(sys.argv[1]))
    print("rtk.base installed")
