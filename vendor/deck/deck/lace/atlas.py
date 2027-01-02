"""atlas: a session starts with a map of its repo, so it does not spend its first turns finding its way around.
What it removes: the orient turns (ls, tree, find, Glob, reading READMEs) a session makes before its first edit;
the census on Max's PC counted 1,233 of them in 14 days ($93 at list prices). At session start (and after a
compaction) the context gets: each top-level folder with its tracked-file count and the first line of its README
or __init__.py docstring, the top-level files, and the files most changed in the last COMMITS commits. A repo whose
CLAUDE.md already has a map table gets only the recent-changes line. At most CAP characters.
The map is kept per (repo, HEAD) in DECK_HOME/lace/atlas/, so building it costs one `git ls-files` per commit.
Escape: deck lace off atlas. Source: a mall directory ("you are here"); census target 3 ("map at start").
"""
import ast
import os
import re
from collections import Counter

from . import common

NAME = "atlas"
ABOUT = "a session starts with a map of its repo: folders, what each holds, files changed lately (no orient turns)"
CAP, COMMITS, HOT, DIRS = 1500, 30, 8, 24
HAS_MAP = re.compile(r"^#+\s*map\b|^\|\s*(folder|dir|directory|path)\s*\|", re.I | re.M)


def _first_line(path: str) -> str:
    """The first sentence of a README (skipping headings, badges and blank lines) or of a module docstring."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read(6000)
    except OSError:
        return ""
    if path.endswith(".py"):
        try:
            doc = ast.get_docstring(ast.parse(text if len(text) < 6000 else text + '\n"""'))
        except SyntaxError:
            m = re.match(r'\s*(?:"""|\'\'\')(.+?)(?:\n|"""|\'\'\')', text, re.S)
            doc = m.group(1) if m else ""
        text = doc or ""
    for ln in text.splitlines():
        ln = ln.strip()
        if not ln or ln.startswith(("#", "!", "[", "<", "---", "```", "|")):
            continue
        return re.split(r"(?<=\.)\s", ln, maxsplit=1)[0].rstrip(":")[:90]
    return ""


def _about(top: str, d: str) -> str:
    for name in ("README.md", "README.txt", "README", "readme.md", "__init__.py"):
        p = os.path.join(top, d, name)
        if os.path.isfile(p):
            got = _first_line(p)
            if got:
                return got
    return ""


def build(top: str) -> str:
    files = [f for f in common.git(top, "ls-files", "-z", timeout=10).split("\0") if f]
    if not files:
        return ""
    dirs = Counter(f.split("/", 1)[0] for f in files if "/" in f)
    loose = sorted(f for f in files if "/" not in f)
    lines = [f"deck atlas: {os.path.basename(top)} ({len(files)} tracked files). Folders:"]
    has_map = False
    for name in ("CLAUDE.md", "AGENTS.md"):
        try:
            with open(os.path.join(top, name), encoding="utf-8", errors="replace") as f:
                has_map = has_map or bool(HAS_MAP.search(f.read(20000)))
        except OSError:
            pass
    if has_map:
        lines = [f"deck atlas: {os.path.basename(top)} ({len(files)} tracked files); its CLAUDE.md holds the map."]
    else:
        for d, n in sorted(dirs.items(), key=lambda kv: -kv[1])[:DIRS]:
            about = _about(top, d)
            lines.append(f"  {d}/ ({n})" + (f": {about}" if about else ""))
        if len(dirs) > DIRS:
            lines.append(f"  ... and {len(dirs) - DIRS} more folders")
        if loose:
            lines.append("Top-level files: " + ", ".join(loose[:20]) + (" ..." if len(loose) > 20 else ""))
    log = common.git(top, "log", f"-{COMMITS}", "--name-only", "--format=", timeout=10)
    hot = Counter(ln for ln in log.splitlines() if ln.strip())
    if hot:
        lines.append(f"Changed most in the last {COMMITS} commits: "
                     + ", ".join(f"{f} ({n})" for f, n in hot.most_common(HOT)))
    out = "\n".join(lines)
    return out if len(out) <= CAP else out[:CAP].rsplit("\n", 1)[0] + "\n  ... (cut)"


def atlas(cwd: str) -> str:
    top = common.root(cwd)
    if not top:
        return ""
    head = common.head(top)
    if not head:
        return ""
    key = os.path.join(NAME, common.digest(top, head))
    hit = common.load(key)
    if isinstance(hit, dict) and "text" in hit:
        return hit["text"]
    text = build(top)
    common.save(key, {"text": text})
    return text


def session_start(ev):
    t = atlas(ev.cwd)
    return {"context": t} if t else None


def compact(ev):
    return session_start(ev)


def cli(args: list) -> int:
    t = atlas(args[0] if args else os.getcwd())
    print(t or "atlas: not in a git repo with commits")
    return 0
