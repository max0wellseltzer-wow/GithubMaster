"""Scan Python code for the Windows-only failure family that Linux CI cannot see (windows-port-audit skill).

    python .claude/skills/windows-port-audit/audit.py <path> [<path> ...]      # files or folders
    python .claude/skills/windows-port-audit/audit.py --diff origin/main        # only .py files changed since a ref
    python .claude/skills/windows-port-audit/audit.py --strict <path>           # exit 1 if anything is flagged

Every finding is a SUSPECT with a code, not a verdict: open the line, decide, and fix or say why it is safe. Each code
names the incident that earned it. Exit 0 unless --strict and something was flagged; exit 2 on a bad argument.
"""
from __future__ import annotations

import argparse
import ast
import re
import subprocess
import sys
from pathlib import Path

WINDOW = 12   # lines around a write_text in which a hash marks it as a CRLF suspect

CHECKS: list[tuple[str, re.Pattern[str], str]] = [
    ("W-ENV", re.compile(r"[(,]\s*env\s*=\s*(\{|dict\()(?!.*os\.environ)"),
     ("child process gets a hand-built env: on Windows it lacks SYSTEMROOT/PYTHONUTF8/PATHEXT (tv-blend test_cli, "
      "2026-10-13); extend os.environ instead of replacing it")),
    ("W-POSIXPATH", re.compile(r"""["'](/usr/bin|/bin|/tmp|/dev/null)\b"""),
     "a POSIX-only path"),
    ("W-ISATTY", re.compile(r"\.isatty\(\)"),
     ("isatty() is True for the NUL device on Windows; a script with `< NUL` passes as a person (tv-forge E68). "
      "Never authorise on it alone")),
    ("W-CTYPES", re.compile(r"\b(windll|WinDLL|kernel32|psapi)\b"),
     ("ctypes Win32 call: set .restype/.argtypes for HANDLE-sized values or 64-bit handles are cut to 32 bits "
      "(tv-lens E22 peak_mb read None)")),
    ("W-SOCKETGUARD", re.compile(r"(socket\.socket|socket\.create_connection|socket\.socketpair)\s*=|"
                                 r"setattr\(\s*socket\s*,"),
     ("a network guard that replaces socket functions also blocks asyncio's loopback socketpair on Windows "
      "(tv-lens E22); allow AF_INET loopback or patch connect, not socket()")),
    ("W-POSIXMOD", re.compile(r"^\s*(import|from)\s+(fcntl|termios|pwd|grp|resource|tty)\b|os\.fork\(|"
                              r"signal\.SIG(KILL|HUP|ALRM|USR1|USR2)\b|os\.(getuid|geteuid|chown)\("),
     "a POSIX-only module or call"),
    ("W-ENCODING", re.compile(r"\b(read_text|write_text)\(\s*\)|"
                              r"\bopen\((?![^)]*(\bencoding\b|[\"'][rwax+]*b[rwax+]*[\"']))[^)]*\)"),
     "text I/O without encoding= uses cp1252 on Windows"),
    ("W-SLASH", re.compile(r"assert\b.*\bstr\([^)]*\).*[\"'][\w.\-]+/[\w.\-]+|"
                           r"assert\b.*[\"'][\w.\-]+/[\w.\-]+[\"'].*\bstr\("),
     ("an assertion compares str(path) with a '/'-joined literal; Windows prints backslashes (tv-lens E22). "
      "Compare Path objects or .as_posix()")),
]
BYTESY = re.compile(r"""\bb["'][^"']*\\n|read_bytes\(\)""")   # the file's BYTES are compared or re-read
WRITE_TEXT = re.compile(r"\.write_text\(")
MAIN = re.compile(r"""^if __name__ == ["']__main__["']|^def main\(""", re.MULTILINE)
ENTRY_NAMES = {"__main__.py", "cli.py"}
# A file that already carries the known fix for a code is not flagged for it again (proven on tv-lens/tv-forge:
# the pre-fix cloud branch flags E22/E68's sites, main after the fixes does not).
FIXED: dict[str, re.Pattern[str]] = {
    "W-CTYPES": re.compile(r"\.restype\s*="),
    "W-ISATTY": re.compile(r"GetConsoleMode|GetFileType"),
    "W-SOCKETGUARD": re.compile(r"127\.0\.0\.1|::1|loopback"),
}
WIN_OK = "# win-ok:"   # a reviewed line: `# win-ok: <why it is safe>` silences every code on that line
PRINTS = re.compile(r"\bprint\(|sys\.stdout\.write\(")


