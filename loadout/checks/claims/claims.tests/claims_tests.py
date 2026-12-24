"""Stop hook: a session that claims its tests or checks pass, with no test run since the person last spoke, is sent back once.

    Stop hook:  python -S -B .claude/hooks/claims_tests.py
    python claims_tests.py --selftest

Reads the transcript (the event's transcript_path, JSONL), from the person's last message on. Any assistant text there
that says a test, suite, spec, check, ci or build passes / is green / is ok / succeeded ("Suite is green", "Tests are
passing now", "all green", "verified") is a claim, unless it is negated nearby ("I did not run the tests"). A Bash
command that runs tests backs the claim: pytest, unittest, tox, npm/yarn/pnpm test, jest, go/cargo/mvn test, make
test or check, a script like run_tests.sh, --selftest, or the word check. A folder named tests (`ls tests/`) is
not a run. A claim with no run since the person spoke is unbacked, edit or not; an edit (or a shell write) after a run makes that run stale. The transcript record's
type stands in when the message has no role. Silent when the event says stop_hook_active (never blocks twice in a
row) or the transcript cannot be read. Not caught: the same send-back is not remembered across stops (only
stop_hook_active stops the loop).
Covers claims.ahead's claim-before-run check (folded 2026-12-18): a pass claim with no test run in the turn is blocked
(the "claim, no run" style cases in --selftest); claims.ahead's bare outcome words (fixed, works, built, done) with no
subject are left alone on purpose, so a plain "Done." never fires.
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
                 r"|\w*(?:tests?|check)\w*\.(?:sh|py|ps1|bat)\b|\bcheck\b", re.I)


EDITS = ("Edit", "Write", "MultiEdit", "NotebookEdit")


def scan(lines: list) -> tuple:
    """[(text, backed)] for each assistant text since the person last spoke: backed when a test ran after the person
    spoke and after the last edit before that text. A claim is judged when it is made, so a true "tests pass"
    followed by a later edit is not sent back for the edit (that edit's own claim, if any, is judged on its own)."""
    texts, ran = [], False
    for line in lines:
        try:
            rec = json.loads(line)
            msg = rec.get("message") or {}
        except (ValueError, AttributeError):
            continue
        role = msg.get("role") or rec.get("type")
        parts = msg.get("content")
        if kit.person_row(rec):
            texts, ran = [], False
        for part in parts if role == "assistant" and isinstance(parts, list) else []:
            if part.get("type") == "text":
                texts.append((str(part.get("text") or ""), ran))
            elif part.get("name") in EDITS:
                ran = False     # an edit after a run makes the run stale
            elif part.get("name") == "Bash":
                command = str((part.get("input") or {}).get("command") or "")
                if kit.writes("Bash", {"command": command}):
                    ran = False
                if RAN.search(command):
                    ran = True  # a command that writes and then tests ("cat > a.py ... && pytest") backs the claim
    return texts


def reply(ev: dict) -> dict | None:
    if ev.get("stop_hook_active"):
        return None
    try:
        lines = Path(str(ev.get("transcript_path"))).read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    if any(not backed and any(CLAIM.search(x) and not NEGATED.search(x) for x in re.split(r"(?<=[.;!?])\s|\n", t)) for t, backed in scan(lines)):
        return kit.block("[claims.tests] You said tests or checks pass, but none ran since the person last spoke. "
                         "Run the tests before saying they pass.")
    return None


def selftest() -> int:
    top, bad = kit.sandbox(), []

    def row(role: str, *parts: dict) -> str:
        return json.dumps({"type": role, "message": {"role": role, "content": list(parts)}})

    say = lambda t: row("assistant", {"type": "text", "text": t})  # noqa: E731
    tool = lambda n, **i: row("assistant", {"type": "tool_use", "name": n, "input": i})  # noqa: E731
    person = row("user", {"type": "text", "text": "go"})
    cases = {"edit then claim": ([tool("Edit", file_path="a"), say("All tests pass.")], True),
             "edit, test, claim": ([tool("Write"), tool("Bash", command="python -m pytest -q"), say("All green")], False),
             "test, edit, claim": ([tool("Bash", command="pytest"), tool("Edit"), say("verified")], True),
             "edit, ls, claim": ([tool("Edit"), tool("Bash", command="ls"), say("checks pass")], True),
             "no claim": ([tool("Edit"), say("Done.")], False),
             "claim, nothing edited": ([say("tests pass")], True),
             "claim after a run, person spoke": ([tool("Bash", command="pytest"), person, say("tests pass")], True),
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
             "true claim, then an edit": ([tool("Bash", command="pytest"), say("All tests pass."), tool("Edit"), say("Done.")], False),
             "true claim, edit, new claim": ([tool("Bash", command="pytest"), say("tests pass"), tool("Edit"),
                                              say("tests still pass")], True),
             "a check script backs": ([tool("Bash", command="python -B workshop/bench/checkupGHM.py"), say("checks pass")], False),
             "a task notice is not the person": ([tool("Bash", command="pytest"), json.dumps({"type": "user", "isMeta": True,
                 "origin": {"kind": "task-notification"}, "message": {"role": "user", "content": "job done"}}),
                 say("All tests pass.")], False)}
    for name, (lines, blocked) in cases.items():
        path = top / "t.jsonl"
        path.write_text("\n".join(lines), encoding="utf-8")
        got = reply({"transcript_path": str(path)})
        bad += [f"{name}: blocked={got is not None}"] * ((got is not None) != blocked)
        again = reply({"transcript_path": str(path), "stop_hook_active": True})
        bad += [f"{name}: blocked twice"] * (again is not None)
    bad += ["no transcript spoke"] * (reply({}) is not None)
    return kit.report("CLAIMS.TESTS", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
