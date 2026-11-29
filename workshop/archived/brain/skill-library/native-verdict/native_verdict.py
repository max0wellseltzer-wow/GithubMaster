"""native-verdict - run a native command on Windows and get an honest PASS / FAIL from its own exit code.

Three traps this PC hit:
- `cmd | Select-Object -First N` stops the producer once N lines are read, so a big output turns exit 3 into -1
  (the tool shows 255); `-Last N` waits and keeps the code. Here the cut happens after the process ends.
- PowerShell 5.1 wraps any stderr line of a native exe in NativeCommandError, so a pip "[notice]" or a git
  "LF will be replaced by CRLF" warning reads as a failure although the exit code is 0.
- Python printing a character outside cp1252 to the console dies with UnicodeEncodeError 'charmap'.

  python native_verdict.py [--head N] [--tail N] [--cwd DIR] -- COMMAND [ARGS ...]
  python native_verdict.py --selftest
Runs COMMAND with PYTHONIOENCODING=utf-8, keeps the first --head and last --tail lines of stdout (default 0 and
20), sorts stderr into NOTICE (known harmless) and STDERR lines, and prints one verdict line:
PASS / PASS-WITH-NOTICES / PASS-WITH-STDERR / FAIL exit N. It exits with the command's own exit code.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys

BENIGN = [
    r"^\[notice\] ",                                   # pip upgrade nag
    r"^warning: in the working copy of .* (LF|CRLF) will be replaced by (CRLF|LF)",
    r"^warning: (LF|CRLF) will be replaced by (CRLF|LF)",
    r"^To https?://", r"^remote: ", r"^Everything up-to-date$", r"^Already up to date\.$",
    r"^\s*[0-9a-f]{7,}\.\.[0-9a-f]{7,}\s+\S+ -> \S+$",  # git push ref update
    r"^Switched to (a new )?branch ", r"^Your branch is up to date",
]
HINTS = [
    (r"UnicodeEncodeError: 'charmap'", "set PYTHONIOENCODING=utf-8 (done here) or open files with encoding='utf-8'"),
    (r"UnicodeDecodeError: 'charmap'", "read the file with encoding='utf-8' (or utf-16 for PowerShell-written logs)"),
    (r"is not recognized as an internal or external command", "give the full path or call .\\name.bat"),
]


def decode(b: bytes) -> str:
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return b.decode("utf-16", errors="replace")
    try:
        return b.decode("utf-8")
    except UnicodeDecodeError:
        return b.decode("cp1252", errors="replace")


def sort_stderr(text: str) -> tuple[list[str], list[str]]:
    notices, other = [], []
    for ln in text.splitlines():
        if ln.strip():
            (notices if any(re.search(p, ln) for p in BENIGN) else other).append(ln)
    return notices, other


def verdict(rc: int, notices: list[str], other: list[str]) -> str:
    if rc:
        return f"FAIL exit {rc}"
    return "PASS-WITH-STDERR" if other else "PASS-WITH-NOTICES" if notices else "PASS"


def run(cmd: list[str], head: int, tail: int, cwd: str | None) -> tuple[int, list[str]]:
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    try:
        r = subprocess.run(cmd, capture_output=True, cwd=cwd, env=env)
    except OSError as e:
        return 127, [f"FAIL cannot start {cmd[0]!r}: {e}"]
    out = decode(r.stdout).splitlines()
    notices, other = sort_stderr(decode(r.stderr))
    shown = out if len(out) <= head + tail else out[:head] + [f"... {len(out) - head - tail} lines cut ..."] + (
        out[-tail:] if tail else [])
    lines = shown + [f"NOTICE {x}" for x in notices] + [f"STDERR {x}" for x in other[-tail or None:]]
    lines += [f"HINT {h}" for p, h in HINTS if any(re.search(p, x) for x in other + out)]
    lines.append(f"{verdict(r.returncode, notices, other)}  ({len(out)} stdout lines, {len(notices)} notices, "
                 f"{len(other)} other stderr lines)")
    return r.returncode, lines


def _selftest() -> bool:
    ok = True

    def t(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)
    py = sys.executable
    rc, out = run([py, "-c", "import sys;[print(i) for i in range(20000)];sys.exit(3)"], 1, 1, None)
    t("big output keeps exit 3 (a -First cut would give -1)", rc == 3 and out[-1].startswith("FAIL exit 3"))
    t("head and tail kept, middle cut", out[0] == "0" and "19998 lines cut" in out[1] and out[2] == "19999")
    rc, out = run([py, "-c", "import sys;sys.stderr.write('[notice] A new release of pip is available\\n')"], 0, 5,
                  None)
    t("pip notice on stderr with exit 0 -> PASS-WITH-NOTICES", rc == 0 and out[-1].startswith("PASS-WITH-NOTICES"))
    rc, out = run([py, "-c", "print('✻ done')"], 0, 5, None)
    t("non-cp1252 print survives (PYTHONIOENCODING)", rc == 0 and "✻ done" in out[0])
    n, o = sort_stderr("warning: in the working copy of 'a.md', LF will be replaced by CRLF the next time Git "
                       "touches it\nfatal: bad thing\n")
    t("CRLF warning is a notice, fatal is not", len(n) == 1 and o == ["fatal: bad thing"])
    t("verdict order", [verdict(0, [], []), verdict(0, ["n"], []), verdict(0, ["n"], ["e"]), verdict(2, [], [])]
      == ["PASS", "PASS-WITH-NOTICES", "PASS-WITH-STDERR", "FAIL exit 2"])
    t("utf-16 log decoded", decode("ok\n".encode("utf-16")) == "ok\n")
    rc, out = run(["no_such_program_xyz"], 0, 5, None)
    t("missing program -> 127 with a reason", rc == 127 and "cannot start" in out[0])
    return ok


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    if "--" not in argv or argv.index("--") == len(argv) - 1:
        print(__doc__)
        return 0 if argv[:1] in (["-h"], ["--help"]) else 2
    i = argv.index("--")
    opts, cmd = argv[:i], argv[i + 1:]
    opt = lambda k, d: opts[opts.index(k) + 1] if k in opts[:-1] else d  # noqa: E731
    try:
        rc, lines = run(cmd, int(opt("--head", 0)), int(opt("--tail", 20)), opt("--cwd", None))
    except ValueError:
        print(__doc__)
        return 2
    print("\n".join(lines))
    return rc


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