def scan_text(path: str, text: str) -> list[tuple[str, int, str, str]]:
    found: list[tuple[str, int, str, str]] = []
    lines = text.splitlines()
    fixed = {name for name, rx in FIXED.items() if rx.search(text)}
    for i, ln in enumerate(lines, 1):
        if WIN_OK in ln:
            continue
        code = ln.split("#", 1)[0] if "#" in ln and not ln.lstrip().startswith(("'", '"')) else ln
        for name, rx, why in CHECKS:
            if name not in fixed and rx.search(code):
                found.append((path, i, name, why))
        if WRITE_TEXT.search(code):
            near = "\n".join(lines[max(0, i - 1 - WINDOW): i + WINDOW])
            if BYTESY.search(near) and "newline=" not in code:
                found.append((path, i, "W-CRLF", ("write_text near a bytes read or b'..\\n' literal: Windows stores "
                              "\\n as \\r\\n, so the bytes on disk are not the bytes meant (tv-blend E6); use "
                              "write_bytes or newline=''")))
    entry = Path(path).name in ENTRY_NAMES or "argparse" in text   # a command line, not a module's selftest
    if entry and MAIN.search(text) and PRINTS.search(text) and "reconfigure" not in text:
        m = MAIN.search(text)
        line = text[: m.start()].count("\n") + 1 if m else 1
        found.append((path, line, "W-CP1252", ("a command line that prints without sys.stdout.reconfigure: a pipe "
                      "on Windows is cp1252 and one non-ASCII character crashes it after the output (tv-blend E5); "
                      "use reconfigure(errors='backslashreplace') like screener/cli.py")))
    waived = {i for i, ln in enumerate(lines, 1) if WIN_OK in ln}
    return found + [x for x in _tree_suspects(path, text) if x[1] not in waived]


DELETES = {"unlink", "remove", "rename", "replace", "rmtree"}
OPENDEL_WHY = ("deletes or renames a file while a handle may still be open: Windows refuses (tv-harvest "
               "columnar._Rows, fixed 7626e1b by closing first)")
RENAME_WHY = ("os.rename / Path.rename fail on Windows when the target exists (POSIX replaces); use replace, or "
              "`# win-ok:` if failing is the point")
PREFIX_GLOB_WHY = ("a name-prefix glob ignores case on Windows ('f*' matched F.parquet, tv-harvest test_mirror); "
                   "pass case_sensitive=True")
TWIN_GLOB_WHY = ("two globs differing only by case list each file twice on Windows (tv-lens hub/memory.py */errata.md "
                 "+ */ERRATA.md, proven 2026-10-13); use one glob")


def _tail(call: ast.Call) -> str:
    f = call.func
    return f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else ""


def _target(call: ast.Call) -> str:
    """The path a call acts on, as source text: p for p.open("a") / p.unlink() / p.replace(q); x for open(x) /
    gzip.open(x) / os.remove(x)."""
    f, first = call.func, call.args[0] if call.args else None
    if _tail(call) == "open":
        if first is not None and not (isinstance(first, ast.Constant) and isinstance(first.value, str)
                                      and isinstance(f, ast.Attribute)):
            return ast.unparse(first)
        return ast.unparse(f.value) if isinstance(f, ast.Attribute) else ""
    if isinstance(f, ast.Attribute) and not (isinstance(f.value, ast.Name) and f.value.id in ("os", "shutil")):
        return ast.unparse(f.value)
    return ast.unparse(first) if first is not None else ""


