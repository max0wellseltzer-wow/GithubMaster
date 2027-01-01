"""winlint: Windows-only bugs found by reading the code, on any OS, before a Windows run finds them.

Today's lesson: CI could not run, the cloud is Linux, and Max's PC is Windows: ten Windows-only failures reached
him, fixed one by one in PRs 6, 39, 40 and 51. Most were one of a few shapes, and a shape can be read from the
source. Each rule below names the fix it was learned from (bench/seven/winlint_backtest.py replays them):

 W00 not-read      a file Python cannot parse: nothing in it was checked, so it is never called clean (class)
 W01 open-text     open() in text mode with no encoding=: Windows reads and writes cp1252         (PR 51 tests)
 W02 proc-text     subprocess text=True / universal_newlines with no encoding=: output read as cp1252 (PR 6)
 W03 devnull       the string "/dev/null": use os.devnull                                          (PR 51)
 W04 tmp           a "/tmp" path: use tempfile                                                     (class)
 W05 relpath-key   os.path.relpath(...) kept as a key or compared: "\\" on Windows; .replace(os.sep, "/") (PR 51)
 W06 neg-time      gmtime/localtime/fromtimestamp of a subtraction: Windows refuses times before 1970 (PR 39)
 W07 posix-only    fcntl, pwd, grp, termios, resource, os.fork/getuid/setsid/killpg, SIGKILL/SIGHUP/SIGUSR*
                   outside an `os.name`/`sys.platform` test or an ImportError/AttributeError guard   (class)
 W08 rename        os.rename: fails on Windows when the target exists; os.replace does not          (class)
 W09 quote-shell   shlex.quote in a module that runs shell=True: cmd.exe ignores single quotes      (PR 40)
 W10 shebang       a script made executable (chmod +x / S_IEXEC): Windows runs no shebang          (PR 39)
 W11 path-in-text  a path pasted into a quoted string (= "{root}"): C:\\Users reads as escapes      (PR 51)

    deck winlint [PATHS...] [--rule W01,W05] [--count]     findings, one per line (exit 1 when any)
    deck winlint cmd "BASH LINE"                            the line as Windows PowerShell 5.1 accepts it
A line ending in `# winlint: ok` is skipped (say why after it).
"""
import ast
import os
import re
import sys

RULES = {
    "W00": "not checked: Python cannot parse this file",
    "W01": "open() in text mode without encoding=",
    "W02": "subprocess text mode without encoding=",
    "W03": '"/dev/null": use os.devnull',
    "W04": '"/tmp" path: use tempfile',
    "W05": "os.path.relpath kept without .replace(os.sep, '/')",
    "W06": "time from a subtraction: clamp at 0 (Windows refuses negative times)",
    "W07": "POSIX-only call outside an os.name / ImportError guard",
    "W08": "os.rename: use os.replace (Windows refuses an existing target)",
    "W09": "shlex.quote with shell=True: cmd.exe ignores single quotes",
    "W10": "made executable: Windows runs no shebang",
    "W11": "path in a quoted string: backslashes read as escapes",
}
POSIX_MODS = {"fcntl", "pwd", "grp", "termios", "resource", "tty", "pty"}
POSIX_OS = {"fork", "getuid", "geteuid", "getgid", "setsid", "killpg", "getpgid", "setpgrp", "nice", "mkfifo"}
POSIX_SIG = {"SIGKILL", "SIGHUP", "SIGUSR1", "SIGUSR2", "SIGALRM", "SIGCHLD", "SIGPIPE", "SIGQUIT", "SIGSTOP"}
PATHY = re.compile(r"(path|root|dir|cwd|home|tmp|file|repo|folder)", re.I)
TIME_FNS = {"gmtime", "localtime", "fromtimestamp", "utcfromtimestamp"}
PROC_FNS = {"run", "Popen", "check_output", "check_call", "call"}
SKIP_DIRS = {".git", "__pycache__", "node_modules", "archived", "build", "dist", ".venv", "venv", "_runs"}


def _name(n) -> str:
    """Dotted name of a call target: os.path.relpath, subprocess.run, open."""
    if isinstance(n, ast.Name):
        return n.id
    if isinstance(n, ast.Attribute):
        base = _name(n.value)
        return f"{base}.{n.attr}" if base else n.attr
    return ""


def _kw(call: ast.Call, key: str):
    return next((k.value for k in call.keywords if k.arg == key), None)


def _true(v) -> bool:
    return isinstance(v, ast.Constant) and v.value is True


