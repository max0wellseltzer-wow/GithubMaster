"""Find the text a session is told at its start that changes from one start to the next, and so breaks the prompt cache.

    python <GithubMaster>/loadout/kits/cache/cache.lint/install.py <repo> [--gate]
    python install.py --selftest

Copies cache_lint.py to <repo>/.claude/hooks/. `python .claude/hooks/cache_lint.py` runs the repo's SessionStart
hooks three times and names each one whose text differs between the second and third run (a time, a random id),
with the bytes of steady text that come after it; it also keeps what each hook said and tells, at the next run,
which says something else now (a slow counter; a map of code that changed). With --gate the lint becomes a line of the
repo's check list, so a hook that starts to change fails the gate. Why: the prompt cache is a strict prefix, so
one changing line at the start makes everything after it a cache write at every session (Anthropic, "How Claude
Code uses prompt caching"; arXiv 2601.06007 on where the dynamic content sits).
Cost every session: nothing at start, no hook wired. As a gate line: every SessionStart hook run three times at
session end, plus 1.1 seconds.
Quality floor: it changes no session, so the floor is on itself: a steady hook is never named (the selftest).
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
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

COMMAND = "python -S -B .claude/hooks/cache_lint.py"


def install(repo: Path, gate: bool = False) -> None:
    repo = Path(repo).resolve()
    dest = repo / ".claude" / "hooks" / "cache_lint.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "cache_lint.py", dest)
    settings_merge.ignore(repo, [".claude/cache-lint.last.json"], "cache.lint: what each start hook said last time, this clone's own")
    if gate:
        settings_merge.check(repo, [COMMAND], "cache.lint")


def selftest() -> int:
    import tempfile
    sys.path.insert(0, str(HERE))
    import cache_lint
    bad, repo = [], Path(tempfile.mkdtemp())
    hooks = repo / ".claude" / "hooks"
    hooks.mkdir(parents=True)
    (hooks / "steady.py").write_text("print('the same every time ' * 4)\n", encoding="utf-8")
    (hooks / "clock.py").write_text("import time\nprint('rules')\nprint('now', time.time())\n", encoding="utf-8")
    (hooks / "once.py").write_text("from pathlib import Path\np = Path(__file__).with_suffix('.ran')\n"
                                   "print('built' if p.exists() else 'first build')\np.write_text('')\n", encoding="utf-8")
    python = f'"{sys.executable}"'
    order = ["steady", "clock", "once", "steady"]
    wired = {"SessionStart": [{"hooks": [{"type": "command", "command": f'{python} "$CLAUDE_PROJECT_DIR/.claude/hooks/{name}.py"'}
                                         for name in order]}]}
    settings_merge.merge(repo, wired)
    install(repo, gate=True)
    install(repo, gate=True)
    checks = (repo / "config" / "checks.txt").read_text(encoding="utf-8")
    bad += ["the gate line is missing or written twice"] * (checks.count(COMMAND) != 1)
    found = cache_lint.lint(repo, gap=0.05)
    wired_now = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["SessionStart"]
    count = sum(len(group["hooks"]) for group in wired_now)
    bad += [f"{len(found)} hooks linted of {count} wired"] * (len(found) != count)
    by_name = {Path(row["command"].split("/")[-1].rstrip('"')).stem: row for row in found}
    bad += ["the clock was not named"] * (not by_name["clock"]["changed"])
    bad += ["the clock's changing line is not the one shown"] * (not str((by_name["clock"]["changed"] or [""])[0]).startswith("now"))
    bad += ["a steady hook was named"] * bool(by_name["steady"]["changed"])
    bad += ["a hook that only differs on its first run was named"] * bool(by_name["once"]["changed"])
    steady = len(("the same every time " * 4 + "\n").encode()) + len(b"built\n")
    bad += [f"steady bytes after the clock: {by_name['clock']['steady_after']}, not {steady}"] * (by_name["clock"]["steady_after"] != steady)
    (hooks / "tally.py").write_text("from pathlib import Path\nprint('saved', Path(__file__).with_suffix('.n').read_text())\n", encoding="utf-8")
    (hooks / "tally.n").write_text("0", encoding="utf-8")
    settings_merge.merge(repo, {"SessionStart": [{"hooks": [{"type": "command", "command": f'{python} "$CLAUDE_PROJECT_DIR/.claude/hooks/tally.py"'}]}]})
    bad += ["a first lint had something to compare with"] * bool(cache_lint.since_last(repo, cache_lint.lint(repo, gap=0.05)))
    (hooks / "tally.n").write_text("887", encoding="utf-8")
    again = cache_lint.lint(repo, gap=0.05)
    moved = cache_lint.since_last(repo, again)
    bad += ["a slow counter was called a change between starts"] * bool([row for row in again if "tally" in row["command"] and row["changed"]])
    bad += [f"a slow counter was not named since the last lint: {moved}"] * (
        [(Path(c.split("/")[-1].rstrip('"')).stem, old, new) for c, old, new in moved] != [("tally", "saved 0", "saved 887")])
    for item in bad:
        print("  " + item)
    print("CACHE LINT FAILED" if bad else "CACHE LINT OK (a clock named, a slow counter named since the last lint, steady and build-once hooks not)")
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
