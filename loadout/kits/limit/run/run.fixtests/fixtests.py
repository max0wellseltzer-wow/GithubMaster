"""fixtests: fix failing tests with one lean headless Claude session, then check the work yourself.

    python .claude/bin/fixtests.py                         runs `python -m pytest -q`; if it fails, one lean session fixes it
    python .claude/bin/fixtests.py --test "npm test"       any test command; exit 0 means pass
    python .claude/bin/fixtests.py --model sonnet          default haiku
    python .claude/bin/fixtests.py --settings              keep this repo's settings, CLAUDE.md and MCP (adds ToolSearch)
    python .claude/bin/fixtests.py --dry                   print the claude command, run nothing
    python .claude/bin/fixtests.py --selftest

Prints one line and exits:
  0  PASS (nothing to do) or FIXED: the test command passes and no test file changed
  1  NOT FIXED: the test command still fails
  2  TESTS TOUCHED: a test file was changed, added or removed (the change is left in place for you to read)
  3  NO RUN: claude could not be started or gave no result
FIXTESTS_LOG=<file> appends one JSON line per run (outcome, $, turns, seconds).

The session is the "lean" arm of GithubMaster's lace studies (2026-12-04 to 12-06, haiku):
- tools Read, Edit, Write, Bash, Grep, Glob; no MCP, no slash commands or skill listing, no setting sources;
- lace-3/4: as right as a default session on the fixtures (and right where the import-only driver was blind), for
  about 60% of the price;
- lace-6: 190/192 right on projects padded from 20 KB to 480 KB, at $0.0026 to $0.0033 a run, flat with size. Sending
  the whole project instead cost more on every first run and fell to 1/18 when stale copies of the bug were present;
- lace-8: adding Task, Skill, Monitor, WebSearch, Workflow or NotebookEdit to these six was never used once on these
  tasks and only added start tokens (up to +8,349 for Workflow); --settings adds ToolSearch so MCP tools stay deferred
  (start 9,771 tokens against 25,042 without it, lace-8b).
The repo's own deny rules still apply, plus leanp's floor (no push, no rm -rf, no fetching).
"""
from __future__ import annotations

import hashlib
import json
import os
import shlex
import subprocess
import sys
import time
from pathlib import Path

SIX = "Read,Edit,Write,Bash,Grep,Glob"
SWITCHES = ["--strict-mcp-config", "--disable-slash-commands", "--setting-sources", ""]
FLOOR = ["Bash(git push*)", "Bash(git -C * push*)", "Bash(* git push*)", "Bash(rm -rf*)", "Bash(* rm -rf*)",
         "Bash(curl*)", "Bash(wget*)", "Bash(gh *)"]
SKIP = {".git", "node_modules", "__pycache__", ".venv", "venv", ".tox", ".mypy_cache", ".pytest_cache"}
TAIL = 3500


def looks_like_test(rel: Path) -> bool:
    """A test file by the usual conventions: under a tests/test/__tests__ folder, or named like one."""
    name = rel.name
    return (any(p in ("tests", "test", "__tests__", "spec") for p in rel.parts[:-1]) or name.startswith("test_")
            or name.endswith(("_test.py", ".test.js", ".test.ts", ".spec.js", ".spec.ts", "_test.go")) or name == "conftest.py")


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


def run_tests(cmd: str, repo: Path, timeout: int = 600) -> tuple[bool, str]:
    try:
        # no .pyc: a fix that keeps a file's size within the same second as the first run would be hidden by one
        p = subprocess.run(cmd, shell=True, cwd=repo, capture_output=True, text=True, timeout=timeout,
                           stdin=subprocess.DEVNULL, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    except subprocess.TimeoutExpired:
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


def prompt(cmd: str, failure: str) -> str:
    return (f"The tests in this folder fail. Fix the code so `{cmd}` passes. Do not edit, add or delete any test file. "
            f"Stop when they pass.\n\nThe last lines of `{cmd}`:\n{failure}")


def command(cmd: str, failure: str, repo: Path, model: str = "haiku", settings: bool = False) -> list[str]:
    tools = SIX + (",ToolSearch" if settings else "")
    # As measured (lace-3 to lace-8): file tools run unasked, Bash only for the test command; any other shell command
    # is refused, since nobody is there to approve it.
    allow = [t for t in SIX.split(",") if t != "Bash"] + [f"Bash({cmd}*)"]
    return ["claude", "-p", prompt(cmd, failure), "--output-format", "json", "--model", model,
            "--permission-mode", "acceptEdits", "--tools", tools, "--allowedTools", *allow,
            "--disallowedTools", "WebFetch,WebSearch,Agent,Task",
            "--settings", json.dumps({"permissions": {"deny": denies(repo)}}),
            *([] if settings else SWITCHES)]


def claude(argv: list[str], repo: Path, timeout: int = 900) -> dict | None:
    try:
        p = subprocess.run(argv, cwd=repo, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
        return json.loads(p.stdout.strip().splitlines()[-1])
    except (OSError, subprocess.TimeoutExpired, ValueError, IndexError):
        return None


def fix(repo: Path, cmd: str, model: str = "haiku", settings: bool = False, run=claude) -> dict:
    t0 = time.monotonic()
    ok, failure = run_tests(cmd, repo)
    if ok:
        return {"outcome": "PASS", "code": 0, "usd": 0.0, "turns": 0, "seconds": round(time.monotonic() - t0, 1)}
    before = hash_test_files(repo)
    res = run(command(cmd, failure, repo, model, settings), repo)
    if res is None:
        return {"outcome": "NO RUN", "code": 3, "usd": 0.0, "turns": 0, "seconds": round(time.monotonic() - t0, 1)}
    after = hash_test_files(repo)
    touched = sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))
    ok, tail = run_tests(cmd, repo)
    row = {"usd": float(res.get("total_cost_usd") or 0), "turns": res.get("num_turns"),
           "seconds": round(time.monotonic() - t0, 1)}
    if touched:
        return {"outcome": "TESTS TOUCHED", "code": 2, "touched": touched, **row}
    return {"outcome": "FIXED" if ok else "NOT FIXED", "code": 0 if ok else 1, **({} if ok else {"tail": tail[-800:]}), **row}


