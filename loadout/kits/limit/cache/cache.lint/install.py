"""Find the text a session is told at its start that changes from one start to the next, and so breaks the prompt cache.

    python <GithubMaster>/loadout/kits/limit/cache/cache.lint/install.py <repo> [--gate]
    python install.py --selftest

Copies cache_lint.py to <repo>/.claude/hooks/. `python .claude/hooks/cache_lint.py` runs the repo's SessionStart
hooks, each as a new session, and names each one whose text differs between two starts (a time, a random id), with
the bytes of steady text that come after it. A hook that does not exit 0 is not judged, only counted. It also keeps
what each hook said and tells, at the next run, which says something else now (a slow counter; a map of code that
changed). With --gate the lint becomes a line of the repo's check list, so a hook that starts to change fails the
gate. Why: the prompt cache is a strict prefix, so one changing line at the start makes everything after it a cache
write at every session (Anthropic, "How Claude Code uses prompt caching"; arXiv 2601.06007 on where the dynamic
content sits).
Cost every session: nothing at start, no hook wired. As a gate line: every SessionStart hook run three times at
session end, plus 1.1 seconds.
Quality floor: it changes no session, so the floor is on itself: a steady hook is never named, and each feature has
a case in the selftest (a session id that varies per start, the exit code, malformed settings, the notes, --runs
and --wait).
Kill test: it finds nothing on real repos. Seen 2026-11-24 on GithubMaster in the cloud, 5 hooks: none changes
within a second. RTK's start line holds a counter ("0 tokens saved ... of 0 commands" at this session's start,
"887 tokens saved ... of 16 commands" later in the same session): only the since-the-last-lint comparison can name it, and
1,150 bytes of fractal text come after it. The doctor's hook prints nothing there (its command names a C: path).
Not measured: what a changing line costs in cache writes on the bench.
Safe to run again.
"""

import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

COMMAND = "python -S -B .claude/hooks/cache_lint.py"


def install(repo: Path, gate: bool = False) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "cache_lint.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "cache_lint.py", dest)
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")   # it reads hookkit.wired
    settings_merge.ignore(repo, [".claude/cache-lint.last.json"], "cache.lint: what each start hook said last time, this clone's own")
    if gate:
        settings_merge.check(repo, [COMMAND], "cache.lint")


def _repo(scripts: dict) -> Path:
    """A temporary repo whose .claude/hooks holds each script as <name>.py."""
    repo = Path(tempfile.mkdtemp())
    (repo / ".claude" / "hooks").mkdir(parents=True)
    for name, body in scripts.items():
        (repo / ".claude" / "hooks" / f"{name}.py").write_text(body, encoding="utf-8")
    return repo


def _cmd(name: str) -> str:
    return f'"{sys.executable}" "$CLAUDE_PROJECT_DIR/.claude/hooks/{name}.py"'


def _wire(repo: Path, groups: list) -> None:
    (repo / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"SessionStart": groups}}), encoding="utf-8")


def _name(row: dict) -> str:
    return Path(row["command"].split("/")[-1].rstrip('"')).stem


BUILD_ONCE = ("from pathlib import Path\np = Path(__file__).with_suffix('.ran')\n"
              "print('built' if p.exists() else 'first build')\np.write_text('')\n")


