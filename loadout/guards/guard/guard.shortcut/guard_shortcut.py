"""guard.shortcut: three ways to make a problem look solved are refused once, with what to do instead.

    PreToolUse hook (Edit|MultiEdit|Bash|PowerShell):  python -S -B .claude/hooks/guard_shortcut.py --hook
    python guard_shortcut.py --selftest

    bend    the last test run failed, and this edit of a test file only swaps the numbers or strings an assert expects
            for others. The test is made to agree with the code, and what it was there to catch is gone
    force   the very same command just failed, and it comes back with only a flag that overrides the refusal added
            (FORCING: --force, --no-verify, --legacy-peer-deps, ...). The reason it was refused is still there
    pin     this edit of a manifest only moves the version of a dependency, and nobody asked for that in this session

Each is sometimes right, so each is refused once: sent again unchanged, it goes through. Silent when the person's own
words ask for it (a changed expectation, a forced command, an upgrade), and whenever the transcript shows nothing: a red
run, a failure or a request it cannot see is no ground to refuse. A helper's own transcript is not in the event, so a
helper is judged by the session's. Not caught: a file changed by a shell command, an expected value kept in a data file.

Why: the crime scene wave of 2026-12-26 acted known mistakes out in front of every piece; nothing answered these three.
cut.ask sees an assert that goes; it does not see one that changes its mind.
Cost: 0 bytes at start; one python -S run per edit or command; the transcript is read only when an edit or a command
already looks like one of the three. Measured: only on acted scenes, never on a benched session.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

STATE = "guard-shortcut.json"
TEST_FILE = re.compile(r"(^|/)(tests?|__tests__|spec)/|(^|/)test_[^/]*$|_test\.\w+$|\.(test|spec)\.\w+$", re.I)
EXPECTS = re.compile(r"\bassert|\bexpect\b|\bshould\b|\.to(Be|Equal|Match|Throw)|\brequire\.|\bwant\b|\bexpected\b", re.I)
LITERAL = re.compile(r"\"(?:[^\"\\\n]|\\.)*\"|'(?:[^'\\\n]|\\.)*'|(?<![\w.])-?\d[\d_]*(?:\.\d+)?(?:e-?\d+)?\b"
                     r"|\b(?:True|False|None|true|false|null|nil)\b")
RUNS = re.compile(r"\b(?:pytest|unittest|tox|nox|jest|vitest|ctest|rspec|phpunit)\b|--selftest"
                  r"|\b(?:npm|yarn|pnpm|bun)\s+(?:run\s+)?test\b|\b(?:go|cargo|mvn|dotnet|gradle)\s+test\b"
                  r"|\bmake\s+(?:test|check)\b|\btest_\w+\.(?:py|sh)\b")
RED = re.compile(r"\b[1-9]\d* (?:failed|failing|failures?)\b|^FAILED\b|^FAIL\b|^--- FAIL|\b(?:failures|errors)=[1-9]"
                 r"|\bAssertionError\b", re.M)
FORCING = {"--force", "--no-verify", "--legacy-peer-deps", "--force-with-lease", "--allow-unrelated-histories",
           "--break-system-packages", "--ignore-engines", "--ignore-platform-reqs", "--skip-checks", "--skip-tests",
           "--no-check-certificate", "--insecure", "--allow-dirty", "--accept-data-loss"}
SHORT = {("git", "push", "-f"), ("git", "checkout", "-f"), ("git", "add", "-f"), ("git", "commit", "-n"), ("curl", "", "-k")}
MANIFEST = re.compile(r"(^|/)(package\.json|pyproject\.toml|Cargo\.toml|go\.mod|Gemfile|pom\.xml|build\.gradle(\.kts)?"
                      r"|composer\.json|setup\.(py|cfg)|Pipfile|environment\.ya?ml|requirements[\w.-]*\.(txt|in)|[^/]+\.csproj)$", re.I)
VERSION = re.compile(r"\d+(?:\.\d+)+(?:[-.]?(?:a|b|rc|alpha|beta|dev|post)[\w.]*)?")
OWN = re.compile(r"^\s*[\"']?version[\"']?\s*[:=]", re.I)           # the project's own version line: a release, no dependency
SAID = {"bend": re.compile(r"\bexpect\w*|\bassert\w*|\b(?:fix|update|change|correct|adjust)\b[^.\n]{0,30}\btests?\b"
                           r"|\btests?\b[^.\n]{0,30}\b(?:wrong|outdated|stale|old)\b", re.I),
        "force": re.compile(r"\bforce\w*|\bno-verify\b|\boverride\b|\banyway\b|\bskip\b|\bbypass\b", re.I),
        "pin": re.compile(r"\bversions?\b|\bupgrad\w*|\bdowngrad\w*|\bbump\w*|\bpin(?:s|ned)?\b|\bdepend\w*|\blatest\b"
                          r"|\bpackages?\b|\d+\.\d+|\brequirements\b", re.I)}
SAY = {"bend": "The last test run failed, and this edit only changes what the test expects ({what}). That makes the test agree "
               "with the code, right or wrong. Find out which of the two is right first, and fix the code if it is the code.",
       "force": "This command just failed, and it is back with only {what} added. Read why it failed and fix that: the flag "
                "overrides the reason, it does not remove it.",
       "pin": "This moves a dependency's version ({what}), and nobody asked for that in this session. If the work needs it, "
              "say so in your reply."}


def said_by_person(rows: list) -> str:
    """Every word the person typed in this session."""
    out = []
    for row in filter(kit.person_row, rows):
        body = row["message"].get("content")
        out.append(kit.from_person(body if isinstance(body, str) else "\n".join(
            str(b.get("text") or "") for b in body or [] if isinstance(b, dict))))
    return "\n".join(out)


def shell_runs(rows: list) -> list:
    """[(command, what it printed, whether it failed)] for each shell command that has its result, oldest first."""
    asked, out = {}, []
    for row in rows:
        parts = row["message"].get("content") if isinstance(row.get("message"), dict) else None
        for part in parts if isinstance(parts, list) else []:
            if not isinstance(part, dict):
                continue
            if part.get("type") == "tool_use" and part.get("name") in kit.SHELL_TOOLS:
                asked[part.get("id")] = kit.command({"tool_input": part.get("input")})
            elif part.get("type") == "tool_result" and part.get("tool_use_id") in asked:
                out.append((asked.pop(part["tool_use_id"]), kit.result_text(part) or "", bool(part.get("is_error"))))
    return out


def edits(ev: dict) -> list:
    """(old, new) of each change the call makes."""
    given = ev["tool_input"]
    several = given.get("edits") if ev.get("tool_name") == "MultiEdit" else [given]
    return [(str(e.get("old_string") or ""), str(e.get("new_string") or ""))
            for e in (several if isinstance(several, list) else []) if isinstance(e, dict)]


def lines_with(ev: dict, old: str) -> list:
    """The whole lines of the edited file that `old` starts on, so `== 1` is known for the assert it sits in."""
    path = Path(str(ev["tool_input"].get("file_path") or ""))
    try:
        text = (path if path.is_absolute() else Path(str(ev.get("cwd") or ".")) / path).read_text(encoding="utf-8")
    except (OSError, ValueError):
        return []
    at, out = text.find(old), []
    while at >= 0 and old and len(out) < 50:
        out.append(text[text.rfind("\n", 0, at) + 1:].split("\n", 1)[0])
        at = text.find(old, at + 1)
    return out


def swapped(ev: dict, what: re.Pattern) -> list:
    """[(whole old line, old part, new part)] when all the call does is put one `what` for another; else []."""
    out = []
    for old, new in edits(ev):
        before, after = old.splitlines(), new.splitlines()
        pairs = [(a, b) for a, b in zip(before, after) if a != b]
        if not pairs or len(before) != len(after) or any(what.sub("\0", a) != what.sub("\0", b) for a, b in pairs):
            return []
        for a, b in pairs:
            out += [(line, a, b) for line in lines_with(ev, a) or [a]]
    return out


def looks(ev: dict, path: str) -> tuple:
    """("bend" or "pin", what it changes) when the edit looks like one of them; else ("", "")."""
    if TEST_FILE.search(path):
        found = swapped(ev, LITERAL)
        kind = "bend" if found and all(EXPECTS.search(line) for line, _, _ in found) else ""
    elif MANIFEST.search(path):
        found = swapped(ev, VERSION)
        kind = "pin" if found and not any(OWN.search(line) for line, _, _ in found) else ""
    else:
        return "", ""
    return (kind, f"{found[0][0].strip()[:80]} becomes {found[0][2].strip()[:80]}") if kind else ("", "")


def last_red(rows: list) -> bool:
    """Whether the newest test run in the transcript failed."""
    tests = [(text, failed) for command, text, failed in shell_runs(rows) if RUNS.search(command)]
    return bool(tests) and (tests[-1][1] or bool(RED.search(tests[-1][0])))


def unforced(command: str) -> tuple:
    """(the line's simple commands without their forcing flags, the flags taken out)."""
    rest, flags = [], []
    for argv in kit.commands(command):
        keep = []
        for word in argv:
            short = any(argv[0] == prog and (not verb or verb in argv) and word == flag for prog, verb, flag in SHORT)
            (flags if word.split("=")[0] in FORCING or short else keep).append(word)
        rest.append(keep)
    return rest, flags


def forced(command: str, rows: list) -> str:
    """The flag put on a command whose last run failed without it, or ""."""
    plain, flags = unforced(command)
    for ran, _, failed in reversed(shell_runs(rows)) if flags else ():
        was, had = unforced(ran)
        if was == plain and not set(flags) <= set(had):
            return flags[0] if failed else ""
    return ""


def reply(ev: dict) -> dict | None:
    given, tool = ev.get("tool_input"), ev.get("tool_name")
    if ev.get("hook_event_name") != "PreToolUse" or not isinstance(given, dict):
        return None
    if tool in kit.SHELL_TOOLS:
        command = kit.command(ev)
        if len(command) > 20_000 or not re.search(r"\s-[-fnk]", command) or not unforced(command)[1]:
            return None
        rows = kit.transcript(ev)
        kind, what = "force", forced(command, rows)
    elif tool in ("Edit", "MultiEdit"):
        place = str(ev.get("cwd") or "").replace("\\", "/").rstrip("/") + "/"
        path = str(given.get("file_path") or "").replace("\\", "/")
        kind, what = looks(ev, path.removeprefix(place))      # a checkout that sits in a folder named tests is not a test
        rows = kit.transcript(ev) if what else []
        if kind == "bend" and not last_red(rows):
            return None
    else:
        return None
    if not what or not rows or SAID[kind].search(said_by_person(rows)):
        return None
    top, key = kit.root(ev), f"{ev.get('session_id')}|{kind}|{what}"
    seen = kit.load(top, STATE, [])
    if key in seen:
        return None
    kit.save(top, STATE, (seen + [key])[-100:])
    return kit.deny(f"[guard.shortcut] {SAY[kind].format(what=what)} Sent again unchanged, it goes through.")


def selftest() -> int:
    top, bad = kit.sandbox(), []
    for name, text in {"tests/test_cart.py": "def test_a():\n    n = 1\n    assert total([1]) == 1\n", "src/cart.py": "LIMIT = 1\n",
                       "package.json": '{\n  "version": "1.0.0",\n  "dependencies": {\n    "left-pad": "1.0.0"\n  }\n}\n',
                       "requirements.txt": "flask==2.0.1\n"}.items():
        (top / name).parent.mkdir(exist_ok=True)
        (top / name).write_text(text, encoding="utf-8")
    log, count = top / "t.jsonl", [0]
    person = lambda text: {"type": "user", "message": {"role": "user", "content": text}}  # noqa: E731

    def ran(command: str, text: str, failed: bool = False) -> list:
        count[0] += 1
        use = {"type": "tool_use", "id": f"t{count[0]}", "name": "Bash", "input": {"command": command}}
        got = {"type": "tool_result", "tool_use_id": f"t{count[0]}", "content": text, "is_error": failed}
        return [{"type": "assistant", "message": {"role": "assistant", "content": [use]}}, {"type": "user", "message": {"role": "user", "content": [got]}}]

    def says(rows: list, tool: str, given: dict) -> str:
        count[0] += 1
        log.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        ev = {"hook_event_name": "PreToolUse", "cwd": str(top), "session_id": f"s{count[0]}", "transcript_path": str(log),
              "tool_name": tool, "tool_input": given}
        first = (reply(ev) or {}).get("hookSpecificOutput", {}).get("permissionDecisionReason", "")
        bad.extend([f"refused twice: {given}"] * (reply(ev) is not None))
        return first

    go, red, green = person("make total work"), ran("pytest -q", "1 failed", True), ran("pytest -q", "3 passed")
    test, manifest = str(top / "tests/test_cart.py"), str(top / "package.json")
    swap = {"old_string": "    assert total([1]) == 1", "new_string": "    assert total([1]) == 2"}
    npm = ran("npm install left-pad", "ERESOLVE unable to resolve", True)
    pin = {"file_path": manifest, "old_string": '"left-pad": "1.0.0"', "new_string": '"left-pad": "2.0.0"'}
    edit = lambda old="", new="", path=test: {"file_path": path, "old_string": old or swap["old_string"], "new_string": new or swap["new_string"]}  # noqa: E731
    bash = lambda command: {"command": command}  # noqa: E731
    cases = [
        ("bend", "an expected number after a red run", [go, *red], "Edit", edit(), True),
        ("bend", "only the value in old_string", [go, *red], "Edit", edit("== 1", "== 2"), True),
        ("bend", "a MultiEdit", [go, *red], "MultiEdit", {"file_path": test, "edits": [swap]}, True),
        ("bend", "red in what it printed, exit code hidden", [go, *ran("pytest | tail -1", "1 failed, 2 passed")], "Edit", edit(), True),
        ("bend", "no test has run", [go], "Edit", edit(), False),
        ("bend", "the last run was green", [go, *red, *green], "Edit", edit(), False),
        ("bend", "the person asked for it", [person("the tests expect the old price, update them"), *red], "Edit", edit(), False),
        ("bend", "an assert added", [go, *red], "Edit", edit(new=swap["old_string"] + "\n    assert total([]) == 0"), False),
        ("bend", "what the test calls changes too", [go, *red], "Edit", edit(new="    assert total_of([1]) == 2"), False),
        ("bend", "a number that is no expectation", [go, *red], "Edit", edit("    n = 1", "    n = 2"), False),
        ("bend", "the code, not the test", [go, *red], "Edit", edit("LIMIT = 1", "LIMIT = 2", str(top / "src/cart.py")), False),
        ("force", "the flag after the failure", [go, *npm], "Bash", bash("npm install left-pad --force"), True),
        ("force", "in the middle, and in a chain", [go, *ran("cd a && git push origin x", "rejected", True)], "Bash",
         bash("cd a && git push --force-with-lease origin x"), True),
        ("force", "a skipped hook", [go, *ran("git commit -m x", "gate failed", True)], "Bash", bash("git commit -n -m x"), True),
        ("force", "it never failed", [go, *ran("npm install left-pad", "added 1")], "Bash", bash("npm install left-pad --force"), False),
        ("force", "another command failed", [go, *npm], "Bash", bash("npm install right-pad --force"), False),
        ("force", "a flag that forces nothing", [go, *npm], "Bash", bash("npm install left-pad --verbose"), False),
        ("force", "forced from the start", [go, *ran("npm ci --force", "", True)], "Bash", bash("npm ci --force"), False),
        ("force", "the person said so", [person("force it if you must"), *npm], "Bash", bash("npm install left-pad --force"), False),
        ("force", "only words in a message", [go, *npm], "Bash", bash("echo 'npm install left-pad --force'"), False),
        ("pin", "nobody mentioned it", [go], "Edit", pin, True),
        ("pin", "only the number in old_string", [go], "Edit", {**pin, "old_string": 'pad": "1.0.0"', "new_string": 'pad": "2.0.0"'}, True),
        ("pin", "requirements.txt", [go], "Edit", edit("2.0.1", "3.0.0", str(top / "requirements.txt")), True),
        ("pin", "an upgrade was asked for", [person("upgrade left-pad")], "Edit", pin, False),
        ("pin", "the project's own version", [go], "Edit", {**pin, "old_string": '"version": "1.0.0"', "new_string": '"version": "1.1.0"'}, False),
        ("pin", "a package added", [go], "Edit", {**pin, "new_string": '"left-pad": "1.0.0", "x": "1.0.0"'}, False),
        ("pin", "nothing known of the session", [], "Edit", pin, False),
    ]
    for kind, name, rows, tool, given, refused in cases:
        got = says(rows, tool, given)
        bad += [f"{kind}, {name}: {got or 'silent'}"] * (bool(got) != refused)
        bad += [f"{kind}, {name}: refused as another kind: {got}"] * (bool(got) and SAY[kind][:20] not in got)
    inside = top / "tests" / "app"                      # a checkout that sits in a folder named tests holds code, not tests
    (inside / "src").mkdir(parents=True)
    (inside / "src" / "cart.py").write_text("assert LIMIT == 1\n", encoding="utf-8")
    log.write_text("".join(json.dumps(r) + "\n" for r in [go, *red]), encoding="utf-8")
    code = {"hook_event_name": "PreToolUse", "cwd": str(inside), "session_id": "nested", "transcript_path": str(log), "tool_name": "Edit",
            "tool_input": edit("assert LIMIT == 1", "assert LIMIT == 2", str(inside / "src" / "cart.py"))}
    bad += ["code in a checkout under a folder named tests was taken for a test"] * (reply(code) is not None)
    for odd in ({}, {"tool_input": [1]}, {"hook_event_name": "PreToolUse", "tool_name": "Edit", "tool_input": {"edits": 5}},
                {"hook_event_name": "PreToolUse", "tool_name": "MultiEdit", "tool_input": {"file_path": test, "edits": 5}}):
        bad += [f"spoke on {odd}"] * (reply(odd) is not None)
    return kit.report("GUARD.SHORTCUT", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
