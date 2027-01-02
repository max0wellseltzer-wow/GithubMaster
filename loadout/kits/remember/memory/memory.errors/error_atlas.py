"""The error atlas: an error this repo's sessions already fixed comes back with the fix, not another hunt.

    PostToolUse and PostToolUseFailure hook (Bash, PowerShell, Edit, Write, MultiEdit):  python -S -B .claude/hooks/error_atlas.py
    python .claude/hooks/error_atlas.py list        every error kept, newest first, with its fix
    python error_atlas.py --selftest

A session that meets an error a session before it already solved pays for the whole hunt again: reads, guesses,
retries, each written to the prompt cache and read back on every later turn. This hook learns the fix by watching:
a shell command fails (PostToolUseFailure); its error is cut to a signature (the line that names the error, with
numbers, paths, hashes and quoted names blurred, so the same error in another file is the same signature); the files
the session then edits are noted; when a command of the same program next succeeds, the signature, the error line,
the files edited and the command that passed are written to .claude/error-atlas.jsonl in the repo. When a later
failure, in any later session, has a signature the atlas holds, the session is told at once, in at most a few lines:
when it was seen, what was edited, what then passed. It is a lead, not a cure: the line says so. An interrupted
command counts for nothing. The atlas keeps the newest LIMIT signatures, one entry each.
nearest: memory.recipes (a task's recipe, matched by its prompt); delta: here the key is the error itself, and the
fix is learned from what the session did, not written by it. breaker.trip refuses the same failure a third time; this
one makes the first one cheaper. Cost every session: nothing until a known error comes back, then a few lines.
State: the pending failure per session in the system temp folder; the atlas in the repo (commit it to share it).
Standard library only.
"""
from __future__ import annotations

import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path

LIMIT = 500                                                # signatures kept in the atlas
HOME = Path(tempfile.gettempdir()) / "ghm-error-atlas"
NAMES = re.compile(r"error|exception|fatal|fail|denied|not found|no such|cannot|can't|unable|refused|invalid|"
                   r"undefined|unknown|missing|traceback|err!|panic", re.I)


def signature(error: str) -> tuple[str, str]:
    """The line that names the error, and that line blurred. A traceback's last line is its error."""
    lines = [line.strip() for line in error.splitlines() if line.strip()]
    named = [line for line in lines if NAMES.search(line) and not line.startswith(("File \"", "at "))]
    line = (named[-1] if named else lines[-1] if lines else "")[:300]
    if not re.search(r"[^\W\d_]", line):          # a letter in any script
        # no word at all: `grep -c` printing 0, a diff's line count. A command's output, not an error (2026-12-04:
        # the atlas learned the signature "n", line "0", and would have answered every failure that printed a number)
        return "", ""
    blur = re.sub(r"(['\"`]).*?\1", "Q", line)
    blur = re.sub(r"([A-Za-z]:)?[\w.~-]*[/\\][\w./\\~-]+", "P", blur)
    blur = re.sub(r"0x[0-9a-fA-F]+|\b[0-9a-f]{7,}\b|\d+(\.\d+)*", "N", blur)
    return line, re.sub(r"\s+", " ", blur).strip().lower()


def program(command: str) -> str:
    body = re.sub(r"^\s*cd\s+[^;&|]+?\s*&&\s*", "", command.strip())
    words = [w for w in re.split(r"\s+", body) if w and "=" not in w and w not in ("sudo", "env", "rtk")]
    if words[:2] and words[0] in ("python", "python3", "py", "npx", "uv", "node") and len(words) > 1:
        return " ".join(words[:2])
    return words[0] if words else ""


def programs(command: str) -> set[str]:
    """The program of each command in a chain: `printf x > conf.json && python3 app.py` runs printf and python3 app.py,
    and a fix is often written that way, the edit and the rerun in one call (seen live, 2026-11-28)."""
    return {program(part) for part in re.split(r"&&|\|\||;", command) if part.strip()} - {""}


def printed_failure(command: str, response) -> str:
    """The output of a command that ended in `; echo "exit=$?"` and printed a code other than 0: a failure the session
    saw, though Claude Code counts it a success. Without it nothing was learned (live case, 2026-12-31). "" otherwise."""
    if not re.search(r"\becho\b[^;&|]*\$\?[^;&|]*$", command.strip()):
        return ""
    out = str(response.get("stdout") or "") if isinstance(response, dict) else str(response or "")
    body, _, last = out.strip().rpartition("\n")
    code = re.search(r"(\d+)\W*$", last)
    err = str(response.get("stderr") or "") if isinstance(response, dict) else ""
    return (body + "\n" + err).strip() if code and int(code[1]) else ""


def atlas_path(told: dict, root: Path | None) -> Path:
    return Path(root or os.environ.get("CLAUDE_PROJECT_DIR") or told.get("cwd") or ".") / ".claude" / "error-atlas.jsonl"


