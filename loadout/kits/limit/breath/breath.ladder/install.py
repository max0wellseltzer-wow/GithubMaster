"""Install save_ladder.py: work is told, then held, at three save rungs (commit, push, merge), in any kind of workspace.

    python <GithubMaster>/loadout/kits/limit/breath/breath.ladder/install.py <repo>
    python install.py --selftest

Stop and UserPromptSubmit tell (commit, push, merge lines in save_ladder.py); PreToolUse (Write|Edit|MultiEdit|
NotebookEdit|Bash) refuses NEW files past a hard line. applyGHM installs it under every stack (--without breath.ladder
leaves it out). Copies the script and kits/hookkit.py to .claude/hooks/. State in the git folder. Safe to run again.
Only the Stop line speaks unless GHM_SAVE is set (the owner's default since 2026-12-19), so the two other events start no
python until it is: they did, for nothing, at every prompt, edit and shell command (2026-12-26).
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "save_ladder.py", {"Stop": ""})
    settings_merge.kit(HERE, repo, "save_ladder.py", {"UserPromptSubmit": "", "PreToolUse": "Write|Edit|MultiEdit|NotebookEdit|Bash"},
                       unless="GHM_SAVE")


def selftest() -> int:
    """The lines as a shell runs them: with GHM_SAVE empty no python starts for a prompt or an edit, set to `on` a new
    file past the hard line is refused as before, and an older install's plain lines are replaced, never doubled."""
    import json
    import os
    import subprocess
    import tempfile
    bad = []
    shell = settings_merge.git_bash()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp).resolve()
        who = {**settings_merge.unsigned(), **{f"GIT_{r}_{p}": "t@t.invalid" for r in ("AUTHOR", "COMMITTER") for p in ("NAME", "EMAIL")}}
        run = lambda *a: subprocess.run(["git", *a], cwd=repo, env=who, capture_output=True)  # noqa: E731
        run("init", "-q", "--template="), run("commit", "-qm", "first", "--allow-empty", "--no-verify")
        settings_merge.kit(HERE, repo, "save_ladder.py", {"Stop": "", "UserPromptSubmit": "", "PreToolUse": "Write|Edit|MultiEdit|NotebookEdit|Bash"})
        install(repo)
        install(repo)
        hooks = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
        lines = {event: [h["command"] for g in groups for h in g["hooks"]] for event, groups in hooks.items()}
        bad += [f"{event}: {len(held)} lines, not one" for event, held in lines.items() if len(held) != 1]
        bad += ["Stop sleeps too"] * ("GHM_SAVE" in lines["Stop"][0])
        for n in range(30):                                     # past the hard line of 25 files
            (repo / f"f{n}.txt").write_text("x\n", encoding="utf-8")
        ask = json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Write", "tool_input": {"file_path": str(repo / "new.txt")}, "cwd": str(repo), "session_id": "s"})
        for mode, held in (("", False), ("on", True)):
            done = subprocess.run([shell, "-c", lines["PreToolUse"][0]], input=ask, capture_output=True, text=True, encoding="utf-8", cwd=repo,
                                  env={**who, "CLAUDE_PROJECT_DIR": repo.as_posix(), "GHM_SAVE": mode}) if shell else None
            bad += [f"GHM_SAVE={mode!r}: exit {done.returncode}, said {done.stdout[:120]!r} {done.stderr[-120:]!r}"] * bool(done and (done.returncode or ('"deny"' in done.stdout) != held))
    for line in bad:
        print("  " + line)
    print("BREATH LADDER INSTALL " + ("FAILED" if bad else "OK"))
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("breath.ladder installed")
