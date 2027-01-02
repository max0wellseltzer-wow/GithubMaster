"""Check: nothing in the repo exists twice. Installed by dupes.clones as .claude/hooks/dupes_check.py and run
by the gate (config/checks.txt). Exit 1 names each pair. Standard library only.

It gives the verdict the dupes guard cannot: the guard refuses a twin at the editing tools, this finds one
that arrived any other way (a shell command, a script, a merge), and it reads function bodies.

    same name    a name of two words or more defined in two files
    version of   guard_edit_new beside guard_edit
    same words   edit_guard beside guard_edit
    same body    two Python functions with the same body, whatever they and their variables are called

    (no flag)   only pairs with a side that is new since the last commit: an old repo's old twins do
                not hold a session to ransom, a new one does
    --all       every pair in the repo. For a repo that must stay clean, and for Max.
    --selftest

A deliberate twin is Max's decision: one line in config/twins-allowed.txt. Names, rules and what exists
come from dupes_guard.py, so the guard and the check can never disagree.
"""

from __future__ import annotations

import ast
import fnmatch
import hashlib
import json
import os
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + ([] if HERE.parent.name == ".claude" else [str(HERE.parents[2] / "guards" / "dupes" / "dupes.graph")])   # installed: beside it, and no folder above is asked. In GithubMaster: its piece
import dupes_guard as guard  # noqa: E402

MIN_NODES = 40        # a function body smaller than this is too short to call a copy


def bodies(text: str) -> dict[str, str]:
    """function name -> a fingerprint of its body that ignores the names of variables and arguments.

    Not a walk and an ast.dump per function: each node's shape is built once, from its children's, and only inside
    functions, so a nested function is not walked again for every function around it (--all on this repo: 5.5 s ->
    2.5 s, 2026-12-13). Two bodies get the same fingerprint exactly when their ast.dump with every
    variable and argument named _ is the same: a shape holds every field, in order, as dump's does."""
    out = {}
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return out
    seen, places = {}, [tree]        # seen: node -> (nodes in its subtree, its dump with names as _)
    for node in places:     # the list grows as it is read: breadth first, ast.walk's order among the defs
        for field in node._fields:
            value = getattr(node, field, None)
            if isinstance(value, list):
                places += [item for item in value if isinstance(item, HOLDS)]
            elif isinstance(value, HOLDS):
                places.append(value)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            body = node.body[1:] if ast.get_docstring(node) is not None else node.body
            shape(body, seen)
            if 1 + sum(seen[part][0] for part in body) >= MIN_NODES:
                name, n = node.name, 1
                while name in out:      # a second `run` in one file is its own function, not the first one's new value
                    n += 1
                    name = f"{node.name}#{n}"
                out[name] = hashlib.sha1(("Module([" + ",".join(seen[part][1] for part in body) + "],[])").encode()).hexdigest()
    return out


HOLDS = (ast.stmt, ast.excepthandler, ast.match_case)       # what a def can sit in: never an expression


def shape(roots: list, seen: dict) -> None:
    """Fill seen for every node under roots, children before parents, without recursion (a long a + b + ... is deep)."""
    AST, order, stack = ast.AST, [], [node for node in roots if node not in seen]
    while stack:
        node = stack.pop()
        order.append(node)
        for field in node._fields:
            value = getattr(node, field, None)
            if isinstance(value, AST):
                if value not in seen:
                    stack.append(value)
            elif isinstance(value, list):
                stack += [item for item in value if isinstance(item, AST) and item not in seen]
    for node in reversed(order):
        count, parts = 1, []
        for field in node._fields:
            value = getattr(node, field, None)
            if isinstance(value, AST):
                size, text = seen[value]
                count += size
                parts.append(text)
            elif isinstance(value, list):
                items = []
                for item in value:
                    if isinstance(item, AST):
                        size, text = seen[item]
                        count += size
                        items.append(text)
                    else:
                        items.append(repr(item))
                parts.append("[" + ",".join(items) + "]")
            elif (field == "id" and type(node) is ast.Name) or (field == "arg" and type(node) is ast.arg):
                parts.append("'_'")
            else:
                parts.append(repr(value))
        seen[node] = count, type(node).__name__ + "(" + ",".join(parts) + ")"


