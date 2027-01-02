"""symbols: names in a prompt are resolved to file:line and signature, so the session need not search for them.
What it removes: the Grep (and often a Read) a session spends finding where `parse_brief`, `SlotManager` or
`hooks.py` live. At the prompt, words shaped like code (snake_case with an underscore, CamelCase, dotted.names,
name.py, anything in `backticks`) are looked up in an index of the repo's Python definitions (functions, classes,
methods: name, file, line, signature) and file names. At most LIMIT lines are added, only for names found.
The index is kept per repo and per file (path, mtime, size), so a prompt re-parses only files that changed; each
prompt spends at most BUDGET seconds building it, and a big repo fills in over a few prompts.
Escape: start the prompt with "?". Source: ctags / LSP workspace symbols; idea 10 of the offload doc.
"""
import ast
import os
import re
import time

from . import common

NAME = "symbols"
ABOUT = "code names in a prompt are resolved to file:line + signature (no search turn)"
LIMIT, BUDGET, MAX_FILES = 5, 1.5, 20000
WORD = re.compile(r"`([^`\s]{3,80})`|\b([A-Za-z_][\w]*(?:\.[A-Za-z_]\w*)*)\b")


def _shaped(w: str) -> bool:
    return ("_" in w.strip("_") or re.search(r"[a-z][A-Z]", w) is not None or "." in w
            or (w[:1].isupper() and any(c.isupper() for c in w[1:])))


def wanted(prompt: str) -> list:
    out = []
    for m in WORD.finditer(prompt):
        w = m.group(1) or m.group(2)
        if w and (m.group(1) or _shaped(w)) and w not in out:
            out.append(w)
    return out[:12]


def _sig(n) -> str:
    try:
        return f"{n.name}({ast.unparse(n.args)})" if not isinstance(n, ast.ClassDef) else f"class {n.name}"
    except (AttributeError, ValueError, RecursionError):
        return n.name


def _defs(path: str) -> list:
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            tree = ast.parse(f.read())
    except (OSError, SyntaxError, ValueError, RecursionError):
        return []
    out = []
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.append([n.name, n.lineno, _sig(n)])
            if isinstance(n, ast.ClassDef):
                out += [[f"{n.name}.{m.name}", m.lineno, _sig(m)] for m in n.body
                        if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))]
    return out


def index(top: str, budget: float = BUDGET) -> dict:
    """{rel path: {"s": [mtime, size], "d": [[name, line, sig]...]}} for the repo's tracked .py files."""
    key = "symbols_" + common.digest(top)
    idx = common.load(key) or {}
    files = common.tracked(top, "*.py")[:MAX_FILES]  # cached until .git/index changes: no git process per prompt
    end, changed, live = time.monotonic() + budget, False, set(files)
    for rel in files:
        p = os.path.join(top, rel)
        try:
            st = os.stat(p)
        except OSError:
            continue
        stamp = [st.st_mtime, st.st_size]
        if (idx.get(rel) or {}).get("s") == stamp:
            continue
        if time.monotonic() > end:
            break
        idx[rel] = {"s": stamp, "d": _defs(p)}
        changed = True
    for rel in [r for r in idx if r not in live]:
        del idx[rel]
        changed = True
    if changed:
        common.save(key, idx)
    return idx


def lookup(top: str, names: list) -> list:
    idx = index(top)
    lines = []
    for w in names:
        base = w.rsplit("/", 1)[-1]
        if base.endswith(".py"):
            lines += [f"{base}: {rel}" for rel in idx if rel.endswith("/" + base) and w != rel][:2]  # "a.py: a.py" says nothing
            continue
        short = w.split(".")[-1] if "." in w and not w[0].isupper() else w
        if len(short) < 3:
            continue
        for rel, v in idx.items():
            for name, line, sig in v.get("d") or []:
                if name == w or name == short or name.endswith("." + short) and "." in w:
                    lines.append(f"{w}: {rel}:{line}  {sig[:120]}")
        if len(lines) >= LIMIT:
            break
    return list(dict.fromkeys(lines))[:LIMIT]


def prompt(ev):
    p = ev.prompt.strip()
    if not p or p.startswith("?"):
        return None
    names = wanted(p)
    top = common.root(ev.cwd)
    if not names or not top:
        return None
    got = lookup(top, names)
    if not got:
        return None
    return {"context": "DECK symbols (where the names in this prompt are defined; no search needed):\n" + "\n".join(got)}


def cli(args: list) -> int:
    top = common.root(os.getcwd())
    if not top:
        print("symbols: not in a git repo")
        return 1
    if not args:
        idx = index(top, budget=60)
        print(f"symbols: {sum(len(v.get('d') or []) for v in idx.values())} definitions in {len(idx)} files")
        return 0
    print("\n".join(lookup(top, args)) or "symbols: none found")
    return 0