def _guarded(stack: list) -> bool:
    """Inside `if os.name ...` / `sys.platform ...` / `hasattr(...)`, or a try that catches ImportError/AttributeError."""
    for n in stack:
        if isinstance(n, (ast.If, ast.IfExp)):
            src = ast.dump(n.test)
            if "'name'" in src and "'os'" in src or "platform" in src or "hasattr" in src:
                return True
        if isinstance(n, ast.Try):
            for h in n.handlers:
                names = {_name(t) for t in (h.type.elts if isinstance(h.type, ast.Tuple) else [h.type])} if h.type else {""}
                if names & {"ImportError", "ModuleNotFoundError", "AttributeError", "", "Exception", "OSError"}:
                    return True
    return False


class _Walk(ast.NodeVisitor):
    def __init__(self, shell_module: bool, posix_names: set = frozenset()):
        self.out, self.stack, self.parent, self.shell_module = [], [], {}, shell_module
        self.posix_names = posix_names  # names assigned from x.replace(...) / x.as_posix(): already made safe

    def generic_visit(self, node):
        self.stack.append(node)
        for child in ast.iter_child_nodes(node):
            self.parent[child] = node
            self.visit(child)
        self.stack.pop()

    def hit(self, node, rule):
        self.out.append((node.lineno, rule))

    def visit_Call(self, n: ast.Call):
        name = _name(n.func)
        last = name.rsplit(".", 1)[-1]
        if name in ("open", "io.open", "codecs.open") or (last == "open" and name.endswith(("Path.open", "p.open"))):
            mode = n.args[1] if len(n.args) > 1 else _kw(n, "mode")
            binary = isinstance(mode, ast.Constant) and isinstance(mode.value, str) and "b" in mode.value
            if not binary and _kw(n, "encoding") is None and not (len(n.args) > 3):
                self.hit(n, "W01")
        if last in PROC_FNS and name.startswith(("subprocess.", "sp.")) or name in PROC_FNS and name != "call":
            if (_true(_kw(n, "text")) or _true(_kw(n, "universal_newlines"))) and _kw(n, "encoding") is None:
                self.hit(n, "W02")
            first = n.args[0] if n.args else None
            if isinstance(first, ast.List) and first.elts and isinstance(first.elts[0], ast.Constant) \
                    and str(first.elts[0].value).endswith((".py", ".sh")):
                self.hit(n, "W10")
        if name == "os.path.relpath":
            up = self.parent.get(n)
            fixed = isinstance(up, ast.Attribute) and up.attr in ("replace", "as_posix")
            used_as_path = isinstance(up, ast.Call) and _name(up.func).startswith(("os.path.", "open", "os."))
            if not fixed and not used_as_path:
                self.hit(n, "W05")
        if last in TIME_FNS and n.args and isinstance(n.args[0], ast.BinOp) and isinstance(n.args[0].op, ast.Sub):
            self.hit(n, "W06")
        if name.startswith("os.") and last in POSIX_OS and not _guarded(self.stack):
            self.hit(n, "W07")
        if name == "os.rename":
            self.hit(n, "W08")
        if name in ("shlex.quote", "quote") and self.shell_module and not _guarded(self.stack):
            self.hit(n, "W09")
        if name == "os.chmod" and len(n.args) > 1 and ("S_IEXEC" in ast.dump(n.args[1]) or "S_IXUSR" in ast.dump(n.args[1])
                                                        or _octal_exec(n.args[1])) and not _guarded(self.stack):
            self.hit(n, "W10")
        self.generic_visit(n)

    def visit_Attribute(self, n: ast.Attribute):
        if _name(n.value) == "signal" and n.attr in POSIX_SIG and not _guarded(self.stack):
            self.hit(n, "W07")
        self.generic_visit(n)

    def visit_Import(self, n):
        if any(a.name.split(".")[0] in POSIX_MODS for a in n.names) and not _guarded(self.stack):
            self.hit(n, "W07")
        self.generic_visit(n)

    def visit_ImportFrom(self, n):
        if (n.module or "").split(".")[0] in POSIX_MODS and not _guarded(self.stack):
            self.hit(n, "W07")
        self.generic_visit(n)

    def visit_Constant(self, n: ast.Constant):
        if isinstance(n.value, str):
            if n.value.strip() == "/dev/null":  # winlint: ok, the rule's own pattern
                self.hit(n, "W03")
            up = self.parent.get(n)
            if re.match(r"^/tmp(/|$)", n.value) and isinstance(up, ast.Call) and \
                    _name(up.func).split(".")[0] in ("open", "os", "shutil", "pathlib", "Path", "subprocess", "glob"):
                self.hit(n, "W04")
        self.generic_visit(n)

    def visit_JoinedStr(self, n: ast.JoinedStr):
        parts = n.values
        for a, b in zip(parts, parts[1:]):
            if isinstance(a, ast.Constant) and isinstance(a.value, str) and re.search(r'=\s*"$', a.value) \
                    and isinstance(b, ast.FormattedValue) and PATHY.search(_name(b.value) or "") \
                    and "replace" not in ast.dump(b.value) and _name(b.value) not in self.posix_names:
                self.hit(n, "W11")
        self.generic_visit(n)


