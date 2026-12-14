"""Tell every session, once per level, how much of Max's plan window is spent (70, 85, 95%), without any model call.

    python <GithubMaster>/loadout/kits/limit/budget/budget.plan/install.py <repo>
    python install.py --selftest

Why: on 2026-11-25 bench runs used up Max's week, and on 2026-12-02/03 his 7-day window stood at 86-99% while six
sessions kept working unaware; only the bench's --plan-stop looked (ticket 36). Copies plan_guard.py and
kits/hookkit.py to .claude/hooks/ and wires it to SessionStart and UserPromptSubmit. It reads the newest plan reading
it can find (the status line's log on Max's PC, the bench's probe readings, the repo's bench rows; plan_guard.py's
docstring names them) and adds one line when a window has reached a level the session was not yet told: keep turns
small, then no bench or fan-out without Max's yes, then finish and stop. Never blocks. State lives in the git folder.
Cost every session: one hook run a prompt reading the tail of up to three small files; into context nothing under 70%,
then at most three lines a session. Stacks on anything. Safe to run again. Not measured on the bench: it acts only
when the week is spent, where the bench must not run.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "plan_guard.py", {"SessionStart": "", "UserPromptSubmit": ""})


def selftest() -> int:
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    hooks = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
    bad += [f"{name}: not one hook after two installs" for name in ("SessionStart", "UserPromptSubmit") if len(hooks.get(name, [])) != 1]
    bad += ["hookkit.py was not copied beside the hook"] * (not (repo / ".claude" / "hooks" / "hookkit.py").is_file())
    bad += ["the hook script's own test fails"] * subprocess.run(
        [sys.executable, "-S", "-B", str(repo / ".claude" / "hooks" / "plan_guard.py"), "--selftest"], capture_output=True).returncode
    bad += settings_merge.unmade_repo(Path(__file__))    # no repo, a flag or no folder: refused, nothing written
    for item in bad:
        print("  " + item)
    print("BUDGET PLAN FAILED" if bad else "BUDGET PLAN OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("budget.plan installed")
