"""audit_extra - five more Windows-only failure codes for windows-port-audit (sits beside audit.py; same output form).

    python audit_extra.py <path> [<path> ...] [--strict]     # files or folders
    python audit_extra.py --selftest

Codes (each a SUSPECT, not a verdict; `# win-ok: <why>` on the line silences it, as in audit.py):
  W-PYTHON3   `python3` as a command in a hook/settings file, script, or instructions (.py strings, .json, .md, .sh,
              .bat, .cmd, .ps1, .toml, .yml): on this PC python3 is absent or the Microsoft Store stub (GT35's hook
              would have blocked every edit, 2026-10-15). Shebang lines are skipped.
  W-SHEXEC    subprocess running `./script.sh` / `x.sh` directly: Windows cannot exec a shell script (brace's
              `./check.sh`, rc=127). Name the interpreter (`bash x.sh`) or ship a .bat twin.
  W-ISABS     `.is_absolute()` used as a path-escape guard: on Windows `/etc/x` and `\\x` are NOT absolute (no drive),
              so a rooted path slips through (brace's path-escape checks). Refuse on `Path(p).anchor` instead.
  W-LINESEP   bytes from a child's TEXT stdout compared with a literal ending in b"\\n": the child's print() writes
              b"\\r\\n" on Windows. Use text=True (universal newlines) or os.linesep.
  W-PATHPRINT a test asserting a '/'-joined path literal appears in captured output: a CLI that prints a Path prints
              backslashes on Windows (tv-lens path slashes). Print `.as_posix()` or compare with Path.
Exit 0 unless --strict and something was flagged.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

WIN_OK = "# win-ok:"
WINDOW = 8
TEXT_EXT = {".py", ".json", ".md", ".sh", ".bat", ".cmd", ".ps1", ".toml", ".yml", ".yaml", ".txt"}

PYTHON3 = re.compile(r"(?<![\w./\\-])python3(?![\w.-])")
SHEXEC = re.compile(r"""\b(subprocess\.\w+|Popen|check_call|check_output|call|run)\(\s*\[?\s*["'](\./[^"']+|[^"'\s]+\.sh)["']"""
                    r"""|[(\[,]\s*["']\./(?:[\w\-]+/)*[\w\-]+(?:\.sh)?["']""")  # a command element: Cmd(("./check.sh",))
ISABS = re.compile(r"^\s*(el)?if\b.*(\.is_absolute\(\)|os\.path\.isabs\()")      # a guard, not `p if p.is_absolute() else`
ISABS_REQUIRED = re.compile(r"\bnot\s+[\w.()\[\]\"']*(\.is_absolute\(\)|os\.path\.isabs\()")  # requiring absolute is safe
REFUSES = re.compile(r"\braise\b|refus|reject|escape|sys\.exit|return\s+(False|None)\b")
ANCHOR_FIX = re.compile(r"\.anchor\b|\.drive\b|splitdrive")
PY_CHILD = re.compile(r"sys\.executable|[\"']python[\"']")
BYTES_NL = re.compile(r"""(==|!=|endswith\(|startswith\(|\bin\b)\s*b["'][^"']*\\n["']|b["'][^"']*\\n["']\s*(==|!=|\bin\b)""")
CHILD_BYTES = re.compile(r"capture_output\s*=\s*True|stdout\s*=\s*(subprocess\.)?PIPE|check_output\(")
TEXT_MODE = re.compile(r"text\s*=\s*True|universal_newlines\s*=\s*True|encoding\s*=")
PATHPRINT = re.compile(r"""assert\s+(f?["'][^"'\s]*\w/[\w.\-/]*\.\w{1,5}\b[^"']*["'])\s+in\s+[\w.\[\]"']*(out|err|text|output|log|stdout|stderr|capsys)""")

WHY = {
    "W-PYTHON3": "`python3` is absent (or the Store stub) on Windows; write `python` (GT35 hook, 2026-10-15)",
    "W-SHEXEC": "Windows cannot exec ./script.sh directly (rc=127, brace ./check.sh); name the interpreter",
    "W-ISABS": "on Windows '/x' and '\\x' are not is_absolute(); a path-escape guard must refuse on Path(p).anchor",
    "W-LINESEP": "a child's text stdout ends lines with b'\\r\\n' on Windows; compare with text=True or os.linesep",
    "W-PATHPRINT": "a printed Path uses backslashes on Windows; assert on .as_posix() output or compare Path objects",
}


def scan_text(path: str, text: str) -> list[tuple[str, int, str, str]]:
    out = []
    lines = text.splitlines()
    ext = Path(path).suffix.lower()
    is_py = ext == ".py"
    has_anchor = bool(ANCHOR_FIX.search(text))
    for i, line in enumerate(lines, 1):
        if WIN_OK in line:
            continue
        codes = []
        if PYTHON3.search(line) and not line.lstrip().startswith("#!"):
            codes.append("W-PYTHON3")
        if is_py:
            if SHEXEC.search(line):
                codes.append("W-SHEXEC")
            if (ISABS.search(line) and not ISABS_REQUIRED.search(line) and not has_anchor
                    and REFUSES.search("\n".join(lines[i - 1: i + 2]))):
                codes.append("W-ISABS")
            if BYTES_NL.search(line):
                near = "\n".join(lines[max(0, i - 1 - WINDOW): i + WINDOW])
                if CHILD_BYTES.search(near) and PY_CHILD.search(near) and not TEXT_MODE.search(near):
                    codes.append("W-LINESEP")
            if PATHPRINT.search(line):
                codes.append("W-PATHPRINT")
        out += [(path, i, c, WHY[c]) for c in codes]
    return out


def files_from(args: list[str]) -> list[Path]:
    out = []
    for a in args:
        p = Path(a)
        if p.is_dir():
            out += sorted(x for x in p.rglob("*") if x.is_file() and x.suffix.lower() in TEXT_EXT
                          and not ({"__pycache__", ".git", "node_modules"} & set(x.parts)))
        elif p.is_file():
            out.append(p)
    return out


def _selftest() -> bool:
    import contextlib
    import io
    import shutil
    import tempfile

    def codes(src: str, name: str = "mod.py") -> list[str]:
        return [x[2] for x in scan_text(name, src)]
    ok: dict[str, bool] = {}
    ok["python3 command in settings.json is W-PYTHON3"] = codes(
        '{"command": "python3 \\"$CLAUDE_PROJECT_DIR/h.py\\""}\n', "settings.json") == ["W-PYTHON3"]  # win-ok: fixture
    ok["python3 in a markdown instruction is W-PYTHON3"] = codes("run `python3 tool.py`\n", "README.md") == ["W-PYTHON3"]  # win-ok: fixture
    ok["shebang, python3.dll, python313 not flagged"] = codes(
        "#!/usr/bin/env python3\nload('python3.dll')\npath = 'Python313'\n", "x.py") == []  # win-ok: fixture
    ok["subprocess ./check.sh is W-SHEXEC; bash check.sh passes"] = (
        codes("subprocess.run(['./check.sh'], cwd=d)\n") == ["W-SHEXEC"]  # win-ok: fixture
        and codes("subprocess.run(['bash', 'check.sh'], cwd=d)\n") == []
        and codes("return (Cmd(('./check.sh',), cwd=d),)\n") == ["W-SHEXEC"]  # win-ok: fixture (brace E1)
        and codes("p = './data/x.csv'\n") == []
        and codes("refuse(['./.claude/settings.local.json'])\n") == [])
    ok["is_absolute escape guard is W-ISABS (brace spec.py before E1); anchor fix passes"] = (
        codes("    if p.is_absolute() or '..' in p.parts:\n        raise refuse('PATH_ESCAPE', path)\n")  # win-ok: fixture
        == ["W-ISABS"]
        and codes("    if p.anchor or '..' in p.parts:\n        raise refuse('PATH_ESCAPE', path)\n") == [])
    ok["is_absolute that only resolves, or REQUIRES absolute, is not flagged"] = (
        codes("q = p if p.is_absolute() else base / p\n") == []
        and codes("if not Path(v).is_absolute():\n    raise ScheduleError('still relative')\n") == [])
    child = "r = subprocess.run([sys.executable, 'x.py'], capture_output=True)\nassert r.stdout == b'ok\\n'\n"
    ok["python child's bytes stdout vs b'...\\n' is W-LINESEP; text=True or a git child passes"] = (
        codes(child) == ["W-LINESEP"]
        and codes(child.replace("capture_output=True", "capture_output=True, text=True")) == []
        and codes(child.replace("[sys.executable, 'x.py']", "['git', 'cat-file', 'blob', 'HEAD:f']")) == []
        and codes("data = p.read_bytes()\nassert data == b'x\\n'\n") == [])
    ok["slash path asserted in captured output is W-PATHPRINT"] = (
        codes("assert 'data/out.csv' in out\n") == ["W-PATHPRINT"]  # win-ok: fixture
        and codes("assert 'wrote 3 rows' in out\n") == []
        and codes("assert 'plan/a done in run-1' in done.stdout\n") == [])
    ok["win-ok waiver silences a line"] = codes("subprocess.run(['./x.sh'])  # win-ok: linux only\n") == []
    tmp = tempfile.mkdtemp(prefix="wpa_extra_selftest_")
    try:
        d = Path(tmp)
        (d / ".claude").mkdir()
        (d / ".claude" / "settings.json").write_bytes(b'{"command": "python3 hook.py"}\n')  # win-ok: fixture
        (d / "good.py").write_bytes(b"x = 1\n")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            strict = main(["--strict", tmp])
            plain = main([tmp])
        out = buf.getvalue()
        ok["folder run finds the hidden .claude settings; --strict exits 1, plain 0"] = (
            strict == 1 and plain == 0 and "settings.json:1: W-PYTHON3" in out and "good.py" not in out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    for stream in (sys.stdout, sys.stderr):
        reconf = getattr(stream, "reconfigure", None)
        if reconf is not None:
            reconf(errors="backslashreplace")
    strict = "--strict" in argv
    paths = [a for a in argv if a != "--strict"]
    if not paths:
        print(__doc__)
        return 2
    found = []
    for f in files_from(paths):
        try:
            found += scan_text(str(f), f.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError) as exc:
            print(f"{f}: UNREADABLE {type(exc).__name__}")
    for path, line, code, why in found:
        print(f"{path}:{line}: {code} {why}")
    counts: dict[str, int] = {}
    for x in found:
        counts[x[2]] = counts.get(x[2], 0) + 1
    print("SUMMARY: " + (", ".join(f"{k} {v}" for k, v in sorted(counts.items())) if counts else "nothing flagged"))
    return 1 if (strict and found) else 0


if __name__ == "__main__":
    sys.exit(main())
