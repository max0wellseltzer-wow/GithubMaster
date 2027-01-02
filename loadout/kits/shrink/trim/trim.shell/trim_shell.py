"""A whole big file printed through the shell (`cat`, `sed -n '1,$p'`) reaches the session as its outline.

    PostToolUse hook for Bash and PowerShell:  python -S -B .claude/hooks/trim_shell.py
    python trim_shell.py --selftest

A big file printed through the shell stays in the context for every later turn. This hook acts after the command ran: one `cat [-n] FILE` or `sed -n 'Xp'` from line 1
to the end (`1,$p`, `p`, or `1,Np` with N past the last line), alone or after one `cd DIR &&` (DIR is not joined again: the cwd Claude Code passes is the one after the cd), of a text file over
BIG lines. The model is given its outline (`read_outline.outline`, copied beside this file) and
how to print the lines it needs, the file named as the command named it, so the line it is given runs from the same
folder; stderr and the flags are kept, the command is never changed. Anything else passes
untouched: a part of a file (`head -N`, `sed -n '1,Np'` with N short of the end: a session that names its lines wants those;
outlined from 2026-12-04 to 2026-12-24, that cost 12% more when the lines were needed and saved 4% when not), two
commands, a pipe, a redirect, a file with fewer than 3 marks, an output that is not what the file read again holds.
The bytes are one call away: the same command with ` # all` on the end passes untouched.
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
sys.path.insert(0, str(HERE))                                # read_outline.py sits beside it, here and where installed
from read_outline import BIG, CAP, TEXT, outline  # noqa: E402

SPECIAL = re.compile(r"[|;&<>`#\n]|\$\(")
SED = re.compile(r"(?:1,(\$|\d+))?p")                        # `p`, `1,$p` or `1,Np`: the whole file when N reaches its end


def shell_words(text: str) -> list[str] | None:
    try:
        if os.name == "nt":   # shlex drops a Windows path's backslashes (C:\Users\x.py would become C:Usersx.py)
            text = text.replace("\\", "/")
        return shlex.split(text)
    except ValueError:
        return None


def shows(stdout: str, text: str, numbered: bool, preview: bool) -> bool:
    """True when `stdout` is the file `text` as `cat [-n]` or `sed -n p` prints it (its start, for a saved output's
    preview): the file is read again here, and a cwd that is not the command's folder names another file."""
    tidy = lambda part: "\n".join(line.rstrip() for line in part.splitlines()).strip("\n")   # noqa: E731
    got, want = tidy(stdout), tidy(text)
    if numbered:
        got = re.sub(r"(?m)^ *\d+(?:\t|$)", "", got).strip("\n")
    return want.startswith(got) if preview else got == want


def printed(command: str, cwd: str) -> tuple[Path, str, int | None] | None:
    """The file `command` prints from line 1, its name as typed, and the last line asked for (None: the file's last), or None."""
    lead = re.match(r"\s*cd\s+((?:\"[^\"$`\\]*\"|'[^']*'|\\')+|\S+)\s*&&\s*", command)   # a quoted path may hold spaces and ' (then it is quoted in parts), never a $( or ` the shell would run (2026-12-04)
    rest = command[lead.end():] if lead else command
    if SPECIAL.search(rest):
        return None
    words = shell_words(rest)
    if not words:
        return None
    try:
        where = Path(cwd) if cwd else Path(shlex.split(lead.group(1))[0] if lead else ".")  # Claude Code's cwd already has the cd
    except ValueError:
        return None
    keep = None
    if words[:1] == ["cat"] and len(words) == 2:
        name = words[1]
    elif words[:1] == ["cat"] and len(words) == 3 and words[1] == "-n":
        name = words[2]
    elif words[:2] == ["sed", "-n"] and len(words) == 4 and (hit := SED.fullmatch(words[2])):
        name, keep = words[3], (int(hit.group(1)) if hit.group(1) and hit.group(1).isdigit() else None)
    else:
        return None
    path = where / name
    if path.suffix.lower() not in TEXT or not path.is_file() or path.stat().st_size > 1 << 25:   # over 32 MB: not worth re-reading
        return None
    return path, name, keep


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
    if out.get("interrupted") or out.get("isImage") or stdout.count("\n") < BIG:
        return None
    command = str((told.get("tool_input") or {}).get("command") or "")
    got = printed(command, str(told.get("cwd") or ""))
    if got is None:
        return None
    path, name, keep = got
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    lines = text.splitlines()
    preview = bool(out.get("persistedOutputPath"))
    if not shows(stdout, text, " cat -n " in f" {command} ", preview):
        return None
    if len(lines) < BIG or keep is not None and keep < len(lines):
        return None                                          # a small file, or lines the session named: as printed
    marks = outline(path, text)
    if len(marks) < 3:
        return None
    doc = module_doc(path, text)
    shown = ([doc] if doc else []) + marks[:CAP] + ([f"... {len(marks) - CAP} more"] if len(marks) > CAP else [])
    size = len(stdout.encode())
    head = (f"[trim.shell: {name} has {len(lines)} lines ({size} bytes printed); a whole file stays in the context "
            f"for every later turn. Its outline is below: print the lines you need with sed -n 'A,Bp' "
            f"{shlex.quote(name)}, or run the same command with ' # all' on the end for all of it.]")
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedToolOutput": {**out, "stdout": "\n".join([head, *shown])}}}


