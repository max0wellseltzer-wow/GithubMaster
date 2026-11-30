"""Give a repo RTK: shell commands are rewritten to their `rtk` form, so their output reaches the session
filtered and shorter (`rtk gain` shows what was saved).

    python <GithubMaster>/loadout/kits/shrink/rtk/rtk.base/install.py <repo>

Needs rtk on PATH. Adds two PreToolUse Bash hooks:
  `rtk hook claude`   rtk's own processor. It leaves a command alone when a deny rule covers it and never
                      auto-approves one an ask rule covers (probed 2026-11-16, rtk 1.2.0).
  rtk_guard.py        closes the hole rtk opens: `rtk git reset --hard` is matched by no rule written for
                      `git reset --hard`. It applies the deny and ask rules to the command with `rtk` taken
                      off, at run time, so install order does not matter. See its docstring.
`rtk run` and `rtk bypass` execute any command string, so they are denied outright.
And one SessionStart hook, `rtk_guard.py --start`: every session is told RTK is on and what it saved, or
that it is off and why, and a hook that went missing is put back. Nobody has to keep RTK on by hand.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

GUARD = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/rtk_guard.py"'


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    if not shutil.which("rtk"):
        raise SystemExit("REFUSED: rtk.base needs rtk installed first. Install it: ghm ready <repo> --install-tools (or loadout/readyGHM.py; every system's command is in loadout/README.md).")
    dest = repo / ".claude" / "hooks" / "rtk_guard.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "rtk_guard.py", dest)
    settings_merge.merge(repo, {"PreToolUse": [
        {"matcher": "Bash", "hooks": [{"type": "command", "command": GUARD}]},
        {"matcher": "Bash", "hooks": [{"type": "command", "command": "rtk hook claude"}]},
    ], "SessionStart": [{"hooks": [{"type": "command", "command": GUARD + " --start"}]}],
    }, ["Bash(rtk run*)", "Bash(rtk bypass*)"])
    # rtk looks for its hook in the user's settings only, finds none, and says so on the commands it shortens.
    settings_merge.env(repo, {"RTK_SUPPRESS_HOOK_WARNING": "1"})
    # where this GithubMaster is, for the hook that puts a missing hook back; written again on every install
    settings_merge.env(repo, {"GHM_HOME": G.parent.as_posix()}, replace=True)


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1].startswith("-") or not Path(sys.argv[1]).is_dir():
        # `install.py --selftest` once made a folder named --selftest and installed into it (2026-11-25)
        sys.exit("usage: install.py <repo>   (an existing folder; this piece has no selftest of its own)")
    install(Path(sys.argv[1]))
    print("rtk.base installed")
