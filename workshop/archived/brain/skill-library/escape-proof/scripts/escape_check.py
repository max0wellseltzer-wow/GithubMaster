"""Refuse shell commands that pass a DOUBLED backslash or a Windows drive path through a heredoc or `python -c`. This PC's
Bash layer halves a doubled backslash before Python sees it (24+ incidents in 3 sessions, 2026-10-09..13; measured on
2026-10-13: 'x\\\\y' arrives as 'x\\y', while a single '\\n' arrives intact).

Hook mode (Claude Code PreToolUse, matcher "Bash"): reads the tool call JSON on stdin; exit 2 + a reason on stderr
blocks the call, exit 0 lets it through.     python escape_check.py
Check mode:                                   python escape_check.py --check "<command text>"
"""
from __future__ import annotations

import json
import re
import sys

HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1[^\n]*\n(.*?)\n\2\s*$", re.S | re.M)
PY_C = re.compile(r"\bpython[0-9.]*(?:\.exe)?\s+(?:-[A-Za-z]+\s+)*-c\s+(\"(?:[^\"\\]|\\.)*\"|'[^']*')", re.S)
# Measured 2026-10-13 in this Bash layer: a single backslash escape (`\n`) reaches Python intact, a doubled one (`\\`) arrives
# halved - so code meant to WRITE a literal `\n` into a file writes a real newline. A drive path (`C:\x`) is the other trap:
# Python reads `\x`, `\U`, `\t` in it as escapes.
RISKY = re.compile(r"\\\\|\b[A-Za-z]:\\(?!\\)")


def problems(command: str) -> list[str]:
    """Why this command is risky, one line per finding; [] when it is safe."""
    found = []
    for m in HEREDOC.finditer(command):
        body = m.group(3)
        if RISKY.search(body):
            sample = RISKY.search(body).group(0)  # type: ignore[union-attr]
            found.append(f"heredoc '{m.group(2)}' has a backslash sequence ({sample!r}): next step - save the "
                         "script with the Write tool to <scratchpad>/x.py (not a heredoc), then run it with "
                         "`python -B <scratchpad>/x.py`")
    for m in PY_C.finditer(command):
        if RISKY.search(m.group(1)):
            found.append("`python -c` has a backslash sequence: next step - save the "
                         "script with the Write tool to <scratchpad>/x.py, then run `python -B <scratchpad>/x.py`")
    return found


def _selftest() -> bool:
    """Detection logic on synthetic command text only: never reads stdin, never touches the installed hook."""
    bs = "\\"
    ok: dict[str, bool] = {}
    planted_heredoc = f"cat > t.py <<'EOF'\nprint('a{bs}{bs}b')\nEOF"
    ok["planted doubled backslash in a heredoc is refused"] = bool(problems(planted_heredoc))
    planted_drive = f"python - <<EOF\nopen('C:{bs}temp{bs}x.txt')\nEOF"
    ok["planted drive path in a heredoc is refused"] = bool(problems(planted_drive))
    planted_pyc = f'python -B -c "print(1); s = \'a{bs}{bs}b\'"'
    ok["planted doubled backslash in python -c is refused"] = bool(problems(planted_pyc))
    ok["clean heredoc passes"] = problems("cat > t.py <<'EOF'\nprint('hello')\nEOF") == []
    ok["single \\n escape in a heredoc passes"] = problems(f"cat > t.py <<'EOF'\nprint('a{bs}nb')\nEOF") == []
    ok["plain command with forward-slash path passes"] = problems("python -B C:/temp/tool.py --check x") == []
    ok["clean python -c passes"] = problems("python -c \"print(1)\"") == []
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv[:1] == ["--check"]:
        found = problems(" ".join(argv[1:]))
        print("\n".join(found) if found else "ok")
        return 1 if found else 0
    try:
        call = json.load(sys.stdin)
    except ValueError:
        return 0                                       # not a tool call we understand: never block on our own error
    command = (call.get("tool_input") or {}).get("command") or ""
    found = problems(command) if call.get("tool_name") in (None, "Bash") else []
    if found:
        print("escape-proof: " + " | ".join(found), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