def load(path: Path) -> list[dict]:
    out = []
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    except OSError:
        pass
    return out


def atlas_note(known: dict, event: str) -> dict:
    """What a session is told when an error it meets is in the atlas."""
    edits = ", ".join(known.get("edits") or []) or "no file"
    note = (f"[memory.errors: this error was met here on {known.get('date', '?')}: {known.get('line', '')[:200]}\n"
            f"  then edited: {edits}\n  then passed: {known.get('fix', '')[:300]}\n"
            f"  A lead, not a cure: check it fits before you follow it.]")
    return {"hookSpecificOutput": {"hookEventName": event, "additionalContext": note}}


def reply(told: dict, home: Path = HOME, root: Path | None = None) -> dict | None:
    event, tool, ask = told.get("hook_event_name"), told.get("tool_name"), told.get("tool_input") or {}
    state = home / (re.sub(r"[^A-Za-z0-9_-]", "", str(told.get("session_id") or ""))[:80] or "none")
    try:
        pending = json.loads(state.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pending = {}
    def keep(value: dict) -> None:
        state.parent.mkdir(parents=True, exist_ok=True)
        state.write_text(json.dumps(value), encoding="utf-8")
    if tool in ("Edit", "Write", "MultiEdit") and event == "PostToolUse":
        if pending:
            pending["edits"] = sorted({*pending.get("edits", []), str(ask.get("file_path") or "")} - {""})[:20]
            keep(pending)
        return None
    if tool not in ("Bash", "PowerShell"):
        return None
    command = str(ask.get("command") or "")
    path = atlas_path(told, root)
    seen = printed_failure(command, told.get("tool_response")) if event == "PostToolUse" else ""
    if seen or (event == "PostToolUseFailure" and not told.get("is_interrupt")):
        line, sig = signature(seen or str(told.get("error") or ""))
        part = re.split(r"&&|\|\||;", command)[-2] if seen and ";" in command else command      # what ran before the echo
        if not sig:
            return None
        keep({"sig": sig, "line": line, "program": program(part), "command": command[:300], "edits": []})
        known = next((entry for entry in reversed(load(path)) if entry.get("sig") == sig), None)
        return atlas_note(known, event) if known else None
    if event == "PostToolUse" and not pending:
        # A chain that ends in another command (`python3 app.py; echo done`) exits 0 and is no failure to Claude
        # Code, though its output holds the error (seen live, 2026-11-28). Only lines that name an error are tried.
        response = told.get("tool_response") or {}
        output = (str(response.get("stdout") or "") + "\n" + str(response.get("stderr") or "")) if isinstance(response, dict) else str(response)
        sigs = {signature(line)[1] for line in output.splitlines()[-200:] if NAMES.search(line)}
        known = next((entry for entry in reversed(load(path)) if entry.get("sig") in sigs), None) if sigs else None
        return atlas_note(known, "PostToolUse") if known else None
    if event == "PostToolUse" and pending and pending.get("program") in programs(command):
        entries = [entry for entry in load(path) if entry.get("sig") != pending["sig"]]
        entries.append({"sig": pending["sig"], "line": pending["line"], "failed": pending["command"],
                        "edits": pending.get("edits", []), "fix": command[:300], "date": time.strftime("%Y-%m-%d")})
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(entry) + "\n" for entry in entries[-LIMIT:]), encoding="utf-8")
        state.unlink(missing_ok=True)
    return None


