"""A check that a session's start text is the same from one start to the next, so the prompt cache after it holds.

    python <GithubMaster>/loadout/kits/cache/cache.lint/install.py <repo> [--check]
    python install.py --selftest

Copies cache_lint.py to <repo>/.claude/hooks/ (its docstring says what it runs, what is a fault, what is only a
note and what it cannot see). With --check it also adds the command to the workspace's check list
(config/checks.txt): where a gate runs that list (gate.base), a session cannot end with a start hook whose text
moved between starts seconds apart, such as a counter, a time to the second or a session id. Without a gate
nothing runs the list, and the installer says so. Without --check it is a command to run by hand.
Why: every piece that speaks at session start sits in the cached prefix; one moving byte there makes every later
session write the rest again instead of reading it (arXiv 2601.06007, the source ticket 18 cites: where the
dynamic text sits decides what caching saves).

nearest: cache.keep (asks before a model switch empties a warm cache); delta: this finds what breaks the cache at
the start of every session, in the workspace's own hooks, before any session runs.
Cost every session: none without --check. With it, every start hook is run four times when the gate runs.
Quality floor, written before testing (card 009 of ticket 19): "a planted timestamp in a hook's text is named; the
repo's own stable hooks pass."
Measured (the selftest): a planted nanosecond counter and a planted session id are each named with their line,
also when the hook's command needs a shell; a still hook passes; a hook that settles after one run is a note; a
hook that cannot run is counted as not judged. A timestamp to the minute is NOT caught at the default wait (it is
a note if it stands still): the floor's "timestamp" is met for one that moves within seconds.
Run on GithubMaster itself (cloud, 2026-11-24): 4 start hooks judged, 0 moved; 1 not judged (its command names a
C: path, which is not on that machine). Not measured: whether a hook it passes ever breaks a real cache; no bench row.
A second review (2026-11-24) found the first version could not run a hook that needs a shell and passed it; fixed.
Safe to run again: the copy in the workspace is replaced by this one.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

NAME = "cache_lint.py"
CHECK = 'python -S -B .claude/hooks/cache_lint.py .'


def install(repo: Path, check: bool = False) -> Path:
    dest = settings_merge.place(HERE, repo, NAME)
    if check:
        settings_merge.check(dest.parents[2], [CHECK], "cache.lint")
    return dest


def gated(repo: Path) -> bool:
    """Whether anything in the workspace runs its check list."""
    wired = Path(repo) / ".claude" / "settings.json"
    return wired.is_file() and "check_gate.py" in wired.read_text(encoding="utf-8", errors="replace")


def selftest() -> int:
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    tool = install(repo)
    bad += ["the check was listed without --check"] * (repo / "config" / "checks.txt").exists()
    install(repo, check=True)
    install(repo, check=True)
    listed = (repo / "config" / "checks.txt").read_text(encoding="utf-8")
    bad += ["a second install listed the check twice"] * (listed.count(CHECK) != 1)
    bad += ["a workspace with no gate was read as gated"] * gated(repo)
    lint = settings_merge.piece(tool)
    hooks, py = repo / ".claude" / "hooks", f'"{Path(sys.executable).as_posix()}" -S -B'
    scripts = {
        "still.py": "print('rules: one, two')",
        "dated.py": "print('built 2026-11-24')",
        "timed.py": "print('opens at 12:30')",
        "counter.py": "import time; print('line one'); print('ticks', time.time_ns())",
        "session.py": "import json, sys; print('first line'); print('session', json.load(sys.stdin)['session_id'])",
        "source.py": "import json, sys; print('source', json.load(sys.stdin)['source'])",
        "reads.py": "import json, sys; print(len(open(json.load(sys.stdin)['transcript_path']).read()))",
        "fails.py": "import sys, time; print(time.time_ns()); sys.exit(1)",
        "once.py": "from pathlib import Path\nmark = Path(__file__).with_suffix('.done')\nprint('settled' if mark.exists() else 'rebuilt once')\nmark.touch()",
    }
    for name, body in scripts.items():
        (hooks / name).write_text(body + "\n", encoding="utf-8")
    plain = lambda name: {"type": "command", "command": f'{py} "$CLAUDE_PROJECT_DIR/.claude/hooks/{name}"'}  # noqa: E731

    def found(*groups) -> dict:
        target = repo / ".claude" / "settings.json"
        target.write_text(json.dumps({"hooks": {"SessionStart": [g if "hooks" in g else {"hooks": [g]} for g in groups]}}), encoding="utf-8")
        return lint.lint(repo, 0.05)

    quiet = found(plain("still.py"), plain("dated.py"), plain("timed.py"), plain("reads.py"))
    bad += [f"hooks whose text stood still: {quiet}"] * (quiet["faults"] != [] or quiet["judged"] != 4 or quiet["not_judged"] != 0)
    bad += [f"a still date and a still time were not each noted: {quiet['notes']}"] * (
        len(quiet["notes"]) != 2 or "2026-11-24" not in quiet["notes"][0] or "12:30" not in quiet["notes"][1])
    moving = found(plain("still.py"), plain("counter.py"), plain("session.py"))
    bad += [f"two moving hooks gave {len(moving['faults'])} faults: {moving['faults']}"] * (len(moving["faults"]) != 2)
    bad += ["the moving counter was not named at its line 2"] * (not any("counter.py" in f and "line 2" in f and "ticks" in f for f in moving["faults"]))
    bad += ["the printed session id was not named at its line 2"] * (
        not any("session.py" in f and "line 2" in f and "cache-lint-session-" in f for f in moving["faults"]))
    shell = found({"type": "command", "command": f'cd "$CLAUDE_PROJECT_DIR" && {py} .claude/hooks/counter.py'},
                  {"type": "command", "command": f'{py} "${{CLAUDE_PROJECT_DIR}}/.claude/hooks/counter.py"'},
                  {"type": "command", "command": f'{py} .claude/hooks/still.py'})
    bad += [f"hooks whose command needs a shell: {shell}"] * (len(shell["faults"]) != 2 or shell["judged"] != 3)
    broken = found({"type": "command", "command": "no-such-program-cache-lint-selftest"}, plain("fails.py"),
                   {"type": "prompt", "prompt": "say hello"}, plain("still.py"))
    bad += [f"a hook that cannot start, one that exits 1, one that is no command: {broken}"] * (
        (broken["judged"], broken["not_judged"], broken["not_commands"], broken["faults"]) != (1, 2, 1, [])
        or sum("NOT JUDGED" in note for note in broken["notes"]) != 2)
    matched = found({"matcher": "compact", "hooks": [plain("counter.py")]}, {"matcher": "resume|clear", "hooks": [plain("source.py")]},
                    {"matcher": "no-such-source", "hooks": [plain("counter.py")]})
    bad += [f"groups with a matcher: {matched}"] * (len(matched["faults"]) != 1 or "as compact" not in matched["faults"][0]
                                                    or matched["judged"] != 2 or matched["not_commands"] != 1)
    once = found(plain("once.py"))
    bad += [f"a hook that changes state once and then stands still: {once}"] * (
        once["faults"] != [] or not any("first run differed" in note for note in once["notes"]))
    for odd in ('{"hooks": null}', '{"hooks": {"SessionStart": null}}', '{"hooks": {"SessionStart": ["text"]}}', "{}"):
        (repo / ".claude" / "settings.json").write_text(odd, encoding="utf-8")
        try:
            empty = lint.lint(repo, 0.05)
            bad += [f"settings {odd}: {empty}"] * (empty["judged"] != 0 or empty["faults"] != [])
        except Exception as error:                            # noqa: BLE001 - a crash on odd settings is the fault looked for
            bad.append(f"settings {odd} crashed the lint: {type(error).__name__}")

    run = lambda *args: subprocess.run([sys.executable, "-S", "-B", str(tool), *args], capture_output=True, text=True, cwd=repo)  # noqa: E731
    found(plain("still.py"), plain("counter.py"))
    shown = run(".", "--wait", "0.05")
    bad += [f"the command with a moving hook: exit {shown.returncode}, {shown.stdout[-200:]!r}"] * (
        shown.returncode != 1 or "counter.py (hook 2): its text moved" not in shown.stdout or "2 start hooks judged, 1 moved" not in shown.stdout)
    found(plain("still.py"))
    bad += ["the command exits non-zero on a still workspace"] * (run(".", "--wait", "0.05").returncode != 0)
    bad += ["a repo path that is no folder was passed"] * (run(str(repo / "no-such-folder")).returncode != 2)
    bad += ["a misspelled option was accepted"] * (run(".", "--wiat", "1").returncode != 2)

    for item in bad:
        print("  " + item)
    print("CACHE LINT FAILED" if bad else "CACHE LINT OK (a moving counter and a session id named by line, through a shell too; still, settling, "
          "failing, matched and non-command hooks each told apart)")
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
    print(f"cache.lint installed: {install(a.repo, a.check)}"
          + ((" (in the check list)" if gated(a.repo) else " (in the check list, which NOTHING RUNS here: install checks/gate/gate.base)") if a.check else ""))
