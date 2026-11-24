"""A check that a session's start text is the same from one start to the next, so the prompt cache after it holds.

    python <GithubMaster>/loadout/kits/cache/cache.lint/install.py <repo> [--check]
    python install.py --selftest

Copies cache_lint.py to <repo>/.claude/hooks/ (its docstring says what it runs and what it cannot see). With
--check it also adds the command to the workspace's check list (config/checks.txt), so a session cannot end, nor a
commit land where the gate runs commits, with a start hook that prints a time, a counter or a session id. Without
--check it is a command to run by hand. Why: every piece that speaks at session start sits in the cached prefix;
one moving byte there makes every later session write the rest again instead of reading it (arXiv 2601.06007, the
source ticket 18 cites: where the dynamic text sits decides what caching saves).

nearest: cache.keep (asks before a model switch empties a warm cache); delta: this finds what breaks the cache at
the start of every session, in the workspace's own hooks, before any session runs.
Cost every session: none without --check. With it, every start hook is run three times when the gate runs.
Quality floor, written before testing (card 009 of ticket 19): a planted timestamp in a hook's text is named; hooks
whose text stands still pass.
Measured (the selftest): a planted moving counter and a planted session id are each named with their line; a still
hook passes, and so does one that changes state once and then stands still; a still date is a note. Run on
GithubMaster itself (cloud, 2026-11-24): 5 start hooks, 0 moved, three times running. Not measured: whether a hook it passes ever breaks a real cache; no bench row.
Safe to run again.
"""

import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

NAME = "cache_lint.py"
CHECK = 'python -S -B .claude/hooks/cache_lint.py .'


def install(repo: Path, check: bool = False) -> Path:
    repo = Path(repo).resolve()
    dest = repo / ".claude" / "hooks" / NAME
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / NAME, dest)
    if check:
        settings_merge.check(repo, [CHECK], "cache.lint")
    return dest


def selftest() -> int:
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    tool = install(repo, check=True)
    install(repo, check=True)
    listed = (repo / "config" / "checks.txt").read_text(encoding="utf-8")
    bad += ["a second install listed the check twice"] * (listed.count(CHECK) != 1)
    lint = settings_merge.piece(tool)
    hooks = repo / ".claude" / "hooks"
    scripts = {
        "still.py": "print('rules: one, two')",
        "dated.py": "print('built 2026-11-24')",
        "counter.py": "import time; print('line one'); print('ticks', time.time_ns())",
        "session.py": "import json, sys; print('session', json.load(sys.stdin)['session_id'])",
    }
    for name, body in scripts.items():
        (hooks / name).write_text(body + "\n", encoding="utf-8")

    def wire(*names: str) -> None:
        target = repo / ".claude" / "settings.json"
        settings = json.loads(target.read_text(encoding="utf-8"))
        settings["hooks"] = {"SessionStart": [{"hooks": [{"type": "command", "command": f'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/{n}"'}
                                                         for n in names]}]}
        target.write_text(json.dumps(settings), encoding="utf-8")

    wire("still.py", "dated.py")
    faults, notes = lint.lint(repo, 0.05)
    bad += [f"hooks whose text stood still were faulted: {faults}"] * bool(faults)
    bad += [f"a still date was not noted: {notes}"] * (len(notes) != 1 or "dated.py" not in notes[0] or "2026-11-24" not in notes[0])
    wire("still.py", "counter.py", "session.py")
    faults, notes = lint.lint(repo, 0.05)
    bad += [f"two moving hooks gave {len(faults)} faults: {faults}"] * (len(faults) != 2)
    bad += ["the moving counter was not named at its line 2"] * (not any("counter.py" in f and "line 2" in f and "ticks" in f for f in faults))
    bad += ["a hook that prints the session id was not named"] * (not any("session.py" in f and "cache-lint-second-session" in f for f in faults))
    run = lambda *args: subprocess.run([sys.executable, "-S", "-B", str(tool), *args], capture_output=True, text=True, cwd=repo)  # noqa: E731
    bad += ["the command exits 0 while a hook's text moves"] * (run(".", "--wait", "0.05").returncode != 1)
    wire("still.py")
    bad += ["the command exits non-zero on a still workspace"] * (run(".", "--wait", "0.05").returncode != 0)
    bad += ["a misspelled option was accepted"] * (run(".", "--wiat", "1").returncode == 0)
    empty = Path(tempfile.mkdtemp())
    bad += ["a workspace with no settings was faulted"] * (lint.lint(empty, 0.05) != ([], []))
    (hooks / "once.py").write_text("from pathlib import Path\nmark = Path(__file__).with_suffix('.done')\n"
                                   "print('settled' if mark.exists() else 'rebuilt once')\nmark.touch()\n", encoding="utf-8")
    wire("once.py")
    bad += ["a hook that changes state once and then stands still was faulted"] * bool(lint.lint(repo, 0.05)[0])

    for item in bad:
        print("  " + item)
    print("CACHE LINT FAILED" if bad else "CACHE LINT OK (a moving counter and a session id named; a still hook and a settle-once hook pass; a still date noted)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--check", action="store_true", help="also add the command to the workspace's check list")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    print(f"cache.lint installed: {install(a.repo, a.check)}" + (" (in the check list)" if a.check else ""))
