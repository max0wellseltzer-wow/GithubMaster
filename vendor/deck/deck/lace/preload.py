"""preload: files a prompt names come with it: a small file whole, a big one as an outline with line numbers.
What it removes: the read turns that follow a prompt naming files ("fix deck/sessions/live.py", "see docs/LACE.md"); the
census on Max's PC counted 2,680 read turns and 1,233 orient turns in 14 days ($439 at list prices). At the
prompt, each path-shaped word that is an existing file inside the session's repo (FILES at most) is added: a file
up to SMALL bytes whole, a bigger one as its outline (Python defs and classes, Markdown headings, TOML tables, with
line numbers), so a Read can take only the lines it needs (offset/limit). At most CAP characters in all. A file
already given to this session, unchanged, is not given again.
Claude Code wants its own Read of a file before an Edit of it, so a small file that will be edited is still read
once; the outline is what saves the most (a big file is read in part, not whole). Block C (2026-12-07): with
SMALL at 2500 a named 2 KB file came whole, was Read again before its Edit, and was paid twice (D1 used 1.66x the
tokens of no Deck); now only a file up to 600 bytes comes whole.
Escape: start the prompt with "?". Source: a prefetcher (the read that always follows is done ahead); census target 2.
"""
import ast
import hashlib
import os
import re

from . import common

NAME = "preload"
ABOUT = "files a prompt names come with it: small ones whole, big ones as an outline with line numbers (no read turn)"
FILES, SMALL, CAP, OUTLINE = 4, 600, 4000, 60
PATHY = re.compile(r"`([^`\s]+)`|(?<![\w/.-])((?:[\w.-]+/)*[\w-][\w.-]*\.[A-Za-z][\w]{0,5})(?::\d+)?(?![\w/])")
SKIP_EXT = (".png", ".jpg", ".jpeg", ".gif", ".pdf", ".zip", ".exe", ".dll", ".so", ".bin", ".pyc", ".lock",
            ".ico", ".woff", ".woff2", ".mp4", ".mp3", ".sqlite", ".db")


def named(prompt: str, cwd: str, top: str) -> list:
    out = []
    for m in PATHY.finditer(prompt):
        w = (m.group(1) or m.group(2) or "").strip("'\".,;:()")
        if not w or "://" in w or w.lower().endswith(SKIP_EXT):
            continue
        for base in (cwd, top):
            p = os.path.normpath(os.path.join(base, os.path.expanduser(w)))
            if os.path.isfile(p) and (p == top or p.startswith(os.path.normpath(top) + os.sep)):
                if p not in out:
                    out.append(p)
                break
        if len(out) >= FILES:
            break
    return out


def outline(p: str, text: str) -> list:
    lines = text.splitlines()
    out = []
    if p.endswith(".py"):
        try:
            tree = ast.parse(text)
        except SyntaxError:
            tree = None
        if tree:
            for n in tree.body:  # top level, and a class's methods; nested functions are inside their parent's range
                kids = n.body if isinstance(n, ast.ClassDef) else []
                for x in [n] + [k for k in kids if isinstance(k, (ast.FunctionDef, ast.AsyncFunctionDef))]:
                    if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                        kind = "class" if isinstance(x, ast.ClassDef) else ("  def" if x is not n else "def")
                        out.append((x.lineno, f"{kind} {x.name} (to {getattr(x, 'end_lineno', x.lineno)})"))
            return _cap(sorted(out))
    pat = (re.compile(r"^(#{1,4}\s+.+)$") if p.endswith((".md", ".markdown")) else
           re.compile(r"^(\[[^\]]+\])\s*$") if p.endswith((".toml", ".ini", ".cfg")) else
           re.compile(r"^((?:export\s+)?(?:async\s+)?(?:function|class|def|fn|func|interface|type|struct|impl)\s+\w+.*?)\s*[{:(]?\s*$"))
    for i, ln in enumerate(lines, 1):
        m = pat.match(ln)
        if m:
            out.append((i, m.group(1)[:100]))
    return _cap(out)


def _cap(marks: list) -> list:
    return marks if len(marks) <= OUTLINE else marks[:OUTLINE] + [(marks[OUTLINE][0], f"... {len(marks) - OUTLINE} more")]


def piece(p: str, top: str) -> tuple:
    """(text, sha) for one file, or ("", "")."""
    try:
        with open(p, "rb") as f:
            raw = f.read(2_000_000)
    except OSError:
        return "", ""
    if b"\0" in raw[:4000]:
        return "", ""
    sha = hashlib.sha1(raw).hexdigest()[:12]
    text = raw.decode("utf-8", "replace")
    rel = os.path.relpath(p, top).replace(os.sep, "/")
    n = text.count("\n") + (not text.endswith("\n") and bool(text))
    if len(raw) <= SMALL:
        return f"--- {rel} ({n} lines, whole)\n{text.rstrip()}", sha
    marks = outline(p, text)
    if not marks:
        return f"--- {rel} ({n} lines, {len(raw)} bytes; no outline: Read it with offset/limit)", sha
    return (f"--- {rel} ({n} lines; outline, Read with offset/limit for the part you need)\n"
            + "\n".join(f"{i:>6}  {t}" for i, t in marks)), sha


def prompt(ev):
    p = ev.prompt.strip()
    if not p or p.startswith("?"):
        return None
    top = common.root(ev.cwd)
    if not top:
        return None
    seen = common.sess_load(ev.sid, NAME)
    parts, used = [], 0
    for f in named(p, ev.cwd or top, top):
        text, sha = piece(f, top)
        if not text or seen.get(f) == sha:
            continue
        if used + len(text) > CAP:
            text = text[:max(CAP - used, 0)].rsplit("\n", 1)[0]
            if not text:
                break
        parts.append(text)
        used += len(text)
        seen[f] = sha
    if not parts:
        return None
    common.sess_save(ev.sid, NAME, seen)
    return {"context": "deck preload (files your prompt names):\n" + "\n".join(parts)}


def cli(args: list) -> int:
    top = common.root(os.getcwd()) or os.getcwd()
    for f in named(" ".join(args), os.getcwd(), top):
        print(piece(f, top)[0])
    return 0
