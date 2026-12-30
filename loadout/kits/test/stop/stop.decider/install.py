"""When a session's checks pass, tell it once that it may be done, so no turns go to proving the same pass again.

    python <GithubMaster>/loadout/kits/test/stop/stop.decider/install.py <repo>
    python install.py --selftest

Copies stop_decider.py to .claude/hooks/ and adds it as a PostToolUse and PostToolUseFailure hook on Bash and PowerShell (a
failing command arrives only as the second); stop_decider.py's docstring
says which commands count as checks and what counts as a pass. Why: TOLL (ticket 25): every turn after the work is
done re-reads the whole context; ticket 13's idea #8 ("stop.decider: turns after the tests first pass") and the
soup's Kill reactors (brain's primordial soup: falsify, then stop). nearest: trim.quiet (a passing check printed as
one line); delta: what to do next, not how much is shown; both can stand together. nearest: the `tests-once` rule
(workshop/vaults/rules/); delta: code that sees the pass, against words the session must remember.
Cost every session: nothing at start; one hook process after each shell command; one line when it acts.
Stacks on anything. Safe to run again. Measured (ticket 25, long task, 1 run): a TIE with lean-long (-5%). A stackable, in no preset.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/stop_decider.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "stop_decider.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "stop_decider.py", dest)
    settings_merge.merge(repo, {event: [{"matcher": "Bash|PowerShell", "hooks": [{"type": "command", "command": HOOK}]}]
                                for event in ("PostToolUse", "PostToolUseFailure")})
    settings_merge.ignore(repo, [".claude/ledger/"], "stop.decider")


def selftest() -> int:
    import json
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    wired = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
    bad += ["not wired once each to PostToolUse and PostToolUseFailure"] * (
        [len(wired.get(event, [])) for event in ("PostToolUse", "PostToolUseFailure")] != [1, 1])
    said = subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude" / "hooks" / "stop_decider.py")], capture_output=True,
                          text=True, encoding="utf-8", input=json.dumps({"session_id": "s", "tool_input": {"command": "pytest -q"},
                                                                         "tool_response": {"stdout": "5 passed"}})).stdout
    bad += ["a pass in a real call was not told"] * ("stop.decider" not in said)
    bad += ["the hook script's own test fails"] * subprocess.run(
        [sys.executable, "-S", "-B", str(HERE / "stop_decider.py"), "--selftest"], capture_output=True).returncode
    bad += settings_merge.unmade_repo(Path(__file__))    # no repo, a flag or no folder: refused, nothing written
    for item in bad:
        print("  " + item)
    print("STOP DECIDER FAILED" if bad else "STOP DECIDER OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("stop.decider installed")