# Each file's fingerprints, kept by the sha1 of its text: a file unchanged since the last run is not parsed again
# (--all parsed all ~1,400 files on every commit, ~40 CPU seconds of the gate, 2026-12-15). The stamp is this file's
# own bytes and Python's version, so a change to bodies() or to the ast drops every kept answer.
CACHE = Path.home() / ".cache" / "ghm" / "dupes-bodies.json"
CACHE_KEEP = 6000       # files' answers kept at most: several checkouts' worth, the newest kept


def marked(paths: list[str]):
    """A function that returns [bodies(text of path) for path in paths], in that order: kept answers where the text
    is the same, the rest parsed (forked, through spread) while the caller works on."""
    stamp = hashlib.sha1(Path(__file__).read_bytes() + sys.version.encode()).hexdigest()
    try:
        held = json.loads(CACHE.read_text(encoding="utf-8"))
        held = held["bodies"] if held.get("stamp") == stamp and isinstance(held.get("bodies"), dict) else {}
    except (OSError, ValueError, AttributeError):
        held = {}
    texts = [guard.read(Path(path)) for path in paths]
    keys = [hashlib.sha1(text.encode("utf-8", "surrogatepass")).hexdigest() for text in texts]
    todo = dict((key, text) for key, text in zip(keys, texts) if key not in held)
    work = spread(bodies, list(todo.values()))

    def done() -> list:
        made = dict(zip(todo, work()))
        if made:
            used = set(keys)
            kept_now = {key: v for key, v in held.items() if key not in used} | {key: held[key] for key in keys if key in held} | made
            kept_now = dict(list(kept_now.items())[-CACHE_KEEP:])
            try:
                CACHE.parent.mkdir(parents=True, exist_ok=True)
                part = CACHE.with_name(f"{CACHE.name}.{os.getpid()}")
                part.write_text(json.dumps({"stamp": stamp, "bodies": kept_now}), encoding="utf-8")
                os.replace(part, CACHE)
            except OSError:
                pass
        return [made[key] if key in made else held[key] for key in keys]
    return done


