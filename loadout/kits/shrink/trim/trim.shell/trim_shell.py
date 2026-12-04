"""A whole big file printed through the shell (`cat`, `sed -n '1,$p'`) reaches the session as its outline.

    PostToolUse hook for Bash and PowerShell:  python -S -B .claude/hooks/trim_shell.py
    python trim_shell.py --selftest

reads.outline answers a whole Read of a big file with its outline; a session that prints the file through the shell
walks past it. This hook sees the same thing after the command ran: one `cat [-n] FILE` or `sed -n 'Xp'` from line 1
to the end (`1,$p`, `p`, or `1,Np` with N past the last line), alone or after one `cd DIR &&` (DIR is not joined again: the cwd Claude Code passes is the one after the cd), of a text file over
BIG lines. The model is given reads.outline's outline of it (`read_outline.outline`, copied beside this file) and
how to print the lines it needs; stderr and the flags are kept, the command is never changed. Anything else passes
untouched: a range that starts past line 1, a pipe, a redirect, two commands, a file with fewer than 3 marks.
The bytes are one call away: the same command with ` # all` on the end passes whole.
"""

import json
import re
import os
import shlex
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = next((p for p in HERE.parents if p.name == "loadout"), None)   # in GithubMaster; installed, None: all sits beside HERE
if LOADOUT:
    sys.path.append(str(LOADOUT))
    import settings_merge                                         # the one lookup: a piece by its name, at any depth
sys.path[:0] = [str(HERE)] + ([str(settings_merge.find_piece(n)) for n in ('reads.outline',)] if LOADOUT else [])   # installed, then in GithubMaster
from read_outline import BIG, CAP, TEXT, outline  # noqa: E402

WHOLE = re.compile(r"(1,\$|1,(\d+))?p")


def printed(command: str, cwd: str) -> Path | None:
    """The file `command` prints from line 1 to its end, or None."""
    lead = re.match(r"\s*cd\s+(\"[^\"$`\\]*\"|'[^']*'|\S+)\s*&&\s*", command)   # a quoted path may hold spaces, never a $( or ` the shell would run (2026-12-04)
    rest = command[lead.end():] if lead else command
    if re.search(r"[|;&<>`#\n]|\$\(", rest.replace("1,$p", "")):
        return None
    try:
        if os.name == "nt":   # shlex drops a Windows path's backslashes (C:\Users\x.py would become C:Usersx.py)
            rest = rest.replace("\\", "/")
        words = shlex.split(rest)
        where = Path(cwd) if cwd else Path(shlex.split(lead.group(1))[0] if lead else ".")  # Claude Code's cwd already has the cd
    except ValueError:
        return None
    if words[:1] == ["cat"] and len(words) in (2, 3) and words[1:-1] in ([], ["-n"]):
        name = words[-1]
    elif words[:2] == ["sed", "-n"] and len(words) == 4 and (hit := WHOLE.fullmatch(words[2])):
        name = words[3]
    else:
        return None
    path = where / name
    if path.suffix.lower() not in TEXT or not path.is_file() or path.stat().st_size > 1 << 25:   # over 32 MB: not worth re-reading
        return None
    if words[0] == "sed" and hit.group(2) and int(hit.group(2)) < path.read_bytes().count(b"\n") + 1:
        return None
    return path


def reply(told: dict) -> dict | None:
    out = told.get("tool_response")
    if told.get("tool_name") not in ("Bash", "PowerShell") or not isinstance(out, dict) or not isinstance(out.get("stdout"), str):
        return None
    if out.get("interrupted") or out.get("isImage") or out["stdout"].count("\n") < BIG:
        return None
    command = str((told.get("tool_input") or {}).get("command") or "")
    path = printed(command, str(told.get("cwd") or ""))
    try:
        text = path.read_text(encoding="utf-8") if path else ""
    except (OSError, UnicodeDecodeError):
        return None
    marks = outline(path, text) if text.count("\n") >= BIG else []
    if len(marks) < 3:
        return None
    shown = marks[:CAP] + ([f"... {len(marks) - CAP} more"] if len(marks) > CAP else [])
    head = (f"[trim.shell: {path.name} has {text.count(chr(10)) + 1} lines ({len(out['stdout'].encode())} bytes printed); a whole "
            f"file stays in the context for every later turn. Its outline is below: print the lines you need with "
            f"sed -n 'A,Bp' {shlex.quote(path.name)}, or run the same command with ' # all' on the end for all of it.]")
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedToolOutput": {**out, "stdout": "\n".join([head, *shown])}}}