def _octal_exec(v) -> bool:
    return isinstance(v, ast.Constant) and isinstance(v.value, int) and bool(v.value & 0o111)


def lint_source(src: str, path: str = "<src>") -> list:
    """[(line, rule)] for one file's text, skipping lines that end in `# winlint: ok`."""
    try:
        tree = ast.parse(src, path)
    except (SyntaxError, ValueError) as err:  # ValueError: a null byte, on Pythons before 3.12
        return [(getattr(err, "lineno", None) or 1, "W00")]
    shell = "shell=True" in src
    safe = {t.id for n in ast.walk(tree) if isinstance(n, ast.Assign) and re.search(r"'(replace|as_posix)'", ast.dump(n.value))
            for t in n.targets if isinstance(t, ast.Name)}
    w = _Walk(shell, safe)
    w.visit(tree)
    lines = src.splitlines()
    ok = {i + 1 for i, ln in enumerate(lines) if "winlint: ok" in ln}
    return sorted({(ln, r) for ln, r in w.out if ln not in ok})


def files(paths: list):
    for p in paths or ["."]:
        if os.path.isfile(p):
            yield p
            continue
        for d, subs, fs in os.walk(p):
            subs[:] = sorted(s for s in subs if s not in SKIP_DIRS and not s.startswith("."))
            for f in sorted(fs):
                if f.endswith(".py"):
                    yield os.path.join(d, f)


def lint(paths: list, rules: set | None = None) -> list:
    out = []
    for f in files(paths):
        with open(f, encoding="utf-8", errors="replace") as fh:
            for ln, r in lint_source(fh.read(), f):
                if not rules or r in rules or r == "W00":  # an unread file has no answer for any rule
                    out.append((f.replace(os.sep, "/"), ln, r))
    return out


# ---------------- commands for Max's shell ----------------

def ps(cmd: str) -> str:
    """A bash line as Windows PowerShell 5.1 runs it: `a && b` -> `a; if ($?) { b }`, `a || b` ->
    `a; if (-not $?) { b }`, `export K=V` / `K=V cmd` -> `$env:K = "V"`, `\\` line joins folded, ~/ -> $HOME/."""
    cmd = re.sub(r"\\\s*\n\s*", " ", cmd.strip())
    cmd = re.sub(r"(?<![\w/])~/", "$HOME/", cmd)
    out = []
    for seg in re.split(r"\s*(&&|\|\||;)\s*", cmd):
        if seg in ("&&", "||", ";"):
            out.append(seg)
            continue
        m = re.fullmatch(r"(?:export\s+)?([A-Za-z_]\w*)=(\S*)(?:\s+(.*))?", seg)
        if m:
            val = m.group(2).strip("\"'")
            seg = f'$env:{m.group(1)} = "{val}"' + (f"; {m.group(3)}" if m.group(3) else "")
        seg = re.sub(r"^rm -rf? (.+)$", r"Remove-Item -Recurse -Force \1", seg)
        out.append(seg)
    text, i = out[0] if out else "", 1
    while i < len(out):
        op, nxt = out[i], out[i + 1] if i + 1 < len(out) else ""
        text = (f"{text}; if ($?) {{ {nxt} }}" if op == "&&" else f"{text}; if (-not $?) {{ {nxt} }}" if op == "||"
                else f"{text}; {nxt}")
        i += 2
    return text


def main(a: list) -> int:
    if a[:1] == ["cmd"]:
        print(ps(" ".join(a[1:])))
        return 0
    from deck.base.args import boolean, flag
    rules = set((flag(a, "--rule") or "").replace(" ", "").split(",")) - {""}
    count = boolean(a, "--count")
    found = lint(a, rules)
    if count:
        tally = {}
        for _, _, r in found:
            tally[r] = tally.get(r, 0) + 1
        for r in sorted(tally):
            print(f"{r} {tally[r]:>4}  {RULES[r]}")
        print(f"total {len(found)}")
    else:
        for f, ln, r in found:
            print(f"{f}:{ln}: {r} {RULES[r]}")
        print(f"winlint: {len(found)} finding(s)" if found else "winlint: clean")
    sys.stdout.flush()
    return 1 if found else 0