def spread(work, items: list):
    """A function that returns [work(item) for item in items], in that order. Where the system can fork and there is
    enough to share, forked children (one per CPU, up to 8) start on it at once, so the caller works on meanwhile
    (parsing 740 files was most of --all, 2026-12-13); elsewhere it is done one by one when asked."""
    workers = min(os.cpu_count() or 1, 8)
    if workers < 2 or len(items) < 100 or not hasattr(os, "fork"):
        return lambda: [work(item) for item in items]
    import multiprocessing
    pool = multiprocessing.get_context("fork").Pool(workers)
    pending = pool.map_async(work, items, chunksize=max(1, len(items) // (workers * 4)))

    def done() -> list:
        try:
            return pending.get()
        finally:
            pool.terminate()
    return done


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=guard.ROOT, capture_output=True, text=True, encoding="utf-8",
                          errors="replace").stdout


def changed() -> dict[str, str]:
    """Code file changed since the last commit -> its text in that commit ('' for a new file)."""
    out = {}
    for line in git("status", "--porcelain", "--untracked-files=all").splitlines():
        rel = line[3:].strip().strip('"').split(" -> ")[-1]
        parts = rel.split("/")
        if Path(rel).suffix in guard.CODE and not set(parts) & guard.SKIP and not any(p.startswith(".") for p in parts):
            out[rel] = "" if line[:2] == "??" else git("show", "HEAD:" + rel)
    return out


def fresh() -> set[tuple]:
    """(file, name) for every name or Python function that is not in the last commit."""
    out = set()
    for rel, before in changed().items():
        now = guard.read(guard.ROOT / rel)
        names = set(guard.TOP.findall(now)) - set(guard.TOP.findall(before))
        if rel.endswith(".py"):
            names |= set(bodies(now)) - set(bodies(before))
        out |= {(rel, name) for name in names}
    return out


def kept(rel: str, allowed=None) -> bool:
    """A file under a file or folder pattern in the owner's list: its names are not counted at all, as the list's
    header says (a folder line names the folder, with or without a trailing /)."""
    paths = [rel] + [parent.as_posix() for parent in Path(rel).parents if parent.as_posix() != "."]
    return (allowed or guard.allowed)(*paths, *(path + "/" for path in paths[1:]))


def allowing():
    """guard.allowed with the owner's list read once: pairs() asks it about 9,000 times, and each ask read the
    file again (2026-12-13). Read per pairs() call, so a list changed between two calls is seen."""
    rules = guard.patterns(guard.ROOT / guard.ALLOWED)
    return lambda *names: any(fnmatch.fnmatch(name, rule) for name in names for rule in rules)


def pairs() -> list[tuple]:
    """Every twin in the repo: (what it is, the (file, name) places it is made of)."""
    out, allowed, held = [], allowing(), {}
    keep = lambda rel: held[rel] if rel in held else held.setdefault(rel, kept(rel, allowed))  # noqa: E731
    root = str(guard.ROOT) + os.sep
    walk = getattr(guard, "live_paths", None) or (lambda: [str(path) for path in guard.live()])   # an older installed guard
    sources = {}
    for text in walk():         # strings, not pathlib's: 9,000 paths
        if not text.endswith(".py") or os.path.basename(text) == ".py":
            continue
        rel = text[len(root):].replace(os.sep, "/") if text.startswith(root) else Path(text).relative_to(guard.ROOT).as_posix()
        if not keep(rel):
            sources[text] = rel
    marking = marked(list(sources))         # the bodies, while the names are judged
    known, by_words = guard.index(), defaultdict(set)
    known = {name: live for name, files in known.items() if (live := {file for file in files if not keep(file)})}
    for name in known:
        by_words[guard.words(name)].add(name)
    for name, files in sorted(known.items()):
        places = {(file, name) for file in files}
        base = guard.version_of(name, known)
        if allowed(name):
            continue
        if len(files) > 1 and len(guard.words(name)) > 1:
            out.append((f"same name   {name}: {', '.join(sorted(files))}", places))
        if base:
            out.append((f"version of  {name} ({sorted(files)[0]}) is a version of {base} ({sorted(known[base])[0]})", places))
    for key, names in sorted(by_words.items()):
        names = {name for name in names if not allowed(name)}
        if len(key) > 1 and any(guard.reordered(name, names) for name in names):
            out.append((f"same words  {', '.join(sorted(names))}", {(file, name) for name in names for file in known[name]}))
    marks = defaultdict(set)
    for rel, found in zip(sources.values(), marking()):
        for name, mark in found.items():
            marks[mark].add((rel, name))
    for places in marks.values():
        if len(places) > 1 and not allowed(*(name.partition("#")[0] for _, name in places)):
            out.append(("same body   " + " = ".join(f"{name} ({rel})" for rel, name in sorted(places)), places))
    return out


def check(everything: bool) -> int:
    new = None if everything else fresh()
    if new is not None and not new:
        return 0
    found = [what for what, places in pairs() if new is None or places & new]
    if not found:
        return 0
    print("\n".join(found))
    print(f"{len(found)} thing(s) exist twice. Keep one: call it from both places, or move it to where both can "
          f"reach it, and delete the other. If you did not write the copy, leave it and tell {guard.OWNER}. A deliberate "
          f"twin is their decision: one line in {guard.ALLOWED}.")
    return 1


def selftest() -> int:
    import tempfile
    body = ("    out = []\n    for item in items:\n        if item.ok and item.size > 3:\n"
            "            out.append((item.name, item.size * 2))\n    total = sum(size for _, size in out)\n"
            "    return sorted(out), total\n")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = guard.ROOT = Path(tmp).resolve()
        global CACHE
        CACHE = root / ".git" / "dupes-bodies.json"     # in the fixture repo's git folder, never the machine's own
        (root / "a").mkdir()
        (root / "b").mkdir()
        (root / "a/first.py").write_text("def guard_edit(items):\n" + body, encoding="utf-8")
        (root / "a/second.py").write_text("def guard_edit(things):\n    return things\n", encoding="utf-8")
        # 2026-12-04: a fixture repo must not take the machine's signing, hooks, template or line-end config
        for args in (["init", "-q", "--template="], ["add", "."], ["commit", "-qm", "x"]):
            subprocess.run(["git", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=" + os.devnull, "-c", "core.autocrlf=false",
                            "-c", "core.safecrlf=false", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=root, capture_output=True)

        def quiet(everything):
            import contextlib
            import io
            with contextlib.redirect_stdout(io.StringIO()):
                return check(everything)

        cases = [("an old twin, nothing new", quiet(False), 0), ("an old twin, --all", quiet(True), 1)]
        (root / "b/other.py").write_text("def pick_rows(things):\n" + body.replace("item", "thing"), encoding="utf-8")
        cases.append(("a copied body under another name", quiet(False), 1))
        (root / "b/other.py").write_text("def pick_rows(things):\n    return things\n", encoding="utf-8")
        cases.append(("the copy removed", quiet(False), 0))
        own = body.replace("item.size > 3", "item.size > 71").replace("* 2", "* 17")      # a body nothing else has
        methods = "class A:\n    def run(self, items):\n" + "".join("    " + line + "\n" for line in own.splitlines())
        other_run = "class B:\n    def run(self):\n        return [n * n for n in range(40) if n % 7 == 3 and n > 11] + [len(str(self))]\n"
        (root / "b/two.py").write_text(methods + other_run, encoding="utf-8")
        (root / "b/other.py").write_text("def pick_rows(things):\n" + own.replace("item", "thing"), encoding="utf-8")
        cases.append(("a copy of the first of two methods of one name", quiet(False), 1))
        (root / "b/two.py").unlink()
        (root / "b/other.py").write_text("def pick_rows(things):\n    return things\n", encoding="utf-8")
        (root / "b/other.py").write_text("def edit_guard(things):\n    return things\n", encoding="utf-8")
        cases.append(("a twin name that arrived by another route", quiet(False), 1))
        (root / "config").mkdir()
        (root / guard.ALLOWED).write_text("edit_guard\nguard_edit\n", encoding="utf-8")
        cases.append(("twins the owner allowed", quiet(True), 0))
        (root / "c/fix").mkdir(parents=True)
        other = body.replace("item.ok and item.size > 3", "item.ready or item.size < 9").replace("* 2", "* 5")
        (root / "c/real.py").write_text("def sum_pairs(items):\n" + other, encoding="utf-8")
        (root / "c/fix/copy.py").write_text("def sum_pairs_copy(items):\n" + other, encoding="utf-8")
        cases.append(("a copied body in a folder not listed", quiet(True), 1))
        (root / guard.ALLOWED).write_text("edit_guard\nguard_edit\nc/fix/\n", encoding="utf-8")
        cases.append(("a copied body in a folder the owner listed", quiet(True), 0))
        # the kept fingerprints: the same answer again from the cache, a changed copy is parsed again, and a cache
        # whose stamp is not this file's (or that is not JSON) is ignored, never trusted
        (root / "d").mkdir()
        other = other.replace("* 5", "* 13")        # a body nothing else has
        (root / "d/x.py").write_text("def tally_rows(items):\n" + other, encoding="utf-8")
        (root / "d/y.py").write_text("def count_cells(things):\n" + other.replace("item", "thing"), encoding="utf-8")
        cases.append(("a copied body, from kept fingerprints", (CACHE.is_file(), quiet(True)), (True, 1)))
        (root / "d/y.py").write_text("def count_cells(things):\n    return things\n", encoding="utf-8")
        cases.append(("the copy changed: parsed again, not kept", quiet(True), 0))
        (root / "d/y.py").write_text("def count_cells(things):\n" + other.replace("item", "thing"), encoding="utf-8")
        kept_text = json.loads(CACHE.read_text(encoding="utf-8"))
        CACHE.write_text(json.dumps({"stamp": "old", "bodies": {k: {} for k in kept_text["bodies"]}}), encoding="utf-8")
        cases.append(("a cache of another version is not trusted", quiet(True), 1))
        CACHE.write_text("{not json", encoding="utf-8")
        cases.append(("a broken cache is not trusted", quiet(True), 1))
        problems = [f"{label}: wanted {want}, got {got}" for label, got, want in cases if got != want]
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("DUPES CHECK " + ("FAILED" if problems else f"OK ({len(cases)} cases)"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(selftest() if "--selftest" in sys.argv else check("--all" in sys.argv))
