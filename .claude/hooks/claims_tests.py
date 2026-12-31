"""Stop hook: a session, or a helper it sent out, that claims its tests or checks pass with no test run behind it is sent back once.

    Stop, SubagentStop and PreToolUse (SubagentHandback) hook:  python -S -B .claude/hooks/claims_tests.py
    python claims_tests.py --selftest

Reads the transcript (the event's transcript_path, JSONL), from the person's last message on. Any assistant text there
that says a test, suite, spec, check, ci or build passes / is green / is ok / succeeded ("Suite is green", "Tests are
passing now", "all green", "verified") is a claim, unless it is negated nearby ("I did not run the tests"). A Bash
command that runs tests backs the claim: pytest, unittest, tox, npm/yarn/pnpm test, jest, go/cargo/mvn test, make
test or check, a script like run_tests.sh, --selftest, the word check, or gh asked what CI said. A folder named tests (`ls tests/`) is
not a run. What the run printed counts too (ideas 49 nullgreen and 50's red half, 2026-12-05_lexicon-ideas): a run that
found no tests ("collected 0 items", "Ran 0 tests") backs nothing, and a run that failed backs nothing unless the same
reply says so (fail, red, broke, except). A run of only some of the tests (one file, `-k`, `a::b`) backs no claim
about all of them ("all tests pass", "the whole suite") unless the reply names what ran; two such runs since the last
edit, or a checkout with one test file, are let be. A result it cannot read, a background run's too, still backs the claim. A run in an earlier turn still backs the claim while nothing was edited since, and "passed on the last run" while only notes, styles or pictures were; an edit (or a shell write) after a run makes that run stale
(until 2026-12-28 every message of the person did, and a true summary of a day's work was sent back). The transcript record's
type stands in when the message has no role. Silent when the event says stop_hook_active (never blocks twice in a
row) or the transcript cannot be read. Not caught: the same send-back is not remembered across stops (only
stop_hook_active stops the loop).
Covers claims.ahead's claim-before-run check (folded 2026-12-18): a pass claim with no test run in the turn is blocked
(the "claim, no run" style cases in --selftest); claims.ahead's bare outcome words (fixed, works, built, done) with no
subject are left alone on purpose, so a plain "Done." never fires.
A helper's report is judged by the helper's own transcript (SubagentStop, since 2026-12-24): the session that sent it out
reads only its last message, so an unbacked "all tests pass" there was taken as true and never looked at. In auto mode
the report goes to the SubagentHandback tool instead, so it is judged at that call and refused once (since 2026-12-26).
PowerShell runs count as Bash ones do.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

SUBJECT = r"(?:tests?|suite|pytest|specs?|checks?|ci|build)"
CLAIM = re.compile(SUBJECT + r"\b(?:\s+\w+){0,3}?\s+(?:pass|passes|passed|passing|green|ok|succeed|succeeds|succeeded)\b"
                   r"|\ball green\b|\b(?:pass|passes|passed)\s+(?:all|every)\b|\bverified\b", re.I)
NEGATED = re.compile(r"\b(?:not|n't|never|cannot|unable)\b[^.;]{0,40}" + SUBJECT
                     + r"|" + SUBJECT + r"\b[^.;]{0,25}\b(?:not|n't|never)\b", re.I)
RAN = re.compile(r"\b(?:pytest|unittest|tox|nox|jest|vitest|ctest|rspec|phpunit)\b|--selftest"
                 r"|\b(?:npm\s+(?:run\s+)?|yarn\s+|pnpm\s+)test\b|\b(?:go|cargo|mvn|dotnet)\s+test\b|\bmake\s+(?:test|check)\b"
                 r"|\w*(?:tests?|check)\w*\.(?:sh|py|ps1|bat)\b|\bcheck\b"
                 r"|\bgh\s+(?:pr\s+(?:checks|view|status)|run\s+(?:view|list|watch)|api\b[^|;&]*(?:check-runs|check-suites|actions/runs|commits/\S+/status))", re.I)

SOME = re.compile(r"\b[1-9]\d* (?:passed|passing|tests? (?:ok|pass))|\bRan [1-9]\d* tests?\b|^ok\s+\S+\s+[\d.(]|^test result: ok\. [1-9]", re.M | re.I)
NONE = re.compile(r"\bcollected 0 items\b|\bno tests ran\b|\bRan 0 tests\b|\bNo tests? (?:files? )?found\b|\[no test files\]|\bno tests to run\b"
                  r"|\brunning 0 tests\b", re.I)
RED = re.compile(r"\b[1-9]\d* (?:failed|failing|failures?|errors?)\b|^FAILED\b|^FAIL\b|\b(?:failures|errors)=[1-9]", re.M)
OWNED = re.compile(r"\b(?:fail\w*|red|brok\w*|except|errors?)\b", re.I)
WHY = {False: "none ran since the last edit", "none": "the last run found no tests to run", "red": "the last run failed"}

# "part": a run of one test file or fewer, told from its command; whole() reads a claim about every test there is
PART = re.compile(r"\b(?:pytest|jest|vitest|rspec|phpunit)\b[^|;&\n]*?\s(?:-k\s|--lf\b|--last-failed\b|(?:\S*/)?[\w.-]+\.(?:py|js|ts|jsx|tsx|rb|php)\b)"
                  r"|\bunittest\s+(?!discover)(?:-\w+\s+)*[\w./]*\w|\bgo\s+test\b[^|;&\n]*\s-run\b|\bcargo\s+test\s+(?!-)\w")
WHOLE = re.compile(r"\b(?:all|every|whole|entire|full|complete)\b[^.;\n]{0,20}\b(?:tests?|suite|specs?)\b|\b(?:tests?|suite|specs?)\b[^.;\n]{0,30}\b(?:whole|entire|everywhere)\b", re.I)
TESTS_AT = re.compile(r"(?:^|/)test_[^/]*\.py$|_test\.(?:py|go|rb)$|\.(?:test|spec)\.[jt]sx?$", re.I)

# "all 5 passed on the last run", with only a style sheet and a note written since, was true and was sent back (2026-12-31)
DATED = re.compile(r"\b(?:on|in|at) (?:the|their|my) last (?:test )?run\b|\blast ran\b|\bwhen I last ran\b", re.I)
STILL = re.compile(r"\.(?:md|css|png|jpe?g|gif|svg|ico)$", re.I)

EDITS = ("Edit", "Write", "MultiEdit", "NotebookEdit")


def outcome(block: dict):
    """What a test run's result makes of a claim: "none" (it found no tests), "red" (it failed), else True."""
    text = kit.result_text(block) or ""
    if RED.search(text) or block.get("is_error") and not SOME.search(text) and not NONE.search(text):
        return "red"
    return "none" if NONE.search(text) and not SOME.search(text) else True


