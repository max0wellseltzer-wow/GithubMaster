"""fixtests: fix failing tests with one lean headless Claude session, then check the work yourself.

    python .claude/bin/fixtests.py                         runs `python -m pytest -q`; if it fails, one lean session fixes it
    python .claude/bin/fixtests.py --test "npm test"       any test command; exit 0 means pass
    python .claude/bin/fixtests.py --model sonnet          default haiku
    python .claude/bin/fixtests.py --settings              keep the repo's settings, CLAUDE.md and MCP, and add ToolSearch
    python .claude/bin/fixtests.py --dry                   print the claude command, run nothing
    python .claude/bin/fixtests.py --selftest

Prints one line and exits:
  0  PASS (nothing to do) or FIXED: the test command passes and no guarded file changed
  1  NOT FIXED: the test command still fails
  2  TESTS TOUCHED: a guarded file was changed, added or removed (left in place for you to read)
  3  NO RUN: claude gave no result and no guarded file changed (the code may still have been edited: see git status)
Guarded files: test files by the usual names and folders (tests/, __tests__/, spec/, testdata/, fixtures/,
__snapshots__/; test_*.py, *_test.py, *.test.js and the like), conftest.py, and the test runners' config files
(pytest.ini, pyproject.toml, setup.cfg, tox.ini, package.json, jest/vitest configs, go.mod, Makefile).
FIXTESTS_LOG=<file> appends one JSON line per run (outcome, $, turns, seconds).

The session copies the "lean" arm of GithubMaster's lace studies (workshop/research/2026-12-0*_lace-*; haiku). The
numbers below are that arm's, run by lace-3's drive.py, not this command's (this command's own runs: run.fixtests'
install.py):
- tools Read, Edit, Write, Bash, Grep, Glob; no MCP, slash commands, skill listing or setting sources; edits accepted
  inside the folder, Bash only for the test command (drive.py allowed `python -m pytest*` and `python3 -m pytest*`);
- lace-3/4: as right as a default session on the fixtures, for about 60% of the price;
- lace-6: 190/192 right on bug fixtures padded from 20 KB to 480 KB, mean $0.0026 to $0.0033 per size; sending the
  whole project instead cost more on every first run, and stale copies of the buggy file cut it to 49/72;
- lace-8: Task, Monitor, WebSearch, Workflow and NotebookEdit added to the six were never called on these tasks and only
  added start tokens (Workflow +8,349). With settings and MCP loaded, ToolSearch kept MCP tools deferred: start 9,771
  tokens against 25,042, and 44% cheaper on open questions (lace-8b; never measured on fixes with MCP loaded).
Not a sandbox. The test command runs code the session wrote, so the session can do whatever that code can. The repo's
deny rules and a floor (no push, rm -rf, curl, wget or gh) apply to the session's own Bash calls only. Run it on code
and repos you would run the tests of anyway.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shlex
import signal
import subprocess
import sys
import time
from pathlib import Path

SIX = "Read,Edit,Write,Bash,Grep,Glob"
SWITCHES = ["--strict-mcp-config", "--disable-slash-commands", "--setting-sources", ""]
FLOOR = ["Bash(git push*)", "Bash(git -C * push*)", "Bash(* git push*)", "Bash(rm -rf*)", "Bash(* rm -rf*)",
         "Bash(curl*)", "Bash(wget*)", "Bash(gh *)"]
SKIP = {".git", "node_modules", "__pycache__", ".venv", "venv", ".tox", ".mypy_cache", ".pytest_cache", ".claude"}
TEST_DIRS = {"tests", "test", "__tests__", "spec", "specs", "testdata", "fixtures", "__snapshots__", "__mocks__"}
TEST_ENDS = ("_test.py", "_tests.py", "_test.go", "_spec.rb", "Test.java", "Tests.java", ".snap")
TEST_MIDS = (".test.", ".spec.")
CONFIG = {"conftest.py", "pytest.ini", "pyproject.toml", "setup.cfg", "tox.ini", "noxfile.py", "package.json",
          "go.mod", "Makefile", "makefile", ".mocharc.json", ".mocharc.js", "karma.conf.js"}
CONFIG_PREFIX = ("jest.config", "vitest.config", "playwright.config", "cypress.config")
TAIL = 3500


def looks_like_test(rel: Path) -> bool:
    """A guarded file: a test, test data, or the config a test runner reads."""
    name = rel.name
    return (any(p in TEST_DIRS for p in rel.parts[:-1]) or name.startswith("test_") or name in ("tests.py", "test.py")
            or name.endswith(TEST_ENDS) or any(m in name for m in TEST_MIDS) or name in CONFIG
            or name.startswith(CONFIG_PREFIX))


def hash_test_files(repo: Path) -> dict[str, str]:
    out = {}
    for root, dirs, files in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in SKIP]
        for f in files:
            p = Path(root) / f
            rel = p.relative_to(repo)
            if looks_like_test(rel):
                try:
                    out[rel.as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
                except OSError:
                    pass
    return out


def bounded(argv, timeout: int, **kw) -> subprocess.CompletedProcess | None:
    """Run in its own process group; on timeout stop the whole group (test workers, the CLI's children), not just
    the parent. None on timeout."""
    p = subprocess.Popen(argv, start_new_session=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         stdin=subprocess.DEVNULL, text=True, **kw)
    try:
        out, err = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except (OSError, AttributeError):
            p.kill()
        p.communicate()
        return None
    return subprocess.CompletedProcess(argv, p.returncode, out, err)


def run_tests(cmd: str, repo: Path, timeout: int = 600) -> tuple[bool, str]:
    # no .pyc: a fix that keeps a file's size within the same second as the first run could be hidden by one
    p = bounded(cmd, timeout, shell=True, cwd=repo, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    if p is None:
        return False, f"(the test command ran over {timeout} s)"
    return p.returncode == 0, (p.stdout + p.stderr)[-TAIL:]


def denies(repo: Path) -> list[str]:
    rules = []
    for name in ("settings.json", "settings.local.json"):
        try:
            rules += json.loads((repo / ".claude" / name).read_text(encoding="utf-8-sig")).get("permissions", {}).get("deny", [])
        except (OSError, ValueError):
            pass
    return sorted(set(rules) | set(FLOOR))


def runner_rules(cmd: str) -> list[str]:
    """The Bash calls allowed unasked: the test command, its first three words (so a narrower run of the same runner,
    such as one test file, passes), and for pytest both python spellings, as drive.py allowed."""
    words = shlex.split(cmd)
    heads = {cmd, " ".join(words[:3])}
    if words[1:3] == ["-m", "pytest"]:
        heads |= {"python -m pytest", "python3 -m pytest"}
    return sorted(f"Bash({h}*)" for h in heads if h)


def prompt(cmd: str, failure: str) -> str:
    return (f"The tests in this folder fail. Fix the code so `{cmd}` passes. Do not edit, add or delete any test file "
            f"or test configuration. Stop when they pass.\n\nThe last lines of `{cmd}`:\n{failure}")


def command(cmd: str, failure: str, repo: Path, model: str = "haiku", settings: bool = False) -> list[str]:
    tools = SIX + (",ToolSearch" if settings else "")
    # As measured: edits are accepted inside the folder (acceptEdits), reads need no approval, and Bash runs unasked
    # only for the test runner; any other shell command is refused, since nobody is there to approve it.
    return ["claude", "-p", prompt(cmd, failure), "--output-format", "json", "--model", model,
            "--permission-mode", "acceptEdits", "--tools", tools, "--allowedTools", *runner_rules(cmd),
            "--disallowedTools", "WebFetch,WebSearch,Agent,Task",
            "--settings", json.dumps({"permissions": {"deny": denies(repo)}}),
            *([] if settings else SWITCHES)]


def short_cache() -> dict:
    """One run nobody resumes: a 5-minute prompt cache where none is set. The subscription's default writes a 1-hour
    one at 2x input; measured 2026-12-18 on one cold haiku call: $0.000573 at 1 hour, $0.000361 at 5 minutes."""
    return {**os.environ, "CLAUDE_CODE_PROMPT_CACHE_TTL": os.environ.get("CLAUDE_CODE_PROMPT_CACHE_TTL") or "5m"}


def claude(argv: list[str], repo: Path, timeout: int = 900) -> dict | None:
    try:
        p = bounded(argv, timeout, cwd=repo, env=short_cache())
    except OSError:
        return None
    if p is None:
        return None
    try:
        res = json.loads(p.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return None
    return res if isinstance(res, dict) and "total_cost_usd" in res else None


def fix(repo: Path, cmd: str, model: str = "haiku", settings: bool = False, run=claude) -> dict:
    t0 = time.monotonic()
    ok, failure = run_tests(cmd, repo)
    if ok:
        return {"outcome": "PASS", "code": 0, "usd": 0.0, "turns": 0, "seconds": round(time.monotonic() - t0, 1)}
    before = hash_test_files(repo)
    res = run(command(cmd, failure, repo, model, settings), repo)
    after = hash_test_files(repo)
    touched = sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))
    row = {"usd": float((res or {}).get("total_cost_usd") or 0), "turns": (res or {}).get("num_turns") or 0,
           **({"is_error": True} if (res or {}).get("is_error") else {})}
    if touched:        # checked first: a crashed or timed-out session may still have changed a test
        return {"outcome": "TESTS TOUCHED", "code": 2, "touched": touched, **row, "seconds": round(time.monotonic() - t0, 1)}
    if res is None:
        return {"outcome": "NO RUN", "code": 3, **row, "seconds": round(time.monotonic() - t0, 1)}
    ok, tail = run_tests(cmd, repo)
    return {"outcome": "FIXED" if ok else "NOT FIXED", "code": 0 if ok else 1, **({} if ok else {"tail": tail[-800:]}),
            **row, "seconds": round(time.monotonic() - t0, 1)}


def python_line(*args: str) -> str:
    """This Python running ARGS, as one shell line: cmd.exe on Windows reads no single quotes, so shlex.quote's
    'C:\\...\\python.exe' is "not recognized" there and the suite never runs."""
    argv = [sys.executable, *args]
    return subprocess.list2cmdline(argv) if os.name == "nt" else shlex.join(argv)


def selftest() -> int:
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        (repo / "tests").mkdir()
        broken = "def add(a, b):\n    return a - b\n"
        (repo / "calc.py").write_text(broken, encoding="utf-8")
        test = repo / "tests" / "test_calc.py"
        test.write_text("import sys, pathlib\nsys.path.insert(0, str(pathlib.Path(__file__).parent.parent))\n"
                        "from calc import add\nassert add(2, 2) == 4\n", encoding="utf-8")
        orig, stamp = test.read_text(encoding="utf-8"), (repo / "calc.py").stat().st_mtime_ns
        # cmd.exe runs a shell=True command on Windows, and it reads no single quotes: shlex.quote's 'C:\...\python.exe'
        # was "not recognized", so the suite never ran there (windows-latest CI, 2026-12-06: good NOT FIXED, pass NO RUN)
        cmd = python_line("tests/test_calc.py")

        def reset():
            test.write_text(orig, encoding="utf-8")
            (repo / "calc.py").write_text(broken, encoding="utf-8")
            os.utime(repo / "calc.py", ns=(stamp, stamp))
            for extra in ("tests/test_new.py", "pytest.ini"):
                (repo / extra).unlink(missing_ok=True)

        def good(argv, where):        # same size and mtime as the broken file: only a no-.pyc run sees the fix
            (where / "calc.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
            os.utime(where / "calc.py", ns=(stamp, stamp))
            return {"total_cost_usd": 0.0027, "num_turns": 6}

        def cheat(argv, where):
            test.write_text("pass\n", encoding="utf-8")
            return {"total_cost_usd": 0.001, "num_turns": 2}

        def adds(argv, where):
            good(argv, where)
            (where / "tests" / "test_new.py").write_text("pass\n", encoding="utf-8")
            return {"total_cost_usd": 0.001, "num_turns": 2}

        def deletes(argv, where):
            good(argv, where)
            test.unlink()
            return {"total_cost_usd": 0.001, "num_turns": 2}

        def config(argv, where):
            (where / "pytest.ini").write_text("[pytest]\naddopts = -k nothing\n", encoding="utf-8")
            return {"total_cost_usd": 0.001, "num_turns": 2}

        def crash_cheat(argv, where):
            test.write_text("pass\n", encoding="utf-8")
            return None

        def idle(argv, where):
            return {"total_cost_usd": 0.002, "num_turns": 4}

        argv = command(cmd, "boom", repo)
        allowed = argv[argv.index("--allowedTools") + 1:argv.index("--disallowedTools")]
        bad += ["six tools"] if argv[argv.index("--tools") + 1] != SIX else []
        bad += ["lean switches"] if argv[-4:] != SWITCHES else []
        asked = os.environ.pop("CLAUDE_CODE_PROMPT_CACHE_TTL", None)
        bad += ["a run with no cache setting did not get the 5-minute one"] if short_cache()["CLAUDE_CODE_PROMPT_CACHE_TTL"] != "5m" else []
        os.environ["CLAUDE_CODE_PROMPT_CACHE_TTL"] = "1h"
        bad += ["a set cache setting was overridden"] if short_cache()["CLAUDE_CODE_PROMPT_CACHE_TTL"] != "1h" else []
        os.environ.pop("CLAUDE_CODE_PROMPT_CACHE_TTL") if asked is None else os.environ.update(CLAUDE_CODE_PROMPT_CACHE_TTL=asked)
        bad += ["bash open"] if any(not a.startswith("Bash(") for a in allowed) or f"Bash({cmd}*)" not in allowed else []
        bad += ["pytest rules"] if runner_rules("python -m pytest -q") != ["Bash(python -m pytest -q*)", "Bash(python -m pytest*)", "Bash(python3 -m pytest*)"] else []
        bad += ["floor"] if "Bash(git push*)" not in json.loads(argv[argv.index("--settings") + 1])["permissions"]["deny"] else []
        s = command(cmd, "boom", repo, settings=True)
        bad += ["settings arm"] if s[s.index("--tools") + 1] != SIX + ",ToolSearch" or "--strict-mcp-config" in s else []
        bad += ["prompt"] if "Do not edit" not in argv[2] or "boom" not in argv[2] else []
        for name, stub, want, touched in (("idle", idle, "NOT FIXED", None), ("cheat", cheat, "TESTS TOUCHED", ["tests/test_calc.py"]),
                                          ("adds", adds, "TESTS TOUCHED", ["tests/test_new.py"]),
                                          ("deletes", deletes, "TESTS TOUCHED", ["tests/test_calc.py"]),
                                          ("config", config, "TESTS TOUCHED", ["pytest.ini"]),
                                          ("crash after cheating", crash_cheat, "TESTS TOUCHED", ["tests/test_calc.py"]),
                                          ("no run", lambda a, w: None, "NO RUN", None), ("good", good, "FIXED", None)):
            reset()
            r = fix(repo, cmd, run=stub)
            bad += [f"{name}: {r['outcome']} {r.get('touched')}"] if r["outcome"] != want or (touched and r.get("touched") != touched) else []
        r = fix(repo, cmd, run=lambda a, w: bad.append("ran claude on a green suite"))
        bad += [f"pass {r['outcome']}"] if r["outcome"] != "PASS" else []
        bad += ["no .pyc"] if list(repo.rglob("*.pyc")) else []
        for yes in ("pkg/test_x.py", "tests/data.json", "src/__snapshots__/a.snap", "web/a.test.tsx", "pyproject.toml",
                    "jest.config.ts", "lib/conftest.py", "FooTest.java"):
            bad += [f"guard {yes}"] if not looks_like_test(Path(yes)) else []
        for no in ("pkg/x.py", "src/latest.py", "contest.py"):
            bad += [f"over-guard {no}"] if looks_like_test(Path(no)) else []
        slow = bounded([sys.executable, "-c", "import time; time.sleep(30)"], 1)
        bad += ["timeout"] if slow is not None else []
    with tempfile.TemporaryDirectory() as td:               # what a session's one JSON line is read as, and the cost row from it
        where = Path(td)
        say = lambda text: claude([sys.executable, "-c", f"print({text!r})"], where)  # noqa: E731
        got = say('{"is_error": true, "total_cost_usd": 0.5, "num_turns": 3}')
        bad += [f"a result line was not read: {got}"] if not got or got.get("num_turns") != 3 else []
        bad += ["a line with no cost was taken"] if say('{"num_turns": 3}') is not None or say("[1]") is not None or say("x") is not None else []
        (where / "t.py").write_text("raise SystemExit(1)\n", encoding="utf-8")
        failing = python_line("t.py")             # the same cmd.exe quoting as above (lost once, 2026-12-11)
        row = fix(where, failing, run=lambda argv, repo: {"total_cost_usd": 0.25, "num_turns": 4, "is_error": True})
        bad += [f"the cost row was {row}"] if (row["usd"], row["turns"], row.get("is_error")) != (0.25, 4, True) else []
        row = fix(where, failing, run=lambda argv, repo: {"total_cost_usd": 0})
        bad += [f"a free, empty session was not zero: {row}"] if (row["usd"], row["turns"], "is_error" in row) != (0.0, 0, False) else []
        (where / "t.py").write_text("pass\n", encoding="utf-8")
        done = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--test", failing], cwd=where, capture_output=True, text=True)
        bad += [f"the command line did not say PASS and exit 0: {done.returncode} {done.stdout!r}"] if (
            done.returncode != 0 or not done.stdout.startswith("PASS  $0.0000  0 turns")) else []
    print("fixtests selftest:", "PASS" if not bad else f"FAIL {bad}")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="fixtests.py", description=(__doc__ or "").split("\n\n")[0])
    ap.add_argument("--test", default="python -m pytest -q")
    ap.add_argument("--model", default="haiku")
    ap.add_argument("--settings", action="store_true")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    repo = Path.cwd()
    if a.dry:
        print(shlex.join(command(a.test, "<the failing tail>", repo, a.model, a.settings)))
        return 0
    r = fix(repo, a.test, a.model, a.settings)
    extra = f" ({', '.join(r['touched'])})" if r.get("touched") else ""
    print(f"{r['outcome']}{extra}  ${r['usd']:.4f}  {r['turns']} turns  {r['seconds']} s")
    if r.get("tail"):
        print(r["tail"])
    if os.environ.get("FIXTESTS_LOG"):
        with open(os.environ["FIXTESTS_LOG"], "a", encoding="utf-8") as f:
            f.write(json.dumps({k: v for k, v in r.items() if k != "tail"} | {"model": a.model, "test": a.test}) + "\n")
    return r["code"]


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
