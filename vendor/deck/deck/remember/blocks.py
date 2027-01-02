"""Blocks: one-word verbs that answer in one call what a session otherwise does in a streak of looks.

    deck x find WORDS... [--in DIR]   file names, then definitions, then lines holding every word (case-insensitive)
    deck x outline FILE               the file's classes, functions or headings with line numbers
    deck x show FILE NAME             just the body of NAME (a def, class, function or heading section)
    deck x map [DIR]                  folders two deep with file and line counts, files one deep with lines
    deck x where                      branch, ahead/behind, changed files, last commits, diff size (git)

Why (docs/NATIVE.md, measured on Max's PC): a turn re-reads ~278k tokens of context, so a 3-turn look streak
(ls, grep, cat, sed -n) costs ~2 extra turns; output bytes matter ~10x less than turns.

The C++ engine (deck/native/deckx.cpp) gives the same bytes for find, outline, show and map, on every core;
tests/test_blocks.py holds the two equal. On Max's PC it did not beat this module through `deck x` (docs/NATIVE.md),
so this module answers unless DECK_X_NATIVE=1; the exe can be run directly (DECK_HOME/bin/deckx).
"""
import os
import subprocess
import sys

SKIP_DIRS = {"node_modules", "__pycache__", "graphify-out", "archived", "venv", "dist", "build", "target"}
MAX_FILE = 1_000_000
FIND_CAP, OUTLINE_CAP, SHOW_CAP, MAP_CAP = 40, 200, 400, 80
PY = (".py",)
MD = (".md",)
BRACE = (".c", ".cc", ".cpp", ".h", ".hpp", ".js", ".ts", ".tsx", ".jsx", ".rs", ".go", ".java", ".cs")
PY_HEADS = ("def ", "async def ", "class ")
BRACE_HEADS = ("function ", "class ", "struct ", "fn ", "pub fn ", "func ", "export function ", "export class ",
               "export default function ", "async function ", "impl ", "pub struct ", "enum ", "pub enum ",
               "interface ", "export interface ", "trait ", "pub trait ", "namespace ")
WS = b" \t"
CONTROL = {"if", "for", "while", "switch", "else", "return", "do", "catch", "try"}


def lower(b: bytes) -> bytes:
    return b.lower()  # ASCII only, as the C++ side