def selftest() -> int:
    import tempfile
    bad, tmp = [], Path(tempfile.mkdtemp())
    big = tmp / "big.py"
    big.write_text("".join(f"def f{i}():\n    '''Does {i}.'''\n    return {i}\n\n" for i in range(150)), encoding="utf-8")
    body = big.read_text(encoding="utf-8")
    ask = lambda command, stdout=body, **more: reply({"tool_name": "Bash", "cwd": str(tmp), "tool_input": {"command": command},  # noqa: E731
                                                       "tool_response": {"stdout": stdout, "stderr": "", "interrupted": False, **more}})
    for command in ("cat big.py", "cat -n big.py", f"cd {shlex.quote(str(tmp))} && cat big.py", "cd 'Max'\"'\"'s x' && cat big.py",
                    "cd 'Max'\\''s x' && cat big.py", "sed -n '1,$p' big.py", "sed -n p big.py",
                    "sed -n 1,900p big.py", f"cat {shlex.quote(str(big))}"):
        got, file = ask(command), shlex.quote(shell_words(command.split("&& ")[-1])[-1])
        told = (got or {}).get("hookSpecificOutput", {}).get("updatedToolOutput", {}).get("stdout", "")
        bad += [f"{command!r} was passed whole"] * ("1-3  def f0  - Does 0." not in told or f"sed -n 'A,Bp' {file}, or" not in told)
    sub = tmp / "sub"
    sub.mkdir()
    (sub / "big.py").write_text(body.replace("def f", "def g"), encoding="utf-8")
    (tmp / "a.py").write_text("x = 1\n", encoding="utf-8")
    (tmp / "#x.py").write_text(body, encoding="utf-8")                  # bash reads `cat #x.py` as a bare `cat`
    for cwd, command in ((sub, "cd sub && cat big.py"), (sub, "cd .. && cat big.py")):   # cwd as Claude Code passes it
        told = json.dumps(reply({"tool_name": "Bash", "cwd": str(cwd), "tool_input": {"command": command}, "tool_response":
                                 {"stdout": (sub / "big.py").read_text(encoding="utf-8"), "stderr": "", "interrupted": False}}))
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
    # a printed prefix (head, sed 1,Np) is the lines the session asked for: it passes as printed
    wide = tmp / "wide.py"
    wide.write_text("".join(f"def w{i}():\n    '''Does {i}.'''\n    return {i}  # {'pad' * 30}\n\n" for i in range(150)), encoding="utf-8")
    first = lambda n: "\n".join(wide.read_text(encoding="utf-8").splitlines()[:n]) + "\n"           # noqa: E731
    for command, n in (("head -200 wide.py", 200), ("head -n 450 wide.py", 450), ("cat wide.py | head -200", 200), ("sed -n 1,450p wide.py", 450),
                       ("cat wide.py | grep def", 200), ("sed -n 100,200p wide.py", 200)):
        bad += [f"{command!r} was changed"] * (ask(command, stdout=first(n)) is not None)
    # the command it suggests names the file as the session typed it, so it runs from the same folder
    for command, file in (("cat sub/big.py", "sub/big.py"), (f"cat {shlex.quote(str(big))}", str(big)), ("cat ../" + tmp.name + "/big.py", f"../{tmp.name}/big.py")):
        shown = (tmp / file).read_text(encoding="utf-8")
        told = (ask(command, stdout=shown) or {}).get("hookSpecificOutput", {}).get("updatedToolOutput", {}).get("stdout", "")
        bad += [f"{command!r}: the suggested command does not name the file as typed"] * (f"sed -n 'A,Bp' {shlex.quote(shell_words(shlex.quote(file))[0])}, or" not in told)
    # a cwd that is not the folder `cd` went to names another file of the same name: its outline is not what was printed
    other = (sub / "big.py").read_text(encoding="utf-8")
    bad += ["a file that was not printed was outlined in place of the output"] * (ask("cd sub && cat big.py", stdout=other) is not None)
    numbered = "".join(f"{n:6}\t{line}\n" for n, line in enumerate(body.splitlines(), 1))
    bad += ["`cat -n` output as cat prints it was passed whole"] * (ask("cat -n big.py", stdout=numbered) is None)
    bad += ["an output with its last newline trimmed was passed whole"] * (ask("cat big.py", stdout=body.rstrip()) is None)
    bad += ["a preview of a saved output was passed whole"] * (ask("cat big.py", stdout=body[:len(body) * 3 // 4],
                                                                   persistedOutputPath="x") is None)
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