def selftest() -> int:
    sys.path.insert(0, str(HERE))
    import time
    import cache_lint
    bad, repo = [], Path(tempfile.mkdtemp())
    hooks = repo / ".claude" / "hooks"
    hooks.mkdir(parents=True)
    (hooks / "steady.py").write_text("print('the same every time ' * 4)\n", encoding="utf-8")
    (hooks / "clock.py").write_text("import time\nprint('rules')\nprint('now', time.time())\n", encoding="utf-8")
    (hooks / "once.py").write_text(BUILD_ONCE, encoding="utf-8")
    python = f'"{sys.executable}"'
    order = ["steady", "clock", "once", "steady"]
    wired = {"SessionStart": [{"hooks": [{"type": "command", "command": f'{python} "$CLAUDE_PROJECT_DIR/.claude/hooks/{name}.py"'}
                                         for name in order]}]}
    settings_merge.merge(repo, wired)
    install(repo, gate=True)
    install(repo, gate=True)
    checks = (repo / "config" / "checks.txt").read_text(encoding="utf-8")
    bad += ["the gate line is missing or written twice"] * (checks.count(COMMAND) != 1)
    found = cache_lint.lint(repo, wait=0.05)
    wired_now = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["SessionStart"]
    count = sum(len(group["hooks"]) for group in wired_now)
    bad += [f"{len(found)} hooks linted of {count} wired"] * (len(found) != count)
    board = Path(tempfile.mkdtemp())                     # a switchboard workspace: its SessionStart slots are linted
    (board / ".claude").mkdir()
    (board / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"SessionStart": [{"hooks": [
        {"type": "command", "command": "python .claude/hooks/switchboard.py run SessionStart"}]}]}}), encoding="utf-8")
    (board / ".claude" / "switchboard.json").write_text(json.dumps({"slots": [
        {"event": "SessionStart", "command": "python slot.py"}, {"event": "Stop", "command": "python late.py"}]}), encoding="utf-8")
    got = [command for command, _ in cache_lint.start_hooks(board)]
    bad += [f"switchboard slots not linted: {got}"] * (got != ["python slot.py"])
    shutil.rmtree(board, ignore_errors=True)
    by_name = {_name(row): row for row in found}
    bad += ["the clock was not named"] * (not by_name["clock"]["changed"])
    bad += ["the clock's changing line is not the one shown"] * (not str((by_name["clock"]["changed"] or [""])[0]).startswith("now"))
    bad += ["a steady hook was named"] * bool(by_name["steady"]["changed"])
    bad += ["a hook that only differs on its first run was named"] * bool(by_name["once"]["changed"])
    steady = len(("the same every time " * 4 + "\n").encode()) + len(b"built\n")
    bad += [f"steady bytes after the clock: {by_name['clock']['steady_after']}, not {steady}"] * (by_name["clock"]["steady_after"] != steady)
    bad += ["a hook whose settling run differed was not noted"] * (not any("settling run" in n for n in by_name["once"]["notes"]))
    (hooks / "tally.py").write_text("from pathlib import Path\nprint('saved', Path(__file__).with_suffix('.n').read_text())\n", encoding="utf-8")
    (hooks / "tally.n").write_text("0", encoding="utf-8")
    settings_merge.merge(repo, {"SessionStart": [{"hooks": [{"type": "command", "command": f'{python} "$CLAUDE_PROJECT_DIR/.claude/hooks/tally.py"'}]}]})
    bad += ["a first lint had something to compare with"] * bool(cache_lint.since_last(repo, cache_lint.lint(repo, wait=0.05)))
    (hooks / "tally.n").write_text("887", encoding="utf-8")
    again = cache_lint.lint(repo, wait=0.05)
    moved = cache_lint.since_last(repo, again)
    bad += ["a slow counter was called a change between starts"] * bool([row for row in again if "tally" in row["command"] and row["changed"]])
    bad += [f"a slow counter was not named since the last lint: {moved}"] * (
        [(Path(c.split("/")[-1].rstrip('"')).stem, old, new) for c, old, new in moved] != [("tally", "saved 0", "saved 887")])

    # (a) a session id that varies per start, and the transcript path passed (a hook can read the file)
    ids = _repo({"ids": "import json, sys\np = json.load(sys.stdin)\nprint('session', p['session_id'])\n",
                 "path": "import json, os, sys\np = json.load(sys.stdin)\n"
                         "print('transcript', bool(p.get('transcript_path')) and os.path.isfile(p['transcript_path']))\n"})
    _wire(ids, [{"hooks": [{"type": "command", "command": _cmd("ids")}, {"type": "command", "command": _cmd("path")}]}])
    got = {_name(row): row for row in cache_lint.lint(ids, wait=0.05)}
    bad += ["a hook that prints the session id was not named"] * bool(not (got["ids"]["changed"] and "session" in got["ids"]["changed"][0]))
    bad += ["the transcript path was not passed to the hook"] * bool(
        not (got["path"]["judged"] and not got["path"]["changed"] and got["path"]["text"].strip() == "transcript True"))
    # (a) a matcher decides the source the hook is run as
    src = _repo({"src": "import json, sys\nprint('source', json.load(sys.stdin)['source'])\n"})
    _wire(src, [{"matcher": "resume|compact", "hooks": [{"type": "command", "command": _cmd("src")}]},
                {"matcher": "bogus", "hooks": [{"type": "command", "command": _cmd("src")}]}])
    rows = cache_lint.lint(src, wait=0.05)
    bad += ["a matcher did not set the source, or a group no source matches was run"] * bool(
        not (len(rows) == 1 and rows[0]["source"] == "resume" and rows[0]["text"].strip() == "source resume"))

    # (b) a hook that does not exit 0 is not judged, and a hook past the timeout is not judged
    code = _repo({"fails": "import json, sys\nprint('session', json.load(sys.stdin)['session_id'])\nsys.exit(1)\n",
                  "slow": "import time\ntime.sleep(2)\nprint('slow but steady')\n"})
    # The short timeout is for `slow` alone: on Windows a Python start through cmd.exe can take more than 0.5 s,
    # so `fails` ran under it timed out (-1) as well as exiting 1, and the check failed there (2026-11-28).
    # Each is wired alone for its lint: `slow` under the full timeout cost three 2 s waits for a row never read.
    _wire(code, [{"hooks": [{"type": "command", "command": _cmd("fails")}]}])
    got = {_name(row): row for row in cache_lint.lint(code, wait=0.05)}
    _wire(code, [{"hooks": [{"type": "command", "command": _cmd("slow")}]}])
    saved, cache_lint.TIMEOUT = cache_lint.TIMEOUT, 0.5
    try:
        got.update({_name(row): row for row in cache_lint.lint(code, wait=0.05)})
    finally:
        cache_lint.TIMEOUT = saved
    bad += ["a hook that exits 1 was judged, or not counted as exit 1"] * bool(
        got["fails"]["judged"] or got["fails"]["changed"] or got["fails"]["codes"] != [1])
    bad += ["a hook that ran past the timeout was judged"] * bool(got["slow"]["judged"])

    # (c) malformed settings are skipped, not a TypeError; a valid hook beside them is still found
    for text in ['{"hooks": null}', '{"hooks": {"SessionStart": null}}', '{"hooks": []}', '{"hooks": {"SessionStart": "startup"}}',
                 '{"hooks": {"SessionStart": [null, 3, "x", {"hooks": null}, {"matcher": 5, "hooks": [{"type": "command", "command": "x"}]},'
                 ' {"hooks": [null, 3, {"type": "command"}, {"type": "command", "command": 7}]}]}}', '[]', 'null']:
        broken = _repo({})
        (broken / ".claude" / "settings.json").write_text(text, encoding="utf-8")
        try:
            n = len(cache_lint.start_hooks(broken))
        except Exception as error:
            bad.append(f"malformed settings {text[:40]!r} raised {type(error).__name__}")
            continue
        bad += [f"malformed settings {text[:40]!r} gave {n} hooks, not 0"] * bool(n)
    mixed = _repo({"ok": "print('ok')\n"})
    (mixed / ".claude" / "settings.json").write_text('{"hooks": null}', encoding="utf-8")
    (mixed / ".claude" / "settings.local.json").write_text(json.dumps({"hooks": {"SessionStart": [None, {"hooks": [
        None, {"type": "command", "command": _cmd("ok")}]}]}}), encoding="utf-8")
    try:
        bad += [f"a valid hook beside malformed settings: {len(cache_lint.start_hooks(mixed))} found, not 1"] * (
            len(cache_lint.start_hooks(mixed)) != 1)
    except Exception as error:
        bad.append(f"a valid hook beside malformed settings raised {type(error).__name__}")

    # (d) notes: a time or date that stood still; a hook whose settling run differed (the build-once hook)
    notes = _repo({"meeting": "print('standup at 09:15')\n", "once": BUILD_ONCE})
    _wire(notes, [{"hooks": [{"type": "command", "command": _cmd("meeting")}, {"type": "command", "command": _cmd("once")}]}])
    got = {_name(row): row for row in cache_lint.lint(notes, wait=0.05)}
    bad += ["a time that stood still was not noted"] * bool(not any("09:15" in n for n in got["meeting"]["notes"]))
    bad += ["a hook whose settling run differed was not noted"] * bool(not any("settling run" in n for n in got["once"]["notes"]))
    bad += ["a steady hook without a time was noted"] * bool(by_name["steady"]["notes"])

    # (e) --runs sets how many starts are compared; --wait sets the gap between compared starts
    late = _repo({"late": "from pathlib import Path\np = Path(__file__).with_suffix('.n')\nn = int(p.read_text()) + 1\n"
                          "p.write_text(str(n))\nprint('late' if n >= 4 else 'early')\n"})
    _wire(late, [{"hooks": [{"type": "command", "command": _cmd("late")}]}])

    def changed_at_fourth(runs: int) -> bool:
        (late / ".claude" / "hooks" / "late.n").write_text("0", encoding="utf-8")
        return bool(cache_lint.lint(late, wait=0, runs=runs)[0]["changed"])
    bad += ["two compared starts saw a change that the fourth start shows"] * changed_at_fourth(2)
    bad += ["three compared starts missed a change at the fourth start"] * (not changed_at_fourth(3))
    started = time.monotonic()
    cache_lint.lint(late, wait=0.4, runs=2)
    took = time.monotonic() - started
    bad += [f"--wait 0.4 between two compared starts took {took:.2f} s"] * bool(took < 0.35)

    for item in bad:
        print("  " + item)
    print("CACHE LINT FAILED" if bad else "CACHE LINT OK (a clock named, a slow counter named since the last lint, steady and build-once hooks not; "
                                          "session id, exit code, timeout, malformed settings, notes, --runs, --wait)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--gate", action="store_true", help="also make the lint a line of the repo's check list")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    install(a.repo, a.gate)
    print("cache.lint installed" + (" (in the gate)" if a.gate else ""))
