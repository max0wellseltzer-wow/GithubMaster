"""A shell command that failed the same way three times running is refused until something changes.

    PreToolUse, PostToolUse and PostToolUseFailure hook:  python -S -B .claude/hooks/breaker_trip.py
    python breaker_trip.py --selftest

The circuit breaker of distributed systems (Nygard, "Release It!"): a caller that keeps calling a service that keeps
failing is cut off, so the failure costs nothing more, and is let through once in a while to see whether the service
is back. Here the caller is a session and the service is a shell command. A retry of a command that just failed, with
no file edited in between, fails again, and every retry is a turn: the output is written to the prompt cache and read
back on all later turns.

    closed      the command runs. Each failure with the same error as the last one counts; another error starts at 1
    open        after TRIP failures running the next identical command is refused, with the count and the two ways out
    half-open   the refusal lets one more through, for what changed outside the session (a server came up, the owner
                fixed something). If that fails too the circuit is open again
    reset       the command succeeds, or any file is edited by the session: an edit is the change a retry waits for

"The same error" ignores digits, so a time, a port or a process id in the message does not make it a new one. Counted
per session and per agent; a subagent's failures never open the lead's circuit. An interrupted command is not a
failure. TRIP is 3: the session that wrote this file chose it and Max kept it ("Yes", 2026-11-27). GHM_BREAKER_AFTER in
the session's environment (the installer's `--after N` writes it in the workspace's settings) sets another. Not
caught: the same command retried with a space of difference is the same command, but one with a flag added is a new
one, and so is the same failure reached by another command.
Seen live on 2026-11-24 (one haiku session, Claude Code on Linux): a command exiting 7 ran three times and the fourth
was refused. On a Claude Code without the PostToolUseFailure event nothing is counted from events, so when
a PreToolUse finds no count for the command it reads transcript_path instead, back to the person's last message: the
same command failing with the same error TRIP times running, with no edit since, is refused the same way. The
transcript is only read when the state holds nothing for the command, so half-open and reset work as above. Not read
for a subagent (its transcript is not the lead's).
When the owner's last message gives a number ("run it five times"), that many tries pass first.
State: one small JSON per session in the system temp folder; nothing is written in the repo. Standard library only.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

TRIP = 3
COUNTED = ("two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")
HOME = Path(tempfile.gettempdir()) / "ghm-breaker"
SHELLS, EDITS = ("Bash", "PowerShell"), ("Edit", "Write", "MultiEdit", "NotebookEdit")
OWNER = os.environ.get("GHM_OWNER") or "the owner"


def blur(error: str) -> str:
    """A fingerprint of an error without what differs from run to run (times, ports, ids, addresses, hashes, temp names)."""
    return hashlib.sha256(re.sub(r"/tmp/[\w.-]+|\b(?=[a-f]*[0-9])[0-9a-f]{6,}\b(?:-[0-9a-f]{4}){0,3}(?:-[0-9a-f]{12})?|0x[0-9a-f]+|\d+", "#", error.lower()).encode("utf-8", "replace")).hexdigest()[:16]


def seen(path: str, command: str) -> tuple[int, str]:
    """Failures of this command in a row with one error, in the transcript since the person last spoke: (count, error)."""
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 3_000_000))
            lines = f.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return 0, ""
    ran, n, error = {}, 0, ""
    for line in lines:
        try:
            rec = json.loads(line)
            body = (rec.get("message") or {}).get("content")
        except (ValueError, AttributeError):
            continue
        if rec.get("type") not in ("user", "assistant") or not isinstance(rec.get("message"), dict):
            continue
        typed = rec["type"] == "user" and not rec.get("isMeta") and (rec.get("origin") or {}).get("kind") != "task-notification" \
            and (isinstance(body, str) or not any(isinstance(b, dict) and b.get("type") == "tool_result" for b in body or []))
        if typed and not str(body if isinstance(body, str) else "").lstrip().startswith(("[SYSTEM NOTIFICATION", "<task-notification")):
            ran, n, error = {}, 0, ""                        # the person spoke: a fresh start
            continue
        for b in body if isinstance(body, list) else []:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "tool_use":
                if b.get("name") in EDITS:
                    n, error = 0, ""
                ran[b.get("id")] = " ".join(str((b.get("input") or {}).get("command") or "").split())
            elif b.get("type") == "tool_result" and ran.get(b.get("tool_use_id")) == command:
                text = b.get("content")
                if isinstance(text, list):
                    text = " ".join(str(c.get("text", "")) for c in text if isinstance(c, dict))
                if not b.get("is_error"):
                    n, error = 0, ""
                else:
                    now = blur(str(text or ""))
                    n, error = (n + 1 if now == error else 1), now
    return n, error


def ordered(path: str) -> int:
    """How many tries the owner's last message asked for, when it gives a number ("run it five times"); else 0."""
    try:
        rows = [row for row in map(json.loads, Path(path).read_text(encoding="utf-8").splitlines()) if isinstance(row, dict) and row.get("type") == "user"]
        words = [row["message"]["content"] for row in rows if isinstance((row.get("message") or {}).get("content"), str)]
    except (OSError, ValueError):
        return 0
    found = re.search(r"\b(\d{1,2}|" + "|".join(COUNTED) + r")\s+(?:more\s+)?(?:times|tries|attempts)\b", words[-1], re.I) if words else None
    return 0 if not found else int(found[1]) if found[1].isdigit() else COUNTED.index(found[1].lower()) + 2