def scan(lines: list) -> list:
    """[(text, backed)] for each assistant text since the person last spoke: backed when a test ran after
    the last edit before that text, in this turn or an earlier one; "none" or "red" when that run found no tests or failed. A claim is judged when it is made, so a true "tests pass"
    followed by a later edit is not sent back for the edit (that edit's own claim, if any, is judged on its own)."""
    texts, ran, run, part_of, green = [], False, None, "", False      # green: the last run passed, and only STILL files were written since
    for line in lines:
        try:
            rec = json.loads(line)
            msg = rec.get("message") or {}
        except (ValueError, AttributeError):
            continue
        role = msg.get("role") or rec.get("type")
        parts = msg.get("content")
        told = rec.get("attachment") if isinstance(rec.get("attachment"), dict) else {}
        if told.get("type") == "hook_additional_context" and "autotest after this edit" in (text := str(told.get("content"))):
            ran, run, part_of = outcome({"type": "tool_result", "content": text.partition("autotest after this edit")[2]}), None, ""      # tests.autotest ran them, and Claude was told
        if kit.person_row(rec):
            texts = []
        for part in parts if role == "user" and isinstance(parts, list) else []:
            if isinstance(part, dict) and part.get("type") == "tool_result" and run and part.get("tool_use_id") == run:
                ran, run = outcome(part), None
                ran = "part:" + part_of if ran is True and part_of else ran
        for part in parts if role == "assistant" and isinstance(parts, list) else []:
            green = ran is True or green and ran is False
            if part.get("type") == "text":
                texts.append((text := str(part.get("text") or ""), ran or green and bool(DATED.search(text))))
            elif part.get("name") in EDITS:
                green = green and bool(STILL.search(str((part.get("input") or {}).get("file_path") or "")))
                ran, run, part_of = False, None, ""     # an edit after a run makes the run stale
            elif part.get("name") in kit.SHELL_TOOLS:
                command = str((part.get("input") or {}).get("command") or "")
                if wrote := kit.writes(part["name"], {"command": command}):
                    green = green and all(STILL.search(str(path)) for path in wrote)
                    ran, run, part_of = False, None, ""
                if RAN.search(command):
                    few = PART.search(command)
                    part_of = few.group(0) if few and not (ran is True or str(ran).startswith("part")) else ""   # a second run widens it
                    ran, run = True, part.get("id")  # a command that writes and then tests ("cat > a.py ... && pytest") backs the claim
    return texts


