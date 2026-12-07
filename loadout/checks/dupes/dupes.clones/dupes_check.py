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
import hashlib
import os
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / "guards" / "dupes" / "dupes.graph")]   # installed, then in GithubMaster
import dupes_guard as guard  # noqa: E402

MIN_NODES = 40        # a function body smaller than this is too short to call a copy


def bodies(text: str) -> dict[str, str]:
    """function name -> a fingerprint of its body that ignores the names of variables and arguments."""
    out = {}
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return out
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            body = node.body[1:] if ast.get_docstring(node) is not None else node.body
            module = ast.Module(body=body, type_ignores=[])
            parts = list(ast.walk(module))
            if len(parts) < MIN_NODES:
                continue
            for part in parts:
                if isinstance(part, ast.Name):
                    part.id = "_"
                elif isinstance(part, ast.arg):
                    part.arg = "_"
            out[node.name] = hashlib.sha1(ast.dump(module).encode()).hexdigest()
    return out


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


def kept(rel: str) -> bool:
    """A file under a file or folder pattern in the owner's list: its names are not counted at all, as the list's
    header says (a folder line names the folder, with or without a trailing /)."""
    paths = [rel] + [parent.as_posix() for parent in Path(rel).parents if parent.as_posix() != "."]
    return guard.allowed(*paths, *(path + "/" for path in paths[1:]))


def pairs() -> list[tuple]:
    """Every twin in the repo: (what it is, the (file, name) places it is made of)."""
    known, by_words, out = guard.index(), defaultdict(set), []
    known = {name: live for name, files in known.items() if (live := {file for file in files if not kept(file)})}
    for name in known:
        by_words[guard.words(name)].add(name)
    for name, files in sorted(known.items()):
        places = {(file, name) for file in files}
        base = guard.version_of(name, known)
        if guard.allowed(name):
            continue
        if len(files) > 1 and len(guard.words(name)) > 1:
            out.append((f"same name   {name}: {', '.join(sorted(files))}", places))
        if base:
            out.append((f"version of  {name} ({sorted(files)[0]}) is a version of {base} ({sorted(known[base])[0]})", places))
    for key, names in sorted(by_words.items()):
        names = {name for name in names if not guard.allowed(name)}
        if len(key) > 1 and any(guard.reordered(name, names) for name in names):
            out.append((f"same words  {', '.join(sorted(names))}", {(file, name) for name in names for file in known[name]}))
    marks = defaultdict(set)
    for path in guard.live():
        if path.suffix == ".py" and not kept(path.relative_to(guard.ROOT).as_posix()):
            for name, mark in bodies(guard.read(path)).items():
                marks[mark].add((path.relative_to(guard.ROOT).as_posix(), name))
    for places in marks.values():
        if len(places) > 1 and not guard.allowed(*(name for _, name in places)):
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
        problems = [f"{label}: wanted {want}, got {got}" for label, got, want in cases if got != want]
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("DUPES CHECK " + ("FAILED" if problems else f"OK ({len(cases)} cases)"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(selftest() if "--selftest" in sys.argv else check("--all" in sys.argv))
