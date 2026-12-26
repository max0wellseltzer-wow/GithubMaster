"""Dead reckoning: a command that says what it expects, and gets it, reaches the session as "as predicted".

    PostToolUse hook for Bash and PowerShell, and SessionStart:  python -S -B .claude/hooks/trim_predict.py
    python trim_predict.py --selftest

A navigator with no landmark writes down where the ship should be, and only a sighting that disagrees is news. Most
of what a session runs it already knows the answer to: the build passes, the file holds the line just written, the
branch is the one it made. It reads the whole output anyway, and pays for it on every later turn. Here the session
writes the answer it expects at the end of the command: `pytest -q # expect: 42 passed` or, for several,
`git status # expect: On branch main;; nothing to commit`. When the command exits 0 (PostToolUse sees no other) and
a line of its output says every expected piece (letter case aside; as whole words and numbers, so `42 passed` is not
met by `142 passed`, and not turned round by a word beside it: `0 passed`, `NOT OK`, `success: false`), and no line
names an error or a failure that the pieces do not, the session gets one line: as predicted, the lines that said so,
and how many lines were not shown. A miss passes whole, so a
surprise is never lost; ` # all` at the end always passes whole. At SessionStart (startup, clear, compact) the
session is told the convention in one line (RULE), since a session that never writes `# expect:` saves nothing.
nearest: trim.quiet (a passing check cut to one line, by a fixed list of checks); delta: here the session decides,
for any command, what would be no news. Cost every session: RULE at start (about 60 tokens); then fewer.
Standard library only; no state.
"""
from __future__ import annotations

import json
import re
import sys

MIN = 300                                                  # bytes: under this an output is cheaper than the line
MARK = re.compile(r"#\s*expect:\s*(.+?)\s*$", re.S)
FAILS = re.compile(r"\b(error|errors|fail|failed|failure|failures|traceback|exception|fatal|panic)\b", re.I)
TURNS = {"0", "no", "not", "never", "without", "zero", "cannot", "can't", "isn't", "wasn't", "aren't", "weren't", "didn't"}
EMPTY = {"0", "no", "false", "none", "null", "never"}
RULE = ("[trim.predict: when you know what a command should print, end it with `# expect: <text>` (several: "
        "`;;` between them). If it exits 0 and prints them all with no error, you get one line, not the output; a miss "
        "comes whole.]")


def says(line: str, piece: str) -> bool | None:
    """True: the line holds the piece as whole words and numbers. False: it does, and turns it round. None: it does not hold it."""
    wordy, digit, met, at = lambda c: c == "_" or c.isalnum(), lambda c: c in "0123456789" and c != "", None, line.find(piece)
    while at >= 0:
        left, right = line[:at], line[at + len(piece):]
        if not (left and wordy(left[-1]) and wordy(piece[0]) or right and wordy(right[0]) and wordy(piece[-1])
                or digit(piece[0]) and left[-1:] in (".", ",") and digit(left[-2:-1])
                or digit(piece[-1]) and right[:1] in (".", ",") and digit(right[1:2])):
            clause = left[max(left.rfind(c) for c in ",;:.|(") + 1:]
            after = right.lstrip("\"' ")
            value = after[1:].split()[:1] if after[:1] in (":", "=") else []
            if TURNS.intersection(clause.split()[-3:]) or EMPTY.intersection(v.strip("\"',;.}") for v in value):
                return False
            met = True
        at = line.find(piece, at + 1)
    return met


