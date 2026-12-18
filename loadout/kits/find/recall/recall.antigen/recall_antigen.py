"""recall.antigen: remembers the signature of each failing shell command, and flags a repeat with the fix stored for it.

    PostToolUse hook (matcher Bash):  python -S -B .claude/hooks/recall_antigen.py --hook     a line, only on a repeat
    python -B recall_antigen.py --selftest

Card 201, bred from memory.errors x immune-memory (crossover: remembers error signatures and flags a repeat at once).
Why: the same failure met again costs a session the whole search again; the fix it found the first time is the cheapest
thing to show. A signature is a hash of the command's first 80 characters and the last non-empty stderr line; the
exit code is read from the tool's response (exit_code or returncode). A failure not seen before is stored in
scratch/antigens.jsonl with an empty "fix" field, which a person may fill in by hand. A failure seen before adds one
line: how many times, and the stored fix. A success writes nothing and says nothing. Cost every session: about 120 bytes
per repeat hit; 0 at start; one hook process after each Bash call (under 50 ms on 100 failed commands, not measured
here). Measured: not measured (the floor, a replay of 30 past failures with at least 10 repeats and few false hits, is
not run). Standard library only; hookkit.py sits beside it.
"""

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

HEAD = 80


def exit_code(resp: dict):
    return resp.get("exit_code", resp.get("returncode"))


def last_line(resp: dict) -> str:
    text = str(resp.get("stderr") or "") or str(resp.get("stdout") or "")
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return lines[-1][:200] if lines else ""


def signature(command: str, resp: dict) -> str:
    return hashlib.sha256((command[:HEAD] + "\n" + last_line(resp)).encode("utf-8")).hexdigest()[:16]


def reply(ev: dict):
    resp = ev.get("tool_response") or {}
    code = exit_code(resp)
    if code is None or code == 0:
        return None
    top = kit.root(ev)
    path = top / "scratch" / "antigens.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.is_file() else []
    command = kit.command(ev)
    sig = signature(command, resp)
    for row in rows:
        if row["sig"] == sig:
            row["n"] += 1
            path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
            fix = row.get("fix") or "none stored yet"
            return kit.context("PostToolUse", f"[antigen] this failure was seen {row['n']} times; fix: {fix}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as out:
        out.write(json.dumps({"sig": sig, "cmd": command[:HEAD], "err": last_line(resp), "n": 1, "fix": ""}) + "\n")
    return None


def selftest() -> int:
    bad = []
    top = kit.sandbox()
    failed = {"cwd": str(top), "tool_input": {"command": "make build"},
              "tool_response": {"exit_code": 2, "stderr": "fatal: missing header foo.h\n"}}
    bad += ["a first failure said something"] * bool(reply(failed))
    again = reply(failed)
    bad += ["a repeat failure was not flagged"] * (again is None)
    text = str((again or {}).get("hookSpecificOutput", {}).get("additionalContext", ""))
    bad += [f"the repeat line does not count it: {text!r}"] * ("seen 2 times" not in text)
    other = {"cwd": str(top), "tool_input": {"command": "make build"},
             "tool_response": {"exit_code": 2, "stderr": "fatal: other error\n"}}
    bad += ["a different error was flagged as a repeat"] * bool(reply(other))
    ok = {"cwd": str(top), "tool_input": {"command": "make build"}, "tool_response": {"exit_code": 0, "stdout": "ok"}}
    before = (top / "scratch" / "antigens.jsonl").read_text(encoding="utf-8")
    bad += ["a success said something or wrote"] * (reply(ok) is not None or (top / "scratch" / "antigens.jsonl").read_text(encoding="utf-8") != before)
    return kit.report("recall.antigen", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    kit.run(reply)
