"""A whole big file printed through the shell (`cat`, `sed -n '1,$p'`) reaches the session as its outline, and so does the
first part of one (`head -N`, `cat FILE | head -N`, `sed -n '1,Np'`) when that part is 6,000 bytes or more.

    PostToolUse hook for Bash and PowerShell:  python -S -B .claude/hooks/trim_shell.py
    python trim_shell.py --selftest

reads.outline answers a whole Read of a big file with its outline; a session that prints the file through the shell
walks past it. This hook sees the same thing after the command ran: one `cat [-n] FILE` or `sed -n 'Xp'` from line 1
to the end (`1,$p`, `p`, or `1,Np` with N past the last line), alone or after one `cd DIR &&` (DIR is not joined again: the cwd Claude Code passes is the one after the cd), of a text file over
BIG lines. The model is given reads.outline's outline of it (`read_outline.outline`, copied beside this file) and
how to print the lines it needs; stderr and the flags are kept, the command is never changed. Anything else passes
untouched: a range that starts past line 1, two commands, a redirect, a file with fewer than 3 marks.
Prefix (2026-12-04): `head -N FILE`, `head -n N FILE`, `cat FILE | head -N` (cat without -n) and `sed -n '1,Np' FILE`
with N short of the end act too, when the printed lines are exactly the file's first N lines and they are PREFIX_BYTES
(6,000) or more. The session then gets the outline and, for Python, the module docstring's first paragraph in one line.
Measured on workshop/build/makeGHM.py (50,644 bytes, 806 lines), by running the hook on the printed output: head -150
11,203 bytes became 2,264; sed -n 1,140p 10,209 became 2,264; head -120 8,070 became 2,263. Passed whole: `cat -n ... |
head`, `head` with no N, any other pipe, and a compound such as `cat FILE | head -150; echo; wc -l FILE` (its second
part is not covered). Saving: ESTIMATE, not counted; about 2,000 tokens per acted call at 4 bytes a token, a gain only
if the model does not need the printed head in more than about 80% of acted calls. Miss rate in a live session: NOT
MEASURED.
The bytes are one call away: the same command with ` # all` on the end passes untouched (a prefix: as it printed).
Replayed 2026-12-19 (trim_bench.py, 147 transcripts, workshop/research/2026-12-18_burst-control/trim-tournament.md):
saves 3,134 B net of trim.pointer, standing after it, and hides no error line; installed here.
"""
from __future__ import annotations

import ast
import json
import re
import os
import shlex
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = None if HERE.parent.name == ".claude" else next((p for p in HERE.parents if p.name == "loadout"), None)   # in GithubMaster; installed (in .claude/hooks), None: all sits beside HERE and no folder above is asked
if LOADOUT:
    sys.path.append(str(LOADOUT))
    import settings_merge                                         # the one lookup: a piece by its name, at any depth
sys.path[:0] = [str(HERE)] + ([str(settings_merge.find_piece(n)) for n in ('reads.outline',)] if LOADOUT else [])   # installed, then in GithubMaster
from read_outline import BIG, CAP, TEXT, outline  # noqa: E402

PREFIX_BYTES = 6000                                          # a printed prefix this long or longer is worth its outline
SPECIAL = re.compile(r"[|;&<>`#\n]|\$\(")
SED = re.compile(r"(?:1,(\$|\d+))?p")                        # `p`, `1,$p` (whole) or `1,Np` (a prefix of N lines)


def shell_words(text: str) -> list[str] | None:
    try:
        if os.name == "nt":   # shlex drops a Windows path's backslashes (C:\Users\x.py would become C:Usersx.py)
            text = text.replace("\\", "/")
        return shlex.split(text)
    except ValueError:
        return None


def head_args(words: list[str]) -> tuple[int, str | None] | None:
    """(lines, file or None) for `head -N [FILE]` or `head -n N [FILE]`; None for any other command."""
    if words[:1] != ["head"]:
        return None
    args = words[1:]
    if args[:1] == ["-n"] and len(args) >= 2 and args[1].isdigit():
        count, rest = int(args[1]), args[2:]
    elif args and re.fullmatch(r"-n?\d+", args[0]):
        count, rest = int(args[0].lstrip("-n")), args[1:]
    else:
        return None
    if count < 1 or len(rest) > 1:
        return None
    return count, (rest[0] if rest else None)


def printed(command: str, cwd: str) -> tuple[Path, int | None] | None:
    """The file `command` prints from line 1, and how many of its lines (None: all of them), or None."""
    lead = re.match(r"\s*cd\s+(\"[^\"$`\\]*\"|'[^']*'|\S+)\s*&&\s*", command)   # a quoted path may hold spaces, never a $( or ` the shell would run (2026-12-04)
    rest = command[lead.end():] if lead else command
    cut = None                                               # `cat FILE | head -N`: the first N lines of FILE
    if rest.count("|") == 1:
        rest, pipe = rest.split("|")
        got = None if SPECIAL.search(pipe) else head_args(shell_words(pipe) or [])
        if got is None or got[1] is not None:
            return None
        cut = got[0]
    if SPECIAL.search(rest):
        return None
    words = shell_words(rest)
    if not words:
        return None
    try:
        where = Path(cwd) if cwd else Path(shlex.split(lead.group(1))[0] if lead else ".")  # Claude Code's cwd already has the cd
    except ValueError:
        return None
    if words[:1] == ["cat"] and len(words) == 2:
        name, keep = words[1], cut
    elif words[:1] == ["cat"] and len(words) == 3 and words[1] == "-n" and cut is None:
        name, keep = words[2], None
    elif words[:2] == ["sed", "-n"] and len(words) == 4 and cut is None and (hit := SED.fullmatch(words[2])):
        name, keep = words[3], (int(hit.group(1)) if hit.group(1) and hit.group(1).isdigit() else None)
    elif cut is None and (got := head_args(words)) and got[1] is not None:
        keep, name = got[0], got[1]
    else:
        return None
    path = where / name
    if path.suffix.lower() not in TEXT or not path.is_file() or path.stat().st_size > 1 << 25:   # over 32 MB: not worth re-reading
        return None
    return path, keep