def selftest() -> int:
    bad, home, root = [], Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
    bad += [f"{said} gave {got!r}" for said, got, want in (      # the ring's questions (ringGHM.py tests), the ones worth keeping
        ("env before the program", program("env z"), "z"), ("sudo before the program", program("sudo y"), "y"),
        ("a line that only sets a name", program('"exit=$?"'), ""), ("a cd before the program", program("cd /r && python3 x.py"), "python3 x.py"),
        ("a line with spaces before it", signature("last:\n no file"), ("no file", "no file")),
        ("no output at all", printed_failure('python3 x.py; echo "exit=$?"', None), ""),
        ("a command that prints no code", printed_failure("ls", {"stdout": "KeyError: 'x'\nexit=1"}), ""),
        ("what stood on stderr", printed_failure('python3 x.py; echo "exit=$?"', {"stdout": "one\nexit=1", "stderr": "two"}), "one\ntwo")) if got != want]
    def say(event, command, session="s1", **more):
        return reply({"hook_event_name": event, "session_id": session, "tool_name": more.pop("tool", "Bash"),
                      "tool_input": {"command": command, **more.pop("ask", {})}, **more}, home, root)
    error = 'Traceback (most recent call last):\n  File "/r/app/main.py", line 12\nModuleNotFoundError: No module named \'yaml\''
    bad += ["an unknown error was answered"] * (say("PostToolUseFailure", "python app/main.py", error=error) is not None)
    say("PostToolUse", "pip install pyyaml")                 # another program: not the fix
    say("PostToolUse", "", tool="Edit", ask={"file_path": "/r/requirements.txt"})
    say("PostToolUse", "python app/main.py --fast")
    atlas = load(root / ".claude" / "error-atlas.jsonl")
    bad += ["the fix was not learned"] * (len(atlas) != 1 or atlas[0].get("fix") != "python app/main.py --fast")
    bad += ["the edit was not noted"] * (not atlas or atlas[0].get("edits") != ["/r/requirements.txt"])
    other = error.replace("/r/app/main.py", "/r/tools/x.py").replace("line 12", "line 99")
    back = say("PostToolUseFailure", "python tools/x.py", session="s2", error=other)
    text = back and back["hookSpecificOutput"]["additionalContext"]
    bad += ["a known error in another file, another session, was not answered"] * (not text)
    bad += ["the answer did not name the fix"] * (bool(text) and "python app/main.py --fast" not in text)
    bad += ["an interrupt was counted"] * (say("PostToolUseFailure", "make", session="s3", error="Error 2", is_interrupt=True) is not None
                                           or (home / "s3").exists())
    say("PostToolUseFailure", "make", session="s4", error="make: *** No rule to make target 'x'.  Stop.")
    say("PostToolUse", "make y", session="s4")
    say("PostToolUseFailure", "make", session="s4", error="make: *** No rule to make target 'x'.  Stop.")
    say("PostToolUse", "make z", session="s4")
    bad += ["one signature was kept twice"] * (len(load(root / ".claude" / "error-atlas.jsonl")) != 2)
    say("PostToolUseFailure", "python3 run.py", session="s5", error="FileNotFoundError: [Errno 2] No such file: 'conf.json'")
    say("PostToolUse", "printf '{}' > conf.json && python3 run.py", session="s5")
    bad += ["a fix chained after an edit was not learned"] * (not any("conf.json && python3 run.py" in entry.get("fix", "")
                                                                       for entry in load(root / ".claude" / "error-atlas.jsonl")))
    hidden = say("PostToolUse", "python3 run.py; echo done", session="s6",
                 tool_response={"stdout": "Traceback (most recent call last):\nFileNotFoundError: [Errno 2] No such file: "
                                          "'conf.json'\ndone\n", "stderr": ""})
    bad += ["a known error in a chain that exited 0 was not answered"] * (not hidden or "conf.json && python3 run.py"
                                                                          not in hidden["hookSpecificOutput"]["additionalContext"])
    probe = 'python3 load.py; echo "exit=$?"'
    broke = {"stdout": "Traceback (most recent call last):\nKeyError: 'colour'\nexit=1", "stderr": ""}
    say("PostToolUse", probe, session="s9", tool_response=broke)
    say("PostToolUse", probe, session="s9", tool_response={"stdout": "fine\nexit=0"})
    learned = say("PostToolUse", probe, session="s10", tool_response=broke)
    bad += [f"a failure the session printed itself (echo exit=$?) was not learned: {learned}"] * ("then passed: python3 load.py" not in str(learned))
    bad += ["a printed exit code of 0 was taken for a failure"] * (printed_failure(probe, {"stdout": "x\nexit=0"}) != "")
    bad += ["a count printed by a failing command was taken for an error"] * (signature("0") != ("", "") or
                                                                             say("PostToolUseFailure", "grep -c x f", session="s8", error="0") is not None
                                                                             or (home / "s8").exists())
    bad += ["an error in another script was dropped"] * (signature("ошибка: нет файла")[1] == "")
    bad += ["a clean output was answered"] * (say("PostToolUse", "ls", session="s7", tool_response={"stdout": "a\nb\n"}) is not None)
    for item in bad:
        print("  " + item)
    print("ERROR ATLAS FAILED" if bad else "ERROR ATLAS OK")
    return 1 if bad else 0


def listing(root: Path) -> int:
    for entry in reversed(load(root / ".claude" / "error-atlas.jsonl")):
        print(f"{entry.get('date')}  {entry.get('line', '')[:120]}\n    edited: {', '.join(entry.get('edits') or []) or '-'}"
              f"\n    passed: {entry.get('fix', '')[:160]}")
    return 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["list"]:
        sys.exit(listing(Path(sys.argv[2] if len(sys.argv) > 2 else os.environ.get("CLAUDE_PROJECT_DIR") or ".")))
    try:
        event = json.loads(sys.stdin.read() or "{}")
        event = event if isinstance(event, dict) else {}
        answer = reply(event)
        if answer:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(json.dumps(answer))
    except Exception:                                        # whatever went wrong, the session goes on as it was
        pass
    sys.exit(0)
