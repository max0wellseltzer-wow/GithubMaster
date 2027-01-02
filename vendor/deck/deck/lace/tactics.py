"""tactics: the model names a change to Python code, an engine performs it (no hook handlers; cli only).

A rename across 5 files costs the model a Grep, a Read per file and an Edit per site: many turns, and every site's
old and new text written out as output. Here the model writes one line and code does the rest:

    deck lace tactics rename OLD NEW [--scope GLOB...] [--dry] [--strings]
    deck lace tactics add-param FUNC NAME=DEFAULT [--scope GLOB...] [--dry]
    deck lace tactics drop-import NAME [--scope GLOB...] [--dry]

Source: proof-assistant tactics (Coq/Lean: `rewrite`, `intro`): the user names the step, the engine does it and
checks it. Here the check is that every changed file still compiles.

rename touches only NAME tokens equal to OLD (stdlib tokenize), so strings and comments stay as they are unless
--strings. Attribute names (`obj.OLD`) are NAME tokens too and are renamed. add-param adds a keyword parameter with
a default to `def FUNC` (or `def Class.FUNC`); callers need no change. drop-import removes `import NAME` /
`from X import NAME` only where NAME is no longer used in that file.

Scope: every tracked *.py of the git repo of the current folder, or the files matching --scope (globs on the path
from the repo top, or plain paths). Non-Python files are refused.
Safety: files are written atomically, then each changed file is compiled; if any fails, every file goes back.
Files that did not compile before are left alone. Escape: --dry prints what would change and writes nothing.
Risk: rename is by name, not by binding: two different things with one name are both renamed (use --scope).
"""
import ast
import fnmatch
import io
import keyword
import os
import py_compile
import re
import subprocess
import tempfile
import tokenize

from . import common

NAME = "tactics"
ABOUT = "rename, add-param, drop-import across Python files in one command, compile-checked, rolled back on error"
USAGE = ("usage: deck lace tactics rename OLD NEW [--scope GLOB...] [--dry] [--strings]\n"
         "       deck lace tactics add-param FUNC NAME=DEFAULT [--scope GLOB...] [--dry]\n"
         "       deck lace tactics drop-import NAME [--scope GLOB...] [--dry]")


class Refuse(Exception):
    pass


# ---- files ----

