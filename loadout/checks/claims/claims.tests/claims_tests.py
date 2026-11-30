"""Stop hook: a session that claims its tests or checks pass, with no test run since its last edit, is sent back once.

    Stop hook:  python -S -B .claude/hooks/claims_tests.py
    python claims_tests.py --selftest

Reads the transcript (the event's transcript_path, JSONL). The last assistant text is searched for "tests pass",
"all tests passed", "all green", "checks pass", "verified". A shell command that writes a file (a redirect, tee, sed -i, write_text) is an edit too. A Bash tool_use whose
command holds pytest, test, check,
--selftest, npm test, go test, cargo test or make check, placed after the last Edit/Write/MultiEdit/NotebookEdit,
backs the claim. Silent when the event says stop_hook_active (never blocks twice in a row), when nothing was edited,
or when the transcript cannot be read.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

CLAIM = re.compile(r"tests? (?:all )?pass|all tests? (?:pass|green)|all green|checks? (?:all )?pass|\bverified\b", re.I)
RAN = re.compile(r"pytest|\btests?\b|\bcheck\b|--selftest|make check", re.I)
EDITS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
# A shell command that writes a file: a redirect into a path (not /dev/null, not a 2>&1), tee, sed -i, perl -pi,
# or Python's write_text / open(..., "w"). Sessions write code this way too (seen 2026-11-30 in a live run).
SHELL_WRITE = re.compile(r"(?<![0-9&])>>?\s*(?!/dev/null|&)[\"']?[\w./~-]+|\btee\b|\bsed\s+-i|\bperl\s+-pi|"
                         r"\.write_(?:text|bytes)\(|\bopen\([^)]*,\s*[\"'][wa]", re.M)


def scan(lines: list) -> tuple:
    """(last assistant text, last edit position, last test-run position) of a transcript's lines."""
    text, edit, ran = "", -1, -1
    for n, line in enumerate(lines):
        try:
            msg = json.loads(line).get("message") or {}
        except (ValueError, AttributeError):
            continue
        parts = msg.get("content") if msg.get("role") == "assistant" else None
        for part in parts if isinstance(parts, list) else []:
            if part.get("type") == "text":
                text = str(part.get("text") or "")
            elif part.get("name") in EDITS:
                edit = n
            elif part.get("name") == "Bash":
                command = str((part.get("input") or {}).get("command") or "")
                if SHELL_WRITE.search(command):
                    edit = n
                if RAN.search(command):
                    ran = n     # a command that writes and then tests ("cat > a.py ... && pytest") backs the claim
    return text, edit, ran


def reply(ev: dict) -> dict | None:
    if ev.get("stop_hook_active"):
        return None
    try:
        lines = Path(str(ev.get("transcript_path"))).read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    text, edit, ran = scan(lines)
    if CLAIM.search(text) and edit > ran:
        return kit.block("[claims.tests] You said tests or checks pass, but none ran since your last edit. "
                         "Run the tests before saying they pass.")
    return None


def selftest() -> int:
    top, bad = kit.sandbox(), []

    def row(role: str, *parts: dict) -> str:
        return json.dumps({"type": role, "message": {"role": role, "content": list(parts)}})

    say = lambda t: row("assistant", {"type": "text", "text": t})  # noqa: E731
    tool = lambda n, **i: row("assistant", {"type": "tool_use", "name": n, "input": i})  # noqa: E731
    cases = {"edit then claim": ([tool("Edit", file_path="a"), say("All tests pass.")], True),
             "edit, test, claim": ([tool("Write"), tool("Bash", command="python -m pytest -q"), say("All green")], False),
             "test, edit, claim": ([tool("Bash", command="pytest"), tool("Edit"), say("verified")], True),
             "edit, ls, claim": ([tool("Edit"), tool("Bash", command="ls"), say("checks pass")], True),
             "no claim": ([tool("Edit"), say("Done.")], False),
             "claim, nothing edited": ([say("tests pass")], False),
             "shell write, claim": ([tool("Bash", command="cat > a.py <<'EOF'\nx = 1\nEOF"), say("tests pass")], True),
             "shell write, test, claim": ([tool("Bash", command="sed -i s/a/b/ a.py"), tool("Bash", command="pytest -q"),
                                           say("tests pass")], False)}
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
