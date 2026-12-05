"""Give each session one goal, said once when it is set and again after a compaction, never on every prompt.

    python <GithubMaster>/loadout/kits/limit/goal/goal.line/install.py <repo>
    python install.py --selftest

Deep Work's time block, for a session: one task inside the wall. The owner starts a message with
`goal: <one line> | done: <command>`; the hook says it back once, keeps it in the checkout's git folder, puts it
in front of the session again right after a compaction, and tells the compaction summary to keep it word for
word. A second goal in the same session is named as one, with the reminder that /clear is free. It refuses
nothing and calls no model. What each hook does: goal_line.py's docstring. kits/remember/shutdown/shutdown.stub carries
the goal into the next session when both are installed. Stacks on anything. Safe to run again.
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

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/goal_line.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "goal_line.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "goal_line.py", dest)
    settings_merge.merge(repo, {
        "UserPromptSubmit": [{"hooks": [{"type": "command", "command": HOOK + " --prompt"}]}],
        "SessionStart": [{"hooks": [{"type": "command", "command": HOOK + " --start"}]}],
        "PreCompact": [{"hooks": [{"type": "command", "command": HOOK + " --compact"}]}],
    })


def selftest() -> int:
    import json
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    hooks = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
    for event, flag in (("UserPromptSubmit", "--prompt"), ("SessionStart", "--start"), ("PreCompact", "--compact")):
        commands = [hook["command"] for group in hooks.get(event, []) for hook in group["hooks"]]
        bad += [f"{event} holds {commands} after two installs, not the hook once with {flag}"] * (commands != [f"{HOOK} {flag}"])
    bad += ["goal_line.py was not copied"] * (not (repo / ".claude" / "hooks" / "goal_line.py").is_file())
    bad += settings_merge.unmade_repo(Path(__file__))    # `install.py --help` once made ./--help/.claude/hooks/
    for item in bad:
        print("  " + item)
    print("GOAL LINE INSTALL FAILED" if bad else "GOAL LINE INSTALL OK (3 hooks, each once)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("goal.line installed")