def selftest() -> int:
    import tempfile
    bad, tmp = [], Path(tempfile.mkdtemp())
    big = tmp / "big.py"
    big.write_text("".join(f"def f{i}():\n    '''Does {i}.'''\n    return {i}\n\n" for i in range(150)), encoding="utf-8")
    body = big.read_text(encoding="utf-8")
    ask = lambda command, stdout=body, **more: reply({"tool_name": "Bash", "cwd": str(tmp), "tool_input": {"command": command},  # noqa: E731
                                                       "tool_response": {"stdout": stdout, "stderr": "", "interrupted": False, **more}})
    for command in ("cat big.py", "cat -n big.py", f"cd {shlex.quote(str(tmp))} && cat big.py", "sed -n '1,$p' big.py", "sed -n p big.py",
                    "sed -n 1,900p big.py", f"cat {shlex.quote(str(big))}"):
        got = ask(command)
        told = (got or {}).get("hookSpecificOutput", {}).get("updatedToolOutput", {}).get("stdout", "")
        bad += [f"{command!r} was passed whole"] * ("1-3  def f0  - Does 0." not in told or "sed -n 'A,Bp' big.py" not in told)
    sub = tmp / "sub"
    sub.mkdir()
    (sub / "big.py").write_text(body.replace("def f", "def g"), encoding="utf-8")
    (tmp / "a.py").write_text("x = 1\n", encoding="utf-8")
    (tmp / "#x.py").write_text(body, encoding="utf-8")                  # bash reads `cat #x.py` as a bare `cat`
    for cwd, command in ((sub, "cd sub && cat big.py"), (sub, "cd .. && cat big.py")):   # cwd as Claude Code passes it
        told = json.dumps(reply({"tool_name": "Bash", "cwd": str(cwd), "tool_input": {"command": command},
                                 "tool_response": {"stdout": body, "stderr": "", "interrupted": False}}))
        bad += [f"{command!r} in {cwd.name} did not outline sub/big.py"] * ("def g0" not in told)
    for command in ("cat big.py # all", "cat a.py big.py", "cat -A big.py", "cat #x.py", "sed -n '100,700p' big.py", "sed -n 1,300p big.py", "cat big.py | head", "cat big.py other.py",
                    "cat big.py > copy.py", "cat $(ls big.py)", "cat no.py", "grep -n def big.py"):
        bad += [f"{command!r} was changed"] * (ask(command) is not None)
    bad += ["a short output was changed"] * (ask("cat big.py", stdout="x\n") is not None)
    bad += ["an interrupted command was changed"] * (ask("cat big.py", interrupted=True) is not None)
    flat = tmp / "data.txt"
    flat.write_text("row\n" * 1000, encoding="utf-8")
    bad += ["a file with no outline was changed"] * (ask("cat data.txt", stdout=flat.read_text()) is not None)
    bad += ["another tool was changed"] * (reply({"tool_name": "Read", "tool_response": {"stdout": body}}) is not None)
    for item in bad:
        print("  " + item)
    short = len(json.dumps(ask("cat big.py")).encode())
    print("TRIM SHELL FAILED" if bad else f"TRIM SHELL OK ({len(body.encode())} bytes -> {short})")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    try:
        answer = reply(json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}"))
        if answer:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(json.dumps(answer))
    except Exception:                                        # whatever went wrong, the session keeps the real output
        pass
    sys.exit(0)
