"""Tell every subagent what the session was told at its start: the rules, what exists, what waits on the owner.

    python <GithubMaster>/loadout/kits/limit/subagents/subagents.base/install.py <repo>
    python install.py --selftest

A subagent begins with a blank page. Whatever the workspace's SessionStart hooks print for the session
(house rules, the map of what exists, what the vault is for, memory, questions for Max) a subagent never
sees, so it is the instance most likely to build a second copy or decide what was Max's to decide.
subagent_start.py runs those same hooks when a subagent starts and gives it their output, cut to 4,000
bytes. It holds no rule of its own, so it stacks on anything and stays right as pieces are added.
Safe to run again.
No repo, a flag (`--help`) or a path that is no folder is refused: nothing is written and the two lines above are
printed (selftest).
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/subagent_start.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "subagent_start.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "subagent_start.py", dest)
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")   # the hook asks it which start hooks are in force
    settings_merge.merge(repo, {"SubagentStart": [{"hooks": [{"type": "command", "command": HOOK}]}]})


def selftest() -> int:
    import json
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    settings_merge.merge(repo, {"SessionStart": [{"hooks": [{"type": "command", "command": "echo house rules"}]}]})
    install(repo)
    install(repo)
    hooks = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
    starts = [hook["command"] for group in hooks.get("SubagentStart", []) for hook in group["hooks"]]
    bad += [f"SubagentStart holds {starts} after two installs, not the hook once"] * (starts != [HOOK])
    bad += ["the repo's own SessionStart hook was lost"] * (len(hooks.get("SessionStart", [])) != 1)
    bad += ["subagent_start.py was not copied"] * (not (repo / ".claude" / "hooks" / "subagent_start.py").is_file())
    bad += ["hookkit.py, which the hook reads the wiring with, was not put beside it"] * (not (repo / ".claude" / "hooks" / "hookkit.py").is_file())
    bad += settings_merge.unmade_repo(Path(__file__))    # `install.py --help` once made ./--help/.claude/hooks/
    for item in bad:
        print("  " + item)
    print("SUBAGENTS BASE INSTALL FAILED" if bad else "SUBAGENTS BASE INSTALL OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("subagents.base installed")