def scope_files(cwd: str, scope: list) -> tuple:
    """(top, [abs .py paths]). Raises Refuse for a non-Python file named outright or outside git."""
    top = common.root(cwd)
    if not top:
        raise Refuse("not inside a git repo")
    try:  # a slow or failed git is an error, not "no files": that read as "nothing to change" on a loaded PC
        p = subprocess.run(["git", "-C", top, "ls-files", "-z", "--", "*.py"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=120)
    except (OSError, subprocess.SubprocessError) as e:
        raise Refuse(f"git ls-files failed: {e}") from e
    if p.returncode != 0:
        raise Refuse(f"git ls-files failed: {p.stderr.strip()[:200]}")
    tracked = [ln for ln in p.stdout.split("\0") if ln]
    if not scope:
        return top, [os.path.join(top, r) for r in tracked]
    pats = []
    for s in scope:
        if any(c in s for c in "*?["):
            pats.append(s.replace("\\", "/"))
            continue
        a = s if os.path.isabs(s) else os.path.join(cwd, s)
        rel = os.path.relpath(a, top).replace("\\", "/")
        if os.path.isdir(a):
            pats.append(rel.rstrip("/") + "/*" if rel != "." else "*")
        elif not s.endswith(".py"):
            raise Refuse(f"{s} is not a Python file (tactics work on .py only)")
        else:
            pats.append(rel)
    return top, [os.path.join(top, r) for r in tracked if any(fnmatch.fnmatch(r, p) for p in pats)]


def _read(fp: str) -> tuple:
    with open(fp, "rb") as f:
        raw = f.read()
    enc, _ = tokenize.detect_encoding(io.BytesIO(raw).readline)
    return raw, raw.decode(enc), enc


def _compiles(text: str, fp: str) -> bool:
    try:
        compile(text, fp, "exec", dont_inherit=True)
        return True
    except (SyntaxError, ValueError):
        return False


def _put(fp: str, data: bytes) -> None:
    tmp = fp + f".{os.getpid()}.tactics.tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    try:
        os.chmod(tmp, os.stat(fp).st_mode & 0o7777)
    except OSError:
        pass
    os.replace(tmp, fp)


def commit(changes: dict) -> str:
    """changes: {fp: (old_bytes, new_bytes)}. Write all, compile each; on any failure put every file back.
    Returns "" or the failure."""
    done = []
    try:
        for fp, (_, new) in changes.items():
            _put(fp, new)
            done.append(fp)
        with tempfile.TemporaryDirectory() as td:
            for i, fp in enumerate(done):
                py_compile.compile(fp, cfile=os.path.join(td, f"{i}.pyc"), doraise=True)
        return ""
    except (py_compile.PyCompileError, OSError) as e:
        for fp in done:
            try:
                _put(fp, changes[fp][0])
            except OSError:
                pass
        msg = e.msg if isinstance(e, py_compile.PyCompileError) else str(e)
        return " ".join(str(msg).split())[:300]


def _offsets(text: str) -> list:
    starts, n = [0], 0
    for ln in io.StringIO(text, newline="").readlines():
        n += len(ln)
        starts.append(n)
    return starts


def _splice(text: str, edits: list) -> str:
    """edits: [(start, end, replacement)] by char offset, non-overlapping."""
    for a, b, r in sorted(edits, reverse=True):
        text = text[:a] + r + text[b:]
    return text


def _rel(top: str, fp: str) -> str:
    return os.path.relpath(fp, top).replace("\\", "/")


def _report(verb: str, changes: dict, sites: int, top: str, dry: bool) -> int:
    nf = len(changes)
    if not changes:
        print(f"{verb}: nothing to change")
        return 1
    if dry:
        print(f"would {verb}: {sites} site{'s' * (sites != 1)} in {nf} file{'s' * (nf != 1)}: "
              + ", ".join(_rel(top, f) for f in list(changes)[:12]) + (" …" if nf > 12 else ""))
        return 0
    err = commit(changes)
    if err:
        print(f"{verb}: rolled back all {nf} files, a changed file did not compile: {err} (nothing was changed)")
        return 1
    print(f"{verb}: {sites} site{'s' * (sites != 1)} in {nf} file{'s' * (nf != 1)}")
    return 0


# ---- rename ----

def _word_sub(s: str, old: str, new: str) -> tuple:
    return re.subn(rf"(?<![\w]){re.escape(old)}(?![\w])", new, s)


def rename_text(text: str, old: str, new: str, strings: bool = False) -> tuple:
    starts = _offsets(text)
    edits, n = [], 0
    words = {tokenize.STRING, tokenize.COMMENT}
    for k in ("FSTRING_MIDDLE", "TSTRING_MIDDLE"):
        if hasattr(tokenize, k):
            words.add(getattr(tokenize, k))
    for t in tokenize.generate_tokens(io.StringIO(text, newline="").readline):
        a = starts[t.start[0] - 1] + t.start[1]
        b = starts[t.end[0] - 1] + t.end[1]
        if t.type == tokenize.NAME and t.string == old:
            edits.append((a, b, new))
            n += 1
        elif strings and t.type in words and old in t.string:
            s, k = _word_sub(text[a:b], old, new)
            if k:
                edits.append((a, b, s))
                n += k
    return _splice(text, edits), n


def rename(old: str, new: str, cwd: str, scope: list, dry: bool, strings: bool) -> int:
    for w in (old, new):
        if not w.isidentifier() or keyword.iskeyword(w):
            raise Refuse(f"{w!r} is not a Python identifier")
    top, files = scope_files(cwd, scope)
    changes, sites, skipped, clash = {}, 0, [], []
    for fp in files:
        try:
            raw, text, enc = _read(fp)
        except (OSError, SyntaxError, UnicodeDecodeError):
            continue
        if old not in text:
            continue
        if not _compiles(text, fp):
            skipped.append(_rel(top, fp))
            continue
        try:
            after, n = rename_text(text, old, new, strings)
        except (tokenize.TokenError, SyntaxError):
            skipped.append(_rel(top, fp))
            continue
        if n:
            if re.search(rf"(?<![\w]){re.escape(new)}(?![\w])", text):
                clash.append(_rel(top, fp))
            changes[fp] = (raw, after.encode(enc))
            sites += n
    if skipped:
        print(f"skipped (did not compile before): {', '.join(skipped[:8])}")
    if clash:
        print(f"note: {new} was already used in {', '.join(clash[:8])}")
    return _report(f"renamed {old}->{new}", changes, sites, top, dry)


# ---- add-param ----

def _char(starts: list, text: str, line: int, col: int) -> int:
    """ast's (line, utf-8 byte col) -> char offset."""
    s = starts[line - 1]
    ln = text[s:starts[line]] if line < len(starts) else text[s:]
    return s + len(ln.encode("utf-8")[:col].decode("utf-8", "replace"))


def _end(starts, text, node) -> int:
    return _char(starts, text, node.end_lineno, node.end_col_offset)


def _defs(tree, func: str) -> list:
    cls, _, name = func.rpartition(".")
    out = []

    def walk(node, owner):
        for ch in ast.iter_child_nodes(node):
            if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef)) and ch.name == name and \
                    (not cls or owner == cls):
                out.append(ch)
            walk(ch, ch.name if isinstance(ch, ast.ClassDef) else owner)
    walk(tree, "")
    return out