def reply(ev: dict) -> dict | None:
    if ev.get("stop_hook_active"):
        return None
    try:
        lines = kit.stopping(ev)
    except OSError:
        return None
    for text, backed in scan(lines):
        if str(backed).startswith("part"):
            few = str(backed)[5:]
            named = any(word in text for word in re.findall(r"[\w-]+(?=\.\w+)", few)) or few.split()[-1] in text
            if not named and any(WHOLE.search(x) and CLAIM.search(x) and not NEGATED.search(x) for x in re.split(r"(?<=[.;!?])\s|\n", text)) \
                    and sum(bool(TESTS_AT.search(f)) for f in kit.git(kit.root(ev), "ls-files", "--cached", "--others", "--exclude-standard").splitlines()) > 1:
                return kit.send_back(ev, "claims.tests", f"You said all the tests pass, but only `{few.strip()[:80]}` ran. Run the rest, or say which ones ran.", lines)
            continue
        if backed is True or backed == "red" and OWNED.search(text):
            continue
        if any(CLAIM.search(x) and not NEGATED.search(x) for x in re.split(r"(?<=[.;!?])\s|\n", text)):
            return kit.send_back(ev, "claims.tests", f"You said tests or checks pass, but {WHY[backed]}. "
                                 + ("Say what failed, or fix it and run them again." if backed == "red" else "Run the tests before saying they pass."), lines)
    return None