def _tree_suspects(path: str, text: str) -> list[tuple[str, int, str, str]]:
    """The three codes that need the syntax tree, not a line: W-OPENDEL, W-GLOBCASE, W-RENAME (max-a1, 2026-10-13)."""
    try:
        tree = ast.parse(text.lstrip("\ufeff"))   # several tools/*.py start with a BOM
    except SyntaxError:
        return []
    out: set[tuple[str, int, str, str]] = set()
    # W-OPENDEL needs the SAME path opened and then deleted with no close() between (first drafts flagged any delete
    # near any open: 4 false alarms in tv-harvest, before and after its fix alike)
    with_calls = {id(i.context_expr) for n in ast.walk(tree) if isinstance(n, (ast.With, ast.AsyncWith)) for i in n.items}
    scopes = [[s for s in tree.body if not isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]]
    scopes += [n.body for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    for body in scopes:   # an open() outside `with`, then a delete of that path before any close()
        calls = sorted((c for s in body for c in ast.walk(s) if isinstance(c, ast.Call)), key=lambda c: c.lineno)
        for o in (c for c in calls if _tail(c) == "open" and id(c) not in with_calls):
            for c in (c for c in calls if c.lineno > o.lineno):
                if _tail(c) == "close":
                    break
                if _tail(c) in DELETES and _target(c) == _target(o):
                    out.add((path, c.lineno, "W-OPENDEL", OPENDEL_WHY))
    for n in ast.walk(tree):   # a delete of the opened path inside `with open(...)`
        if isinstance(n, (ast.With, ast.AsyncWith)):
            opened = {_target(i.context_expr) for i in n.items
                      if isinstance(i.context_expr, ast.Call) and _tail(i.context_expr) == "open"}
            out.update((path, c.lineno, "W-OPENDEL", OPENDEL_WHY) for s in n.body for c in ast.walk(s)
                       if isinstance(c, ast.Call) and _tail(c) in DELETES and _target(c) in opened)
    spellings: dict[str, dict[str, list[int]]] = {}
    for c in (n for n in ast.walk(tree) if isinstance(n, ast.Call)):
        # os.rename(a, b) and Path.rename(b) both raise on Windows when b exists; df.rename(columns=...) is not a file
        if _tail(c) == "rename" and isinstance(c.func, ast.Attribute) and (
                getattr(c.func.value, "id", "") == "os" or (len(c.args) == 1 and not c.keywords)):
            out.add((path, c.lineno, "W-RENAME", RENAME_WHY))
        if _tail(c) in ("glob", "rglob") and c.args and isinstance(c.args[0], ast.Constant) \
                and not any(k.arg == "case_sensitive" for k in c.keywords):
            pat = str(c.args[0].value)
            spellings.setdefault(pat.lower(), {}).setdefault(pat, []).append(c.lineno)
            last = pat.rsplit("/", 1)[-1]
            if "*" in last and re.search(r"[A-Za-z]", re.split(r"[*?\[]", last)[0]):
                out.add((path, c.lineno, "W-GLOBCASE", PREFIX_GLOB_WHY))
    out.update((path, ln, "W-GLOBCASE", TWIN_GLOB_WHY)
               for sp in spellings.values() if len(sp) > 1 for lines in sp.values() for ln in lines)
    return sorted(out, key=lambda x: (x[1], x[2]))


def files_from(args: list[str], diff: str | None) -> list[Path]:
    if diff:
        git = subprocess.run(["git", "diff", "--name-only", "--diff-filter=AM", f"{diff}...HEAD"],
                             capture_output=True, text=True, encoding="utf-8", check=False)
        if git.returncode != 0:
            raise SystemExit(f"BAD_REF: {git.stderr.strip()}")
        return [Path(f) for f in git.stdout.split() if f.endswith(".py") and Path(f).exists()]
    out: list[Path] = []
    for a in args:
        p = Path(a)
        out += sorted(p.rglob("*.py")) if p.is_dir() else [p]
    return [f for f in out if not any(part in {".venv", "venv", "node_modules", "__pycache__", ".git"}
                                      for part in f.parts)]


def _selftest() -> bool:
    """Planted Windows traps in synthetic source and one temp folder; reads and writes nothing else."""
    import contextlib
    import io
    import shutil
    import tempfile

    def codes(src: str, name: str = "mod.py") -> set[str]:
        return {x[2] for x in scan_text(name, src)}
    ok: dict[str, bool] = {}
    # fixture lines below are strings, marked win-ok so auditing this file does not flag its own fixtures
    ok["planted hand-built env= is W-ENV"] = "W-ENV" in codes("subprocess.run(c, env={'A': '1'})\n")  # win-ok: fixture
    ok["env extending os.environ passes"] = codes("subprocess.run(c, env={**os.environ, 'A': '1'})\n") == set()
    ok["planted read_text() is W-ENCODING"] = "W-ENCODING" in codes("t = p.read_text()\n")  # win-ok: fixture
    ok["read_text(encoding=) passes"] = codes("t = p.read_text(encoding='utf-8')\n") == set()
    ok["planted os.rename is W-RENAME, os.replace passes"] = (
        codes("import os\nos.rename(a, b)\n") == {"W-RENAME"} and codes("import os\nos.replace(a, b)\n") == set())
    ok["planted open-then-unlink is W-OPENDEL, with-block fix passes"] = (
        "W-OPENDEL" in codes("f = open(p, 'rb')\nf.read()\np.unlink()\n")
        and "W-OPENDEL" not in codes("with open(p, 'rb') as f:\n    f.read()\np.unlink()\n"))
    ok["win-ok waiver silences a line"] = codes("t = p.read_text()  # win-ok: test\n") == set()
    cli = "import argparse\ndef main():\n    print('x')\n"
    ok["CLI printing without reconfigure is W-CP1252"] = (
        "W-CP1252" in codes(cli, "cli.py") and "W-CP1252" not in codes(cli + "sys.stdout.reconfigure()\n", "cli.py"))
    tmp = tempfile.mkdtemp(prefix="wpa_selftest_")
    try:
        d = Path(tmp)
        (d / "bad.py").write_text("t = p.read_text()\n", encoding="utf-8")  # win-ok: fixture
        (d / "good.py").write_text("t = p.read_text(encoding='utf-8')\n", encoding="utf-8")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            strict_rc = main(["--strict", tmp])
            plain_rc = main([tmp])
            only_rc = main(["--strict", "--only", "W-CRLF", tmp])
        out = buf.getvalue()
        ok["folder run: --strict exits 1, plain 0, --only filters"] = (
            strict_rc == 1 and plain_rc == 0 and only_rc == 0 and "bad.py:1: W-ENCODING" in out
            and "good.py" not in out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list[str] | None = None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    if argv and argv[0] == "--selftest":
        return 0 if _selftest() else 1
    for stream in (sys.stdout, sys.stderr):    # practise what it preaches (W-CP1252)
        reconf = getattr(stream, "reconfigure", None)
        if reconf is not None:
            reconf(errors="backslashreplace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--diff", help="scan only .py files added or modified since this git ref")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--only", help="comma-separated codes to report (e.g. W-CRLF,W-CP1252)")
    a = ap.parse_args(argv)
    if not a.paths and not a.diff:
        ap.print_usage()
        return 2
    only = set(a.only.split(",")) if a.only else None
    found = []
    for f in files_from(a.paths, a.diff):
        try:
            text = f.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as e:
            print(f"{f}: UNREADABLE {type(e).__name__}")
            continue
        found += [x for x in scan_text(str(f), text) if only is None or x[2] in only]
    for path, line, name, why in found:
        print(f"{path}:{line}: {name} {why}")
    counts: dict[str, int] = {}
    for x in found:
        counts[x[2]] = counts.get(x[2], 0) + 1
    print("SUMMARY: " + (", ".join(f"{k} {v}" for k, v in sorted(counts.items())) if counts else "nothing flagged"))
    return 1 if (a.strict and found) else 0


if __name__ == "__main__":
    sys.exit(main())