def reply(told: dict, after: int = TRIP, home: Path = HOME) -> dict | None:
    event, tool = told.get("hook_event_name"), told.get("tool_name")
    state = home / (re.sub(r"[^A-Za-z0-9_-]", "", str(told.get("session_id") or ""))[:80] or "none")
    if event == "PostToolUse" and tool in EDITS:
        state.unlink(missing_ok=True)                        # something changed: every circuit closes
        return None
    line = str((told.get("tool_input") or {}).get("command") or "")
    went = re.match(r"\s*cd\s+(\S+)\s*&&", line)             # the same words in another folder are another command
    where = went.group(1).rstrip("/") if went else ""
    command = " ".join(re.sub(r"^\s*cd\s+\S+\s*&&\s*|\s2>&1|[\s;]+$", " ", line).split())
    if tool not in SHELLS or not command:
        return None
    try:
        fails = json.loads(state.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        fails = {}
    key = f"{told.get('agent_id') or ''}|{command}"
    was, answer = fails.get(key) or {}, None
    if where and was.get("where") and was["where"] != where:
        was = {}
    if event == "PreToolUse" and not was and not told.get("agent_id") and told.get("transcript_path"):
        n, error = seen(str(told["transcript_path"]), command)      # no event has counted anything: read what happened
        if n:
            was = fails[key] = {"n": n, "error": error}
    if event == "PostToolUseFailure" and not told.get("is_interrupt"):
        error = blur(str(told.get("error") or ""))
        fails[key] = {"n": was.get("n", 0) + 1 if was.get("error") == error else 1, "error": error}
        fails[key].update({"where": where or was.get("where")} if where or was.get("where") else {})
    elif event == "PostToolUse" and was:
        fails.pop(key, None)
    elif event == "PreToolUse" and was.get("n", 0) >= max(after, ordered(str(told.get("transcript_path") or ""))):
        fails[key] = {**was, "n": after - 1}                 # half-open: sent again, it runs once more
        answer = {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason":
                  f"REFUSED by breaker.trip: this exact command failed {was['n']} times running with the same error, and no "
                  f"file was edited in between. Another try fails the same way. Change what makes it fail (a file, or the "
                  f"command), or tell {OWNER} what blocks you. If something outside this session changed, send the same "
                  f"command again: it runs once more."}}
    else:
        return None
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text(json.dumps(fails), encoding="utf-8")
    return answer


def _dict(event):
    return event if isinstance(event, dict) else {}