def reply(told: dict) -> dict | str | None:
    event = told.get("hook_event_name")
    if event == "SessionStart":
        return RULE
    out, command = told.get("tool_response"), str((told.get("tool_input") or {}).get("command") or "")
    if (event != "PostToolUse" or told.get("tool_name") not in ("Bash", "PowerShell") or not isinstance(out, dict)
            or not isinstance(out.get("stdout"), str) or out.get("interrupted") or out.get("isImage")):
        return None
    found = MARK.search(command.splitlines()[-1] if command.strip() else "")
    if not found or command.rstrip().endswith("# all"):
        return None
    pieces = [piece.strip().strip("`'\"").lower() for piece in found.group(1).split(";;") if piece.strip()]
    text = out["stdout"] + "\n" + str(out.get("stderr") or "")
    size = len(text.encode("utf-8", "replace"))
    pieces = [piece for piece in pieces if piece]
    if not pieces or size < MIN:
        return None
    lines, met = text.splitlines(), []
    for piece in pieces:
        answers = [says(line.lower(), piece) for line in lines]
        if False in answers or True not in answers:
            return None
        line = lines[len(answers) - 1 - answers[::-1].index(True)].strip()[:160]      # the last one: a tally stands at the end
        met += [line] * (line not in met)
    for line in lines:
        if FAILS.search(line) and not any(says(line.lower(), piece) for piece in pieces):
            return None                                      # something it did not foresee
    note = (f"[trim.predict: as predicted ({'; '.join(pieces)[:200]}): {len(lines)} lines ({size} bytes) "
            f"not shown; it said: {' | '.join(met)[:400]}. The whole output: the same command with ` # all` on the end.]")
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedToolOutput": {**out, "stdout": note, "stderr": ""}}}


def selftest() -> int:
    bad = []
    def run(command, stdout):
        return reply({"hook_event_name": "PostToolUse", "tool_name": "Bash", "tool_input": {"command": command},
                      "tool_response": {"stdout": stdout, "stderr": ""}})
    dots = "".join(f"tests/test_{n}.py ....\n" for n in range(30))
    passed = dots + "42 passed in 1.20s\n"
    bad += ["a met prediction passed whole"] * (run("pytest -q # expect: 42 passed", passed) is None)
    bad += ["a missed prediction was cut"] * (run("pytest -q # expect: 43 passed", passed) is not None)
    bad += ["an unforeseen error was cut"] * (run("pytest -q # expect: 42 passed", passed + "ERROR in teardown\n") is not None)
    bad += ["a foreseen failure count was not allowed"] * (run("pytest -q # expect: 1 failed;; 41 passed",
                                                               dots + "1 failed, 41 passed in 1.2s\n") is None)
    bad += ["several pieces were not all needed"] * (run("git status # expect: on branch main;; nothing to commit",
                                                         dots + "On branch main\n") is not None)
    bad += ["' # all' did not pass whole"] * (run("pytest -q # expect: 42 passed # all", passed) is not None)
    bad += ["a command with no prediction was cut"] * (run("pytest -q", passed) is not None)
    bad += ["a short output was cut"] * (run("echo hi # expect: hi", "hi\n") is not None)
    bad += ["the rule was not given at start"] * (reply({"hook_event_name": "SessionStart", "source": "startup"}) != RULE)
    wrong = (("42 passed", "142 passed in 1.2s"), ("ok", "RESULT: NOT OK"), ("passed", "3 tests skipped, 0 passed"), ("passed", "0 tests passed"),
             ("ok", "token accepted"), ("version 3.1", "version 3.11"), ("3.1", "version 3.1.4"), ("42 passed", "1,042 passed"), ("success", "success: false"))
    for piece, line in wrong:
        bad += [f"{line!r} was called what {piece!r} predicted"] * (run(f"make # expect: {piece}", dots + line + "\n") is not None)
    bad += ["one good line hid a line that says the opposite"] * (run("make # expect: ok", dots + "part 1 ok\nNOT OK\n") is not None)
    bad += ["'token' stood in for an 'ok' the error line did not hold"] * (run("make # expect: ok", dots + "all ok\nerror: token expired\n") is not None)
    met = run("pytest -q # expect: 42 passed", dots + "42 passed, 8 skipped in 1.20s\n")
    bad += ["the line that met the prediction was not shown"] * (not met or "42 passed, 8 skipped in 1.20s" not in met["hookSpecificOutput"]["updatedToolOutput"]["stdout"])
    for item in bad:
        print("  " + item)
    print("TRIM PREDICT FAILED" if bad else "TRIM PREDICT OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    try:
        event = json.loads(sys.stdin.read() or "{}")
        event = event if isinstance(event, dict) else {}
        answer = reply(event)
        if answer:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(answer if isinstance(answer, str) else json.dumps(answer))
    except Exception:                                        # whatever went wrong, the session keeps the real output
        pass
    sys.exit(0)
