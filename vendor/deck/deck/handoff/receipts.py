"""Claim receipts: an answer that says the tests pass must have a test run behind it, after the last edit.

From Max's SLOPOG archive (LEX-C v1 and LEX-H v1 name these; "the checker, not the writer, should record compliance"):
- ransaid: the answer says tests pass, and this session ran no test command.
- lapsedpass: the last test run came before the last edit, so it does not cover the code as it is now.
- nullgreen: the last test run collected or ran zero tests ("Ran 0 tests", "no tests ran", "collected 0 items").
- tallymiss: the last run printed failures or errors ("0 failed, 2 errors" is not green).

At Stop, Deck reads this session's transcript (code, no tokens) and, when the answer claims a pass that the record
does not back, sends the session back once with the reason. It matches words, not meaning: a claim worded some other
way passes, and a receipt shows a run was logged, not that it proves the claim. Off: "claim_check": false in
DECK_HOME/config.json.
"""
import json
import re

EDITS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
SHELLS = ("Bash", "PowerShell")
TEST_CMD = re.compile(r"\b(pytest|py\.test|unittest|nose2|tox|nox|jest|vitest|mocha|ava|go\s+test|cargo\s+test|"
                      r"dotnet\s+test|mvn\s+(?:-\S+\s+)*test|gradlew?\s+test|ctest|phpunit|rspec|"
                      r"(?:npm|pnpm|yarn|bun)\s+(?:run\s+)?test|make\s+(?:test|check)|test_\w+\.py|checkup\w*\.py)\b", re.I)
CLAIM = re.compile(r"\b(?:all\s+)?(?:the\s+)?(?:\d[\d,]*\s+)?(?:unit\s+)?tests?\s+(?:now\s+|all\s+|still\s+)?"
                   r"(?:pass(?:es|ed)?|are\s+(?:passing|green)|(?:is|are)\s+green|went\s+green|succeed(?:ed)?)\b"
                   r"|\b(?:suite|ci|build)\s+(?:is\s+|now\s+)?(?:passing|green|passes)\b"
                   r"|\ball\s+green\b|\b\d[\d,]*\s+passed\b", re.I)
NEGATED = re.compile(r"\b(?:not|n't|never|no|unless|if|until|whether|before|once|should|would|will|to\s+make)\b"
                     r"[^.\n]{0,40}$", re.I)
ZERO = re.compile(r"\bRan 0 tests?\b|\bno tests ran\b|\bcollected 0 items\b|\b0 tests? (?:run|ran|executed)\b|"
                  r"\bno tests? (?:found|to run|were found|collected)\b|\bTests?:\s+0 total\b|\brunning 0 tests\b", re.I)
BAD = re.compile(r"(?i:(?<![\"'`])\b[1-9]\d* (?:failed|errors?|failures?)\b|\b(?:failures|errors)=[1-9]|\bERROR collecting\b)"
                 r"|^FAILED\b|\bFAILED \(", re.M)  # a quoted count ("2 errors" in a README line) is prose


def _text_of(part: dict, row: dict) -> str:
    tr = row.get("toolUseResult")
    if isinstance(tr, dict) and ("stdout" in tr or "stderr" in tr):
        return f"{tr.get('stdout') or ''}\n{tr.get('stderr') or ''}"
    c = part.get("content")
    return c if isinstance(c, str) else "\n".join(x.get("text", "") for x in c or [] if isinstance(x, dict))


def events(path: str, limit: int = 8 << 20) -> list:
    """[(kind, detail, output)] in order: ('edit', file, ''), ('test', command, output). From the last `limit` bytes."""
    import os
    try:
        with open(path, "rb") as f:
            f.seek(max(os.path.getsize(path) - limit, 0))
            raw = f.read().decode("utf-8", "replace")
    except OSError:
        return []
    out, uses = [], {}
    for ln in raw.splitlines():
        try:
            row = json.loads(ln)
        except ValueError:
            continue
        msg = row.get("message") if isinstance(row, dict) else None
        if not isinstance(msg, dict) or not isinstance(msg.get("content"), list):
            continue
        for part in msg["content"]:
            if not isinstance(part, dict):
                continue
            if part.get("type") == "tool_use":
                name, inp = str(part.get("name") or ""), part.get("input") if isinstance(part.get("input"), dict) else {}
                if name in EDITS:
                    out.append(("edit", str(inp.get("file_path") or inp.get("notebook_path") or ""), ""))
                elif name in SHELLS and TEST_CMD.search(str(inp.get("command") or "")):
                    uses[part.get("id")] = len(out)
                    out.append(("test", str(inp.get("command") or ""), ""))
            elif part.get("type") == "tool_result" and part.get("tool_use_id") in uses:
                i = uses.pop(part["tool_use_id"])
                out[i] = ("test", out[i][1], _text_of(part, row))
    return out


def claims(answer: str) -> list:
    """The pass claims in an answer, outside code, and not negated or conditional just before ("not yet passing")."""
    text = re.sub(r"```.*?```|`[^`\n]*`", " ", answer or "", flags=re.S)
    got = []
    for m in CLAIM.finditer(text):
        before = text[max(0, m.start() - 60):m.start()]
        before = re.split(r"[.!?\n]", before)[-1]
        if NEGATED.search(before):
            continue
        got.append(m.group(0).strip())
    return got


def verdict(output: str) -> str:
    """'' when a test run's output looks like a real pass; else why not."""
    if ZERO.search(output or ""):
        return "zero tests ran (nullgreen)"
    m = BAD.search(output or "")
    if m:
        return f"it printed {m.group(0)!r} (tallymiss)"
    return ""


def check(answer: str, transcript: str) -> str:
    """The Stop hook's reason to go on, or '' when every pass claim has a receipt (or nothing is claimed)."""
    said = claims(answer)
    if not said or not transcript:
        return ""
    ev = events(transcript)
    tests = [i for i, e in enumerate(ev) if e[0] == "test"]
    edits = [i for i, e in enumerate(ev) if e[0] == "edit"]
    head = f'Your answer says "{said[0]}", but '
    tail = (" Run the tests now and report what they print, or say plainly that they were not run "
            "(Deck checks the session's own record; a claim needs a run behind it).")
    if not tests:
        return head + "this session ran no test command (ransaid)." + tail
    last = tests[-1]
    if edits and edits[-1] > last:
        return (head + f"{ev[edits[-1]][1] or 'a file'} was edited after the last test run "
                f"(`{ev[last][1][:80]}`), so that pass does not cover the code as it is now (lapsedpass)." + tail)
    why = verdict(ev[last][2])
    if why:
        return head + f"the last test run (`{ev[last][1][:80]}`) does not show a pass: {why}." + tail
    return ""


def warn_now(tool: str, inp, resp) -> str:
    """PostToolUse, at once: a test command whose output is not a pass (zero tests, failures, errors) gets one line,
    so the session does not read a quiet exit as green (nullgreen, tallymiss, exitgloss)."""
    if tool not in SHELLS or not isinstance(inp, dict) or not TEST_CMD.search(str(inp.get("command") or "")):
        return ""
    if isinstance(resp, dict):
        out = f"{resp.get('stdout') or ''}\n{resp.get('stderr') or ''}"
    else:
        out = resp if isinstance(resp, str) else ""
    why = verdict(out)
    return f"deck: this test run is not a pass: {why}. Do not report it as passing." if why else ""