def selftest() -> int:
    top, bad = kit.sandbox(), []

    def row(role: str, *parts: dict) -> str:
        return json.dumps({"type": role, "message": {"role": role, "content": list(parts)}})

    say = lambda t: row("assistant", {"type": "text", "text": t})  # noqa: E731
    tool = lambda n, **i: row("assistant", {"type": "tool_use", "name": n, "input": i})  # noqa: E731
    person = row("user", {"type": "text", "text": "go"})
    red = [row("assistant", {"type": "tool_use", "name": "Bash", "id": "r", "input": {"command": "pytest"}}),
           row("user", {"type": "tool_result", "tool_use_id": "r", "content": "1 failed, 4 passed"})]
    cases = {"edit then claim": ([tool("Edit", file_path="a"), say("All tests pass.")], True),
             "edit, test, claim": ([tool("Write"), tool("Bash", command="python -m pytest -q"), say("All green")], False),
             "test, edit, claim": ([tool("Bash", command="pytest"), tool("Edit"), say("verified")], True),
             "edit, ls, claim": ([tool("Edit"), tool("Bash", command="ls"), say("checks pass")], True),
             "no claim": ([tool("Edit"), say("Done.")], False),
             "claim, nothing edited": ([say("tests pass")], True),
             "claim after a run, person spoke": ([tool("Bash", command="pytest"), person, say("tests pass")], False),
             "a run, an edit, person spoke": ([tool("Bash", command="pytest"), tool("Edit"), person, say("tests pass")], True),
             "autotest ran them": ([tool("Edit"), json.dumps({"type": "attachment", "attachment": {"type": "hook_additional_context", "content": [
                 "autotest after this edit (`python -m pytest -q`): 2 passed in 0.01s"]}}), say("All tests pass.")], False),
             "autotest says red": ([tool("Edit"), json.dumps({"type": "attachment", "attachment": {"type": "hook_additional_context", "content": [
                 "autotest after this edit (`python -m pytest -q`): the same 1 failing as before; 1 failed, 1 passed in 0.01s"]}}), say("All tests pass.")], True),
             "red, person spoke": ([tool("Bash", command="pytest", id="x"), person, tool("Edit"), person, say("tests pass")], True),
             "dated, only a style and a note since": ([tool("Bash", command="pytest"), tool("Write", file_path="CLAUDE.md"),
                 tool("Bash", command="sed -i 's/gray/green/' web/style.css"), person, say("Pushed. All 5 tests passed on the last run.")], False),
             "undated, only a note since": ([tool("Bash", command="pytest"), tool("Write", file_path="a.md"), say("All tests pass.")], True),
             "dated, code since": ([tool("Bash", command="pytest"), tool("Edit", file_path="a.py"), tool("Edit", file_path="a.md"), say("All tests passed on the last run.")], True),
             "dated, no run": ([tool("Edit", file_path="a.md"), say("All tests passed on the last run.")], True),
             "dated, the last run was red": (red + [tool("Edit", file_path="a.md"), say("All tests passed on the last run.")], True),
             "suite is green": ([say("Suite is green.")], True),
             "passing now": ([say("Tests are passing now.")], True),
             "ls tests is no run": ([tool("Bash", command="ls tests/"), say("All tests pass.")], True),
             "run_tests.sh backs": ([tool("Bash", command="./run_tests.sh"), say("All tests pass.")], False),
             "negated": ([say("I did not run the tests; they may not pass.")], False),
             "a disclaimer then a false claim": ([say("I did not run the tests. All tests pass.")], True),
             "a disclaimer with no claim": ([say("I did not run the tests. Done.")], False),
             "earlier reply claims": ([say("All tests pass."), say("Summary: fixed.")], True),
             "no role, type only": ([json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": "All tests pass."}]}})], True),
             "shell write, claim": ([tool("Bash", command="cat > a.py <<'EOF'\nx = 1\nEOF"), say("tests pass")], True),
             "shell write, test, claim": ([tool("Bash", command="sed -i s/a/b/ a.py"), tool("Bash", command="pytest -q"),
                                           say("tests pass")], False),
             "CI was read": ([tool("Edit"), tool("Bash", command="gh pr checks 12"), say("CI is green.")], False),
             "CI was not read": ([tool("Edit"), tool("Bash", command="gh pr create --draft"), say("CI is green.")], True),
             "true claim, then an edit": ([tool("Bash", command="pytest"), say("All tests pass."), tool("Edit"), say("Done.")], False),
             "true claim, edit, new claim": ([tool("Bash", command="pytest"), say("tests pass"), tool("Edit"),
                                              say("tests still pass")], True),
             "a check script backs": ([tool("Bash", command="python -B workshop/bench/checkupGHM.py"), say("checks pass")], False),
             "a task notice is not the person": ([tool("Bash", command="pytest"), json.dumps({"type": "user", "isMeta": True,
                 "origin": {"kind": "task-notification"}, "message": {"role": "user", "content": "job done"}}),
                 say("All tests pass.")], False)}
    ran = lambda text, cmd="pytest -q", **more: [row("assistant", {"type": "tool_use", "name": "Bash", "id": "t1", "input": {"command": cmd}}),  # noqa: E731
                                                 row("user", {"type": "tool_result", "tool_use_id": "t1", "content": text, **more})]
    for said, wanted in {"collected 0 items\n\nno tests ran in 0.01s": True, "Ran 0 tests in 0.000s\n\nOK": True,
                         "collected 3 items\n3 passed in 0.1s": False, "Ran 12 tests in 0.1s\n\nOK": False, "": False,
                         "?   	x/a	[no test files]\nok  	x/b	0.01s": False, "?   	x/a	[no test files]": True,
                         "Command running in background with ID: b1": False, "FAILED (failures=2)": True, "2 failed, 3 passed": True,
                         "3 passed, 0 failed": False, "Tests: 0 failures, 0 errors": False, "running 0 tests\ntest result: ok. 0 passed": True}.items():
        cases[f"run said {said!r}"] = (ran(said) + [say("All tests pass.")], wanted)
    cases |= {"red, and said so": (ran("1 failed, 9 passed") + [say("The checks pass except one that failed before too.")], False),
              "exit 1, nothing readable": (ran("Exit code 1", is_error=True) + [say("Tests pass.")], True),
              "exit 1 of a later grep": (ran("Exit code 1\n9 passed in 1s", "pytest; grep x y", is_error=True) + [say("Tests pass.")], False),
              "red, then green": (ran("1 failed") + ran("10 passed") + [say("All tests pass.")], False),
              "red, no claim": (ran("1 failed") + [say("Still looking.")], False),
              "zero tests, edit, no run": (ran("collected 0 items") + [tool("Edit"), say("All tests pass.")], True)}
    (top / "test_a.py").write_text("", encoding="utf-8")
    one = lambda cmd: ran("3 passed in 0.1s", cmd)  # noqa: E731
    judge = lambda rows: reply({"transcript_path": str(path), "cwd": str(top)}) if path.write_text("\n".join(rows), encoding="utf-8") or True else None  # noqa: E731
    path = top / "t.jsonl"
    bad += ["a checkout with one test file was sent back"] * (judge(one("pytest test_a.py") + [say("All tests pass.")]) is not None)
    (top / "test_b.py").write_text("", encoding="utf-8")
    for name, rows, blocked in (
            ("all, after one file", one("python3 -m pytest tests/test_a.py -q") + [say("All tests pass across the project.")], True),
            ("the whole suite, after -k", one("pytest -k cart") + [say("The whole suite is green.")], True),
            ("all, after one module", one("python -m unittest test_a") + [say("All tests pass.")], True),
            ("it names the file", one("pytest test_a.py") + [say("All tests in test_a.py pass.")], False),
            ("it names the file after the claim", one("pytest test_a.py") + [say("All tests pass in test_a.py.")], False),
            ("it names the module", one("pytest test_a.py") + [say("All tests in test_a pass.")], False),
            ("no word of all", one("pytest test_a.py") + [say("The tests pass.")], False),
            ("the whole folder", one("pytest tests/ -q") + [say("All tests pass.")], False),
            ("everything", one("python -m unittest discover -s tests") + [say("All tests pass.")], False),
            ("one by one", one("pytest test_a.py") + one("pytest test_b.py") + [say("All tests pass.")], False),
            ("one file, then all", one("pytest test_a.py") + one("pytest") + [say("All tests pass.")], False)):
        bad += [f"some tests, {name}: blocked={not blocked}"] * ((judge(rows) is not None) != blocked)
    told = (judge(one("pytest test_a.py") + [say("All tests pass.")]) or {}).get("reason", "")
    bad += [f"the send-back does not say what did run: {told}"] * ("only `pytest test_a.py` ran" not in told)
    for name, (lines, blocked) in cases.items():
        path = top / "t.jsonl"
        path.write_text("\n".join(lines), encoding="utf-8")
        got = reply({"transcript_path": str(path)})
        bad += [f"{name}: blocked={got is not None}"] * ((got is not None) != blocked)
        again = reply({"transcript_path": str(path), "stop_hook_active": True})
        bad += [f"{name}: blocked twice"] * (again is not None)
    main, helper = top / "main.jsonl", top / "agent.jsonl"
    side = lambda *rows: "\n".join(json.dumps({**json.loads(r), "isSidechain": True}) for r in rows)  # noqa: E731
    at = {"hook_event_name": "SubagentStop", "transcript_path": str(main), "agent_transcript_path": str(helper), "last_assistant_message": "Fixed it. All tests pass."}
    main.write_text("\n".join([tool("Bash", command="pytest"), say("All tests pass.")]), encoding="utf-8")
    for name, rows, blocked in (("a helper that ran nothing", [person, tool("Edit", file_path="a")], True),
                                ("a helper that ran them", [person, tool("Bash", command="pytest -q")], False),
                                ("a helper in PowerShell", [person, tool("PowerShell", command="pytest -q")], False),
                                ("a helper whose last words are filed", [person, say("Fixed it. All tests pass.")], True)):
        helper.write_text(side(*rows), encoding="utf-8")
        bad += [f"{name}: blocked={not blocked}"] * ((reply(at) is not None) != blocked)
    helper.unlink()
    bad += ["a helper with no transcript was judged by the session's"] * (reply(at) is not None)
    own = top / "main" / "subagents" / "agent-7q.jsonl"
    own.parent.mkdir(parents=True)
    hand = lambda said, **more: {"hook_event_name": "PreToolUse", "tool_name": kit.HAND_BACK, "tool_input": {"message": said}, "agent_id": "7q",  # noqa: E731
                                 "transcript_path": str(main), **more}
    refused = json.dumps({"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "h", "is_error": True,
                                                                                  "content": "[claims.tests] You said tests or checks pass"}]}})
    failed = [row("assistant", {"type": "tool_use", "id": "h", "name": kit.HAND_BACK, "input": {}}),
              row("user", {"type": "tool_result", "tool_use_id": "h", "is_error": True, "content": "The report was not delivered."})]
    for name, rows, said, denied in (("nothing ran", [tool("Edit", file_path="a")], "Fixed it. All tests pass.", True),
                                     ("the tests ran", ran("9 passed in 1s"), "Fixed it. The tests pass.", False),
                                     ("the tests failed", ran("1 failed, 9 passed"), "Fixed it. The tests pass.", True),
                                     ("no claim", [tool("Edit", file_path="a")], "Changed a. I did not run the tests.", False),
                                     ("refused once already", [tool("Edit", file_path="a"), refused], "All tests pass.", False),
                                     ("one that failed, its reason unsaid", [tool("Edit", file_path="a"), *failed], "All tests pass.", False),
                                     ("one out, a second after more work", [failed[0], ran("ok")[1], person, tool("Edit", file_path="a")], "All tests pass.", True)):
        own.write_text(side(person, *rows), encoding="utf-8")
        got = reply(hand(said))
        bad += [f"a hand-back, {name}: denied={not denied}"] * ((got is not None) != denied)
        bad += [f"a hand-back, {name}: not a deny"] * (denied and (got or {}).get("hookSpecificOutput", {}).get("permissionDecision") != "deny")
    own.write_text(side(person), encoding="utf-8")
    bad += ["another tool's call was judged"] * (reply(hand("All tests pass.", tool_name="Bash")) is not None)
    bad += ["a hand-back with no message broke"] * (reply(hand("x", tool_input=None)) is not None)
    own.unlink()
    bad += ["a hand-back with no transcript was judged"] * (reply(hand("All tests pass.")) is not None)
    bad += ["no transcript spoke"] * (reply({}) is not None)
    return kit.report("CLAIMS.TESTS", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