def _insert_at(text: str, starts: list, fn) -> tuple:
    """(offset, text before, text after) of where a new keyword param goes in `fn`'s signature."""
    a = fn.args
    if a.kwarg is not None:
        at = _char(starts, text, a.kwarg.lineno, a.kwarg.col_offset)
        return text.rindex("**", 0, at), "", ", "
    last = None
    if a.kwonlyargs:
        last = a.kw_defaults[-1] or a.kwonlyargs[-1]
    elif a.vararg is not None:
        last = a.vararg
    elif a.args:
        last = a.defaults[-1] if a.defaults else a.args[-1]
    if last is not None:
        return _end(starts, text, last), ", ", ""
    if a.posonlyargs:
        end = _end(starts, text, a.defaults[-1] if a.defaults else a.posonlyargs[-1])
        return text.index("/", end) + 1, ", ", ""
    head = _char(starts, text, fn.lineno, fn.col_offset)
    return text.index("(", text.index(fn.name, head)) + 1, "", ""


def add_param(func: str, spec: str, cwd: str, scope: list, dry: bool) -> int:
    name, eq, default = spec.partition("=")
    name, default = name.strip(), default.strip()
    if not eq or not default or not name.isidentifier() or keyword.iskeyword(name):
        raise Refuse(f"{spec!r}: give NAME=DEFAULT")
    try:
        ast.parse(f"def _({name}={default}): pass")
    except SyntaxError:
        raise Refuse(f"{default!r} is not a Python expression")
    top, files = scope_files(cwd, scope)
    bare = func.rpartition(".")[2]
    changes, sites, has = {}, 0, []
    for fp in files:
        try:
            raw, text, enc = _read(fp)
        except (OSError, SyntaxError, UnicodeDecodeError):
            continue
        if bare not in text:
            continue
        try:
            tree = ast.parse(text)
        except (SyntaxError, ValueError):
            continue
        starts, edits = _offsets(text), []
        for fn in _defs(tree, func):
            a = fn.args
            if name in {x.arg for x in a.posonlyargs + a.args + a.kwonlyargs} | \
                    {x.arg for x in (a.vararg, a.kwarg) if x is not None}:
                has.append(f"{_rel(top, fp)}:{fn.lineno}")
                continue
            at, pre, post = _insert_at(text, starts, fn)
            edits.append((at, at, f"{pre}{name}={default}{post}"))
        if edits:
            changes[fp] = (raw, _splice(text, edits).encode(enc))
            sites += len(edits)
    if has:
        print(f"already has {name}: {', '.join(has[:8])}")
    return _report(f"added {name}={default} to {func}", changes, sites, top, dry)


# ---- drop-import ----

def _bound(alias: ast.alias, frm: bool) -> str:
    return alias.asname or (alias.name if frm else alias.name.split(".")[0])