def selftest() -> int:
    bad, home = [], Path(tempfile.mkdtemp())
    for words, want in (("run make five times, one at a time", 5), ("run it 4 more times", 4), ("run it until it works", 0), ("", 0)):
        (home / "said.jsonl").write_text(json.dumps({"type": "user", "message": {"role": "user", "content": words}}) + "\n", encoding="utf-8")
        bad += [f"{words!r} read as {ordered(str(home / 'said.jsonl'))} tries"] * (ordered(str(home / "said.jsonl")) != want)
    def say(event, command="pytest -q", tool="Bash", session="s1", **more):
        return reply({"hook_event_name": event, "session_id": session, "tool_name": tool,
                      "tool_input": {"command": command}, **more}, TRIP, home)
    fail = lambda error="1 failed in 0.52s", **more: say("PostToolUseFailure", error=error, **more)      # noqa: E731
    refused = lambda got: bool(got) and got["hookSpecificOutput"]["permissionDecision"] == "deny"          # noqa: E731
    fail(), fail()
    bad += ["a command that failed twice was refused"] * (say("PreToolUse") is not None)
    fail("1 failed in 0.71s")                                # the third time, the same error but for its digits
    third = say("PreToolUse", "pytest   -q")                 # and spaced differently: still the same command
    bad += ["a command that failed three times the same way ran a fourth time"] * (not refused(third))
    reason = third["hookSpecificOutput"]["permissionDecisionReason"] if third else ""
    bad += ["the refusal does not give the count and both ways out"] * (
        "3 times" not in reason or "send the same command again" not in reason or "Change what makes it fail" not in reason)
    bad += ["after a refusal the command could not be tried once more (half-open)"] * (say("PreToolUse") is not None)
    fail()
    bad += ["a half-open try that failed did not open the circuit again"] * (not refused(say("PreToolUse")))
    fail(session="n"), fail(session="n"), fail(session="n")
    bad += ["a trailing ;, 2>&1 or cd prefix made a new command"] * (not refused(say("PreToolUse", "cd /a && pytest -q 2>&1;", session="n")))
    tries = []
    for repo in "abcde":                                     # one command in each of several repos, failing the same way
        tries.append(say("PreToolUse", f"cd /{repo} && npm test", session="r"))
        fail("Missing script: test", command=f"cd /{repo} && npm test", session="r")
    bad += ["a command was refused for its failures in other folders"] * any(tries)
    bad += ["another command was refused"] * (say("PreToolUse", "pytest -q tests/a.py") is not None)
    bad += ["a subagent was refused for the lead's failures"] * (say("PreToolUse", agent_id="sub1") is not None)
    bad += ["another session was refused"] * (say("PreToolUse", session="s2") is not None)
    fail(), fail(), fail()
    say("PostToolUse", "x", tool="Edit")
    bad += ["an edit did not close the circuit"] * (say("PreToolUse") is not None)
    fail(), fail(), say("PostToolUse"), fail()
    bad += ["a success did not start the count again"] * (say("PreToolUse") is not None)
    say("PostToolUse", "x", tool="Write")
    fail("ModuleNotFoundError: a"), fail("ModuleNotFoundError: a"), fail("SyntaxError: b")
    bad += ["three failures with two different errors opened the circuit"] * (say("PreToolUse") is not None)
    say("PostToolUse", "x", tool="Write")
    fail("E /tmp/tmpab1x/f at 9f8e7d6c id 1b9d6bcd-bbfd-4b2d-9b5d-ab8dfbbd4bed"), fail("E /tmp/tmpq_zz/f at a1b2c3dd id 7c9e6679-7425-40de-944b-e07fc1f90ae7")
    fail("E /tmp/tmpk9/f at 0a1b2c3d id 550e8400-e29b-41d4-a716-446655440000")
    bad += ["a new temp name, hash or UUID made a new error"] * (not refused(say("PreToolUse")))
    say("PostToolUse", "x", tool="Write")
    fail(), fail(), fail(is_interrupt=True)
    bad += ["an interrupted command was counted as a failure"] * (say("PreToolUse") is not None)
    say("PostToolUse", "x", tool="Write")
    fail(), fail()
    bad += ["a limit of 2 did not refuse after two"] * (not refused(reply(
        {"hook_event_name": "PreToolUse", "session_id": "s1", "tool_name": "Bash", "tool_input": {"command": "pytest -q"}}, 2, home)))
    log = Path(tempfile.mkdtemp()) / "t.jsonl"
    use = lambda i, c: {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": i, "name": "Bash", "input": {"command": c}}]}}   # noqa: E731
    res = lambda i, t, bad=True: {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": i, "is_error": bad, "content": t}]}}   # noqa: E731
    base = [{"type": "user", "message": {"content": "fix it"}}] + [r for i in "123" for r in (use(i, "make  x"), res(i, f"E boom {i}"))]
    def ask(rows, session, command="make x", **more):
        log.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        return say("PreToolUse", command, session=session, transcript_path=str(log), **more)
    bad += ["three failures in the transcript alone did not refuse"] * (not refused(ask(base, "t1")))
    bad += ["the transcript refusal gave no half-open try"] * (ask(base, "t1") is not None)
    bad += ["two failures in the transcript refused"] * (ask(base[:-2], "t2") is not None)
    bad += ["an edit in the transcript did not reset"] * (ask(base[:5] + [{"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": "e", "name": "Edit", "input": {}}]}}] + base[5:], "t3") is not None)
    bad += ["the person speaking did not reset"] * (ask(base + [{"type": "user", "message": {"content": "again"}}], "t4") is not None)
    bad += ["a task notification reset as if the person spoke"] * (ask(base + [{"type": "user", "isMeta": True, "origin": {
        "kind": "task-notification"}, "message": {"content": "[SYSTEM NOTIFICATION - NOT USER INPUT] job done"}}], "t4b") is None)
    bad += ["a success in the transcript did not reset"] * (ask(base + [use("9", "make x"), res("9", "ok", False)], "t5") is not None)
    bad += ["the transcript was read for a subagent"] * (ask(base, "t6", agent_id="sub") is not None)
    bad += ["a tool that is not a shell was answered"] * (say("PreToolUse", tool="Read") is not None)
    for _ in range(3):
        fail(tool="Monitor", session="m")
    bad += ["a tool that is not a shell, but takes a command, was counted and refused"] * (
        say("PreToolUse", tool="Monitor", session="m") is not None)
    spoke = {"type": "user", "message": {"content": [{"type": "text", "text": "again"}]}}
    bad += ["the person speaking in a message of parts did not reset"] * (ask(base + [spoke], "t7") is not None)
    mixed = [base[0]] + [r for i, word in zip("123", ("boom", "boom", "bang")) for r in (use(i, "make x"), res(i, f"E {word}"))]
    bad += ["different errors in the transcript were counted as one"] * (ask(mixed, "t8") is not None)
    for item in bad:
        print("  " + item)
    print("BREAKER TRIP FAILED" if bad else "BREAKER TRIP OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    try:
        limit = os.environ.get("GHM_BREAKER_AFTER") or ""
        answer = reply(json.loads(sys.stdin.read() or "{}"), int(limit) if limit.isdigit() and int(limit) else TRIP)
        if answer:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(json.dumps(answer))
    except Exception:                                        # whatever went wrong, the command is not refused for it
        pass
    sys.exit(0)