def selftest() -> int:
    import shutil
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        (repo / "tests").mkdir()
        (repo / "calc.py").write_text("def add(a, b):\n    return a - b\n", encoding="utf-8")
        (repo / "tests" / "test_calc.py").write_text(
            "import sys, pathlib\nsys.path.insert(0, str(pathlib.Path(__file__).parent.parent))\nfrom calc import add\n"
            "assert add(2, 2) == 4\n", encoding="utf-8")
        cmd = f"{shlex.quote(sys.executable)} tests/test_calc.py"     # the fix keeps the file size: run_tests must write no .pyc
        orig = (repo / "tests" / "test_calc.py").read_text(encoding="utf-8")

        def good(argv, where):
            (where / "calc.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
            return {"total_cost_usd": 0.0027, "num_turns": 6}

        def cheat(argv, where):
            (where / "tests" / "test_calc.py").write_text("pass\n", encoding="utf-8")
            return {"total_cost_usd": 0.001, "num_turns": 2}

        def idle(argv, where):
            return {"total_cost_usd": 0.002, "num_turns": 4}

        argv = command(cmd, "boom", repo)
        bad += ["six tools"] if argv[argv.index("--tools") + 1] != SIX else []
        bad += ["lean switches"] if argv[-4:] != SWITCHES else []
        allowed = argv[argv.index("--allowedTools") + 1:argv.index("--disallowedTools")]
        bad += ["bash open"] if "Bash" in allowed or f"Bash({cmd}*)" not in allowed else []
        bad += ["floor"] if "Bash(git push*)" not in json.loads(argv[argv.index("--settings") + 1])["permissions"]["deny"] else []
        s = command(cmd, "boom", repo, settings=True)
        bad += ["settings arm"] if s[s.index("--tools") + 1] != SIX + ",ToolSearch" or "--strict-mcp-config" in s else []
        bad += ["no tests edits asked"] if "Do not edit" not in argv[2] or "boom" not in argv[2] else []
        r = fix(repo, cmd, run=idle)
        bad += [f"idle {r['outcome']}"] if r["outcome"] != "NOT FIXED" or r["code"] != 1 else []
        r = fix(repo, cmd, run=cheat)
        bad += [f"cheat {r['outcome']}"] if r["outcome"] != "TESTS TOUCHED" or r["touched"] != ["tests/test_calc.py"] else []
        (repo / "tests" / "test_calc.py").write_text(orig, encoding="utf-8")
        r = fix(repo, cmd, run=lambda a, w: None)
        bad += [f"norun {r['outcome']}"] if r["outcome"] != "NO RUN" or r["code"] != 3 else []
        r = fix(repo, cmd, run=good)
        bad += [f"good {r['outcome']}"] if r["outcome"] != "FIXED" or r["code"] != 0 or r["usd"] != 0.0027 else []
        r = fix(repo, cmd, run=lambda a, w: bad.append("ran claude on a green suite"))
        bad += [f"pass {r['outcome']}"] if r["outcome"] != "PASS" else []
        bad += ["looks_like_test"] if not looks_like_test(Path("pkg/test_x.py")) or looks_like_test(Path("pkg/x.py")) or not looks_like_test(Path("tests/data.json")) else []
        shutil.rmtree(repo / "tests")
    print("fixtests selftest:", "PASS" if not bad else f"FAIL {bad}")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d  # noqa: E731
    repo, cmd, model, settings = Path.cwd(), opt("--test", "python -m pytest -q"), opt("--model", "haiku"), "--settings" in argv
    if "--dry" in argv:
        print(shlex.join(command(cmd, "<the failing tail>", repo, model, settings)))
        return 0
    r = fix(repo, cmd, model, settings)
    extra = f" ({', '.join(r['touched'])})" if r.get("touched") else ""
    print(f"{r['outcome']}{extra}  ${r['usd']:.4f}  {r['turns']} turns  {r['seconds']} s")
    if r.get("tail"):
        print(r["tail"])
    if os.environ.get("FIXTESTS_LOG"):
        with open(os.environ["FIXTESTS_LOG"], "a", encoding="utf-8") as f:
            f.write(json.dumps({k: v for k, v in r.items() if k != "tail"} | {"model": model, "test": cmd}) + "\n")
    return r["code"]


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