def _used(tree, name: str) -> list:
    out = [n.lineno for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id == name]
    for n in ast.walk(tree):
        if isinstance(n, (ast.Global, ast.Nonlocal)) and name in n.names:
            out.append(n.lineno)
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "__all__" for t in n.targets):
            if any(isinstance(c, ast.Constant) and c.value == name for c in ast.walk(n.value)):
                out.append(n.lineno)
    return out


def _parents(tree) -> dict:
    return {id(ch): (node, field) for node in ast.walk(tree) for field, val in ast.iter_fields(node)
            if isinstance(val, list) for ch in val if isinstance(ch, ast.AST)}


def drop_import(name: str, cwd: str, scope: list, dry: bool) -> int:
    top, files = scope_files(cwd, scope)
    changes, sites, still = {}, 0, []
    for fp in files:
        try:
            raw, text, enc = _read(fp)
        except (OSError, SyntaxError, UnicodeDecodeError):
            continue
        if name.split(".")[0] not in text:
            continue
        try:
            tree = ast.parse(text)
        except (SyntaxError, ValueError):
            continue
        hits = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                frm = isinstance(node, ast.ImportFrom)
                drop = [al for al in node.names if name in (_bound(al, frm), al.name, al.asname)]
                if drop:
                    hits.append((node, drop, frm))
        if not hits:
            continue
        bound = {_bound(al, frm) for _, drop, frm in hits for al in drop}
        used = [ln for b in bound for ln in _used(tree, b)]
        if used:
            still.append(f"{_rel(top, fp)}:{min(used)}")
            continue
        starts, edits, par = _offsets(text), [], _parents(tree)
        whole = {id(node) for node, drop, _ in hits if len(drop) == len(node.names)}
        for node, drop, frm in hits:
            a = starts[node.lineno - 1]
            b = starts[node.end_lineno] if node.end_lineno < len(starts) - 1 else len(text)
            s0 = _char(starts, text, node.lineno, node.col_offset)
            e0 = _end(starts, text, node)
            rest = text[e0:b]
            if text[a:s0].strip() or (rest.strip() and not rest.lstrip().startswith("#")):
                continue  # shares its line with another statement (`;`): leave it
            if id(node) not in whole:
                node.names = [al for al in node.names if al not in drop]
                edits.append((s0, e0, ast.unparse(node)))
            else:
                owner, field = par.get(id(node), (None, ""))
                body = getattr(owner, field, [])
                empty = not isinstance(owner, ast.Module) and all(id(x) in whole for x in body)
                edits.append((s0, b, "pass" + rest[len(rest.rstrip("\r\n")):]) if empty and node is body[0]
                             else (a, b, ""))
            sites += 1
        if edits:
            changes[fp] = (raw, _splice(text, edits).encode(enc))
    if still:
        print(f"still used, left alone: {', '.join(still[:8])}")
    return _report(f"dropped import {name}", changes, sites, top, dry)


# ---- cli ----

def _opts(args: list) -> tuple:
    pos, scope, flags, i = [], [], set(), 0
    while i < len(args):
        a = args[i]
        if a == "--scope":
            i += 1
            while i < len(args) and not args[i].startswith("--"):
                scope.append(args[i])
                i += 1
            continue
        if a.startswith("--"):
            flags.add(a)
        else:
            pos.append(a)
        i += 1
    return pos, scope, flags


def cli(args: list) -> int:
    if not args or args[0] not in ("rename", "add-param", "drop-import"):
        print(USAGE)
        return 2
    pos, scope, flags = _opts(args[1:])
    cwd, dry = os.getcwd(), "--dry" in flags
    need = {"rename": 2, "add-param": 2, "drop-import": 1}[args[0]]
    if len(pos) != need:
        print(USAGE)
        return 2
    try:
        if args[0] == "rename":
            return rename(pos[0], pos[1], cwd, scope, dry, "--strings" in flags)
        if args[0] == "add-param":
            return add_param(pos[0], pos[1], cwd, scope, dry)
        return drop_import(pos[0], cwd, scope, dry)
    except Refuse as e:
        print(f"tactics: refused: {e}")
        return 2