def tracked(root: str):
    """In a git work tree: the files git would show (tracked, or new and not ignored) and their folders, as
    relpaths with /. Outside one, None. Max's GithubMaster has 14k such files and 68k on disk."""
    try:
        r = subprocess.run(["git", "-C", root, "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                           capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode:
        return None
    files = {f.decode("utf-8", "surrogateescape") for f in r.stdout.split(b"\0") if f}
    dirs = set()
    for f in files:
        parts = f.split("/")
        for i in range(1, len(parts)):
            dirs.add("/".join(parts[:i]))
    return files, dirs


def walk(root: str):
    """Every text file under root, depth first, names in byte order; yields (relpath with /, abspath).
    In a git work tree only the files git shows are walked."""
    only = tracked(root)

    def rec(d, rel):
        # scandir carries each entry's type from the directory read (no extra stat on Windows), and a name git does
        # not show is dropped before anything is asked about it. Same order of checks as deckx.cpp.
        try:
            with os.scandir(d) as it:
                es = sorted(it, key=lambda e: e.name.encode("utf-8", "surrogateescape"))
        except OSError:
            return
        for e in es:
            n = e.name
            r = rel + "/" + n if rel else n
            if only and r not in only[0] and r not in only[1]:
                continue
            try:
                isdir = e.is_dir() and not e.is_symlink()
                isfile = not isdir and e.is_file()
            except OSError:
                continue
            if isdir:
                if n.startswith(".") or n in SKIP_DIRS or (only and r not in only[1]):
                    continue
                yield from rec(e.path, r)
            elif isfile and not (only and r not in only[0]):
                yield r, e.path
    yield from rec(root, "")


def read(p: str):
    """File bytes, or None when too big or binary (a NUL in the first 4096 bytes)."""
    try:
        if os.path.getsize(p) > MAX_FILE:
            return None
        with open(p, "rb") as f:
            b = f.read()
    except OSError:
        return None
    return None if b"\0" in b[:4096] else b


def lines(b: bytes) -> list:
    out = b.split(b"\n")
    if out and out[-1] == b"":
        out.pop()
    return [x[:-1] if x.endswith(b"\r") else x for x in out]


def kind(path: str) -> str:
    e = os.path.splitext(path)[1].lower()
    return "py" if e in PY else "md" if e in MD else "brace" if e in BRACE else ""


def indent(ln: bytes) -> int:
    return len(ln) - len(ln.lstrip(b" \t"))


def head(k: str, ln: bytes):
    """The outline indent of a definition line, or -1."""
    s = ln.lstrip(b" \t")
    if k == "py":
        return indent(ln) if s.startswith(tuple(h.encode() for h in PY_HEADS)) else -1
    if k == "md":
        n = len(s) - len(s.lstrip(b"#"))
        return (n - 1) * 2 if indent(ln) == 0 and 1 <= n <= 6 and s[n:n + 1] == b" " else -1
    if k == "brace":
        if ln.rstrip(WS).endswith(b";"):
            return -1
        if s.startswith(tuple(h.encode() for h in BRACE_HEADS)):
            return indent(ln)
        t = ln.rstrip(b" \t")
        if indent(ln) == 0 and b"(" in ln and t.endswith(b"{") and not s.startswith((b"#", b"//", b"}")):
            first = s.split(b"(")[0].split()
            if first and first[0] not in {c.encode() for c in CONTROL}:
                return 0
    return -1


def clip(b: bytes, n: int) -> bytes:
    return b[:n]


def enc(s: str) -> bytes:
    return s.encode("utf-8", "surrogateescape")


def capped(rows: list, cap: int, empty: bytes) -> bytes:
    out = rows[:cap]
    if len(rows) > cap:
        out.append(b"... %d more" % (len(rows) - cap))
    return b"\n".join(out) if out else empty


# ---------------- verbs ----------------

def find(words: list, root: str = ".") -> bytes:
    ws = [lower(enc(w)) for w in words if w]
    if not ws:
        return b"deck x find: give words"
    names, defs, hits = [], [], []
    for rel, p in walk(root):
        rb = enc(rel)
        if all(w in lower(rb) for w in ws):
            names.append(rb)
        b = read(p)
        if b is None:
            continue
        if not all(w in lower(b) for w in ws):
            continue
        k = kind(rel)
        for i, ln in enumerate(lines(b), 1):
            lo = lower(ln)
            if all(w in lo for w in ws):
                row = b"%s:%d: %s" % (rb, i, clip(ln.strip(WS), 160))
                (defs if k and head(k, ln) >= 0 else hits).append(row)
    return capped(names[:10] + defs + hits, FIND_CAP, b"none")


def outline(path: str) -> bytes:
    b = read(path)
    if b is None:
        return b"deck x outline: cannot read " + enc(path)
    k = kind(path)
    if not k:
        return b"deck x outline: no outline for this file type (%d lines)" % len(lines(b))
    rows = []
    for i, ln in enumerate(lines(b), 1):
        d = head(k, ln)
        if d >= 0:
            rows.append(b"L%d %s%s" % (i, b" " * d, clip(ln.strip(WS), 120)))
    return capped(rows, OUTLINE_CAP, b"none")


def _names(ln: bytes, name: bytes) -> bool:
    i = ln.find(name)
    while i >= 0:
        a = ln[i - 1:i] if i else b""
        z = ln[i + len(name):i + len(name) + 1]
        if not (a.isalnum() or a == b"_") and not (z.isalnum() or z == b"_"):
            return True
        i = ln.find(name, i + 1)
    return False


def show(path: str, name: str) -> bytes:
    b = read(path)
    if b is None:
        return b"deck x show: cannot read " + enc(path)
    k = kind(path)
    ls = lines(b)
    nb = enc(name)
    start = next((i for i, ln in enumerate(ls) if k and head(k, ln) >= 0 and _names(ln, nb)), -1)
    if start < 0:
        return b"deck x show: no definition of %s in %s" % (nb, enc(path))
    end = start + 1
    if k == "py":
        d = indent(ls[start])
        while end < len(ls) and (not ls[end].strip(WS) or indent(ls[end]) > d):
            end += 1
        while end > start + 1 and not ls[end - 1].strip(WS):
            end -= 1
    elif k == "md":
        d = head(k, ls[start])
        while end < len(ls) and not (0 <= head(k, ls[end]) <= d):
            end += 1
    else:
        depth, opened, j = 0, False, start
        while j < len(ls) and j < start + 2000:
            depth += ls[j].count(b"{") - ls[j].count(b"}")
            opened = opened or b"{" in ls[j]
            j += 1
            if opened and depth <= 0:
                break
            if not opened and j - start >= 50:
                j = start + 1
                break
        end = j
    return capped([b"%d: %s" % (i + 1, clip(ls[i], 400)) for i in range(start, end)], SHOW_CAP, b"")


def count_lines(b: bytes) -> int:
    return b.count(b"\n") + (1 if b and not b.endswith(b"\n") else 0)


def map_(root: str = ".") -> bytes:
    dirs = {}  # rel dir (depth 1-2) -> [files, lines]
    top = []   # (name, lines) for files at depth 1
    for rel, p in walk(root):
        b = read(p)
        n = count_lines(b) if b is not None else 0
        parts = rel.split("/")
        if len(parts) == 1:
            top.append((rel, n if b is not None else -1))
        for depth in (1, 2):
            if len(parts) > depth:
                d = "/".join(parts[:depth])
                c = dirs.setdefault(d, [0, 0])
                c[0] += 1
                c[1] += n
    rows = [b"%s/  %d files, %d lines" % (enc(d), c[0], c[1]) for d, c in sorted(dirs.items(),
                                                                                 key=lambda kv: enc(kv[0]))]
    rows += [enc(n) + (b"  binary or big" if c < 0 else b"  %d lines" % c) for n, c in top]
    return capped(rows, MAP_CAP, b"empty")


def where(root: str = ".") -> str:
    def git(*a):
        r = subprocess.run(["git", "-C", root] + list(a), capture_output=True, text=True, encoding="utf-8",
                           errors="replace")
        return r.stdout.rstrip() if r.returncode == 0 else ""
    br = git("rev-parse", "--abbrev-ref", "HEAD")
    if not br:
        return "deck x where: not a git repo"
    ab = git("rev-list", "--left-right", "--count", "@{u}...HEAD").split()
    st = git("status", "--porcelain").splitlines()
    rows = [f"branch {br}" + (f"  behind {ab[0]} ahead {ab[1]}" if len(ab) == 2 else "  (no upstream)"),
            f"changed {len(st)}" + ("" if not st else ": " + ", ".join(s[3:] for s in st[:15])
                                    + (f" +{len(st) - 15}" if len(st) > 15 else ""))]
    stat = git("diff", "--shortstat", "HEAD")
    if stat:
        rows.append("diff " + stat.strip())
    rows += ["  " + c for c in git("log", "--oneline", "-5").splitlines()]
    return "\n".join(rows)


# ---------------- engine choice ----------------

def binary() -> str:
    """Where the C++ engine lives: DECK_HOME/bin (store.home's rule, without importing Deck)."""
    home = os.environ.get("DECK_HOME") or os.path.join(os.path.expanduser("~"), ".deck")
    return os.path.join(home, "bin", "deckx.exe" if os.name == "nt" else "deckx")


def engine() -> str:
    """The built C++ engine, or ''."""
    b = binary()
    src = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "native", "deckx.cpp")
    try:
        return b if os.path.isfile(b) and os.path.getmtime(b) >= os.path.getmtime(src) else ""
    except OSError:
        return ""


def build() -> str:
    import shutil
    out = binary()
    src = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "native", "deckx.cpp")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    for cc in ("g++", "clang++", "c++"):
        if shutil.which(cc):
            cmd = [cc, "-O2", "-std=c++17", "-pthread", "-o", out, src] + (["-lshell32"] if os.name == "nt" else [])
            break
    else:
        if not shutil.which("cl"):
            return "deck x build: no C++ compiler (g++, clang++ or cl); the Python twin keeps working"
        cmd = ["cl", "/nologo", "/O2", "/EHsc", "/std:c++17", f"/Fe:{out}", src, "shell32.lib"]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        return f"deck x build: failed: {(r.stderr or r.stdout).strip()[:400]}"
    return f"built {out}"