def module_doc(path: Path, text: str) -> str | None:
    """A Python module's docstring on one line (its first paragraph, cut at 300 characters), or None."""
    if path.suffix != ".py":
        return None
    try:
        doc = ast.get_docstring(ast.parse(text))
    except (SyntaxError, ValueError):
        return None
    if not doc:
        return None
    line = " ".join(doc.split("\n\n")[0].split())
    return "module: " + (line if len(line) <= 300 else line[:297] + "...")


def reply(told: dict) -> dict | None:
    out = told.get("tool_response")
    if told.get("tool_name") not in ("Bash", "PowerShell") or not isinstance(out, dict) or not isinstance(out.get("stdout"), str):
        return None
    stdout = out["stdout"]
    if out.get("interrupted") or out.get("isImage") or (stdout.count("\n") < BIG and len(stdout.encode()) < PREFIX_BYTES):
        return None
    command = str((told.get("tool_input") or {}).get("command") or "")
    got = printed(command, str(told.get("cwd") or ""))
    if got is None:
        return None
    path, keep = got
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    lines = text.splitlines()
    if keep is not None and keep >= len(lines):
        keep = None                                          # a range that reaches the end is the whole file
    if len(lines) < BIG:
        return None
    if keep is None:
        if stdout.count("\n") < BIG:
            return None
    elif keep < 1 or len(stdout.encode()) < PREFIX_BYTES or "\n".join(lines[:keep]).rstrip("\n") != stdout.rstrip("\n"):
        return None                                          # not the file's first lines as printed: not a prefix
    marks = outline(path, text)
    if len(marks) < 3:
        return None
    doc = module_doc(path, text)
    shown = ([doc] if doc else []) + marks[:CAP] + ([f"... {len(marks) - CAP} more"] if len(marks) > CAP else [])
    size = len(stdout.encode())
    if keep is None:
        head = (f"[trim.shell: {path.name} has {len(lines)} lines ({size} bytes printed); a whole file stays in the context "
                f"for every later turn. Its outline is below: print the lines you need with sed -n 'A,Bp' "
                f"{shlex.quote(path.name)}, or run the same command with ' # all' on the end for all of it.]")
    else:
        head = (f"[trim.shell: the first {keep} of {len(lines)} lines of {path.name} were printed ({size} bytes); they stay in "
                f"the context for every later turn. Its outline is below: print a range with sed -n 'A,Bp' "
                f"{shlex.quote(path.name)} (a range that starts after line 1 passes untouched), or run the same command "
                f"with ' # all' on the end to get the printed lines as they were.]")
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
    # prefixes: the first lines of a long file, printed by head or sed, reach the session as its outline
    wide = tmp / "wide.py"
    wide.write_text('"""Wide: a test module for the prefix path.\n\nThe rest of this text is not in the summary.\n"""\n' + "".join(
        f"def w{i}():\n    '''Does {i}.'''\n    return {i}  # {'pad' * 30}\n\n" for i in range(150)), encoding="utf-8")
    wide_lines = wide.read_text(encoding="utf-8").splitlines()
    first = lambda n: "\n".join(wide_lines[:n]) + "\n"           # noqa: E731  what head -n prints
    for command in ("head -200 wide.py", "head -n 200 wide.py", "cat wide.py | head -200", "cat wide.py | head -n 200",
                    "sed -n 1,200p wide.py", f"cd {shlex.quote(str(tmp))} && head -200 wide.py"):
        told = json.dumps(ask(command, stdout=first(200)) or {})
        bad += [f"{command!r} printed a prefix and was not outlined"] * (
            "the first 200 of " not in told or "lines of wide.py were printed" not in told or "def w0" not in told
            or "module: Wide: a test module" not in told)
    for command, stdout in (("head -200 wide.py # all", first(200)), ("head -100 wide.py", first(100)), ("head wide.py", first(200)),
                            ("cat -n wide.py | head -200", first(200)), ("cat wide.py | head -200 | wc -l", first(200)),
                            ("cat wide.py | grep def", first(200)), ("sed -n 100,200p wide.py", first(200)),
                            ("cat wide.py | head -200; echo; wc -l wide.py", first(200) + "\n300 wide.py\n"),
                            ("head -200 wide.py", "not the head\n"), ("head -200 a.py", first(200)), ("sed -n 1,300p big.py", body)):
        bad += [f"{command!r} was changed"] * (ask(command, stdout=stdout) is not None)
    bad += ["a prefix that is a whole file is outlined as a prefix"] * (
        "the first" in json.dumps(ask("head -n 900 wide.py", stdout="".join(l + "\n" for l in wide_lines)) or {}))
    short = len(json.dumps(ask("cat big.py")).encode())
    for item in bad:
        print("  " + item)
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