def run(args: list, native: bool = True) -> str:
    """The verb's answer as text (bytes from the engine or the twin, decoded once here)."""
    out = _run(args, native)
    return out.decode("utf-8", "replace") if isinstance(out, bytes) else out


def _run(args: list, native: bool):
    if not args:
        return __doc__.split("\n\n")[1]
    verb, rest = args[0], args[1:]
    if verb == "build":
        return build()
    if verb == "where":
        return where(rest[0] if rest else ".")
    # Measured on Max's PC (docs/NATIVE.md): through `deck x` the engine costs a ~400 ms process start on top of
    # Python's own, and big searches are disk and Defender bound (C++ 4.7 s, Python 4.0 s). So the twin answers by
    # default; DECK_X_NATIVE=1 sends find, outline, show and map to the engine.
    eng = engine() if native and os.environ.get("DECK_X_NATIVE") == "1" else ""
    if eng and verb in ("find", "outline", "show", "map"):
        r = subprocess.run([eng, verb] + rest, capture_output=True)
        if r.returncode == 0:
            return r.stdout[:-1] if r.stdout.endswith(b"\n") else r.stdout
    if verb == "find":
        root = "."
        if "--in" in rest:
            i = rest.index("--in")
            root = rest[i + 1] if i + 1 < len(rest) else "."
            rest = rest[:i] + rest[i + 2:]
        if not os.path.isdir(root):
            return b"deck x find: no such folder " + enc(root)
        return find(rest, root)
    if verb == "outline" and rest:
        return outline(rest[0])
    if verb == "show" and len(rest) >= 2:
        return show(rest[0], rest[1])
    if verb == "map":
        return map_(rest[0] if rest else ".")
    return f"deck x: unknown or incomplete: {' '.join(args)}\n" + __doc__.split("\n\n")[1]


# Answers that mean the request failed (a missing file or folder, no such definition, a bad verb): exit 1, so a
# script or a session can tell a failure from an answer. "none" (nothing matched) is an answer, not a failure.
FAILED = ("deck x find: ", "deck x outline: cannot read ", "deck x show: ", "deck x: unknown or incomplete")


def main(argv: list) -> int:
    out = run(argv)
    sys.stdout.buffer.write(out.encode("utf-8", "replace") + b"\n")
    if argv[:1] == ["build"]:
        return 0 if out.startswith("built") else 1
    return 1 if out.startswith(FAILED) else 0
