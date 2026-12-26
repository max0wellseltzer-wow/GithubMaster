"""Check: new code must be joined to the code that was already there. Installed by rebuild.island as
.claude/hooks/island_check.py and run by the gate (config/checks.txt). Standard library only.

A rebuild shares no name with what it replaces, so no name check sees it. What gives it away is that it
stands alone: a block of new files that use nothing the repo already had, and that nothing already there
uses. That block is an island. An island of MIN_ISLAND lines or more, in a repo that already has
MIN_REPO lines of code, fails this check.

    new        code files that are not in the last commit, nor, in a merge, in the branch being merged in
    joined     a new file names an existing module in an import, or uses a name of two words or more that
               existing code defines, or a changed existing file does the same to it. New files that name
               each other are one block, and one joined file joins its whole block.

    (no flag)   reports each island once, then lets the session end: whether new work is a rebuild is
                Max's decision, and a session must not sit in a loop it cannot leave
    --strict    fails every time. For a repo's pre-commit hook: the island is not committed until it is
                joined, deleted, or allowed.
    --selftest

Three ways out, said in the message: use the existing code and delete the island; join the new code to
what will call it; or Max adds its folder to config/twins-allowed.txt (a deliberate second build).

What it cannot see, stated: a rebuild that imports one helper from the old code is joined, and passes.
"""

from __future__ import annotations

import hashlib
import json
import re
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + ([] if HERE.parent.name == ".claude" else [str(HERE.parents[2] / "guards" / "dupes" / "dupes.graph")])   # installed: beside it, and no folder above is asked. In GithubMaster: its piece
import dupes_guard as guard  # noqa: E402

MIN_ISLAND = 150      # lines of new code that stand alone
MIN_REPO = 300        # with less code than this there is nothing to rebuild
IMPORT = re.compile(r"^\s*(?:from\b|import\b|use\b|#include\b|using\b)|\b(?:require|import)\s*\(|\bimportlib\b|\bfrom\s+['\"]")
WORD = re.compile(r"[A-Za-z_]\w*")
STATE = "island-reported.json"      # in the checkout's git folder (guard.home): in a git worktree .git is a file


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=guard.ROOT, capture_output=True, text=True, encoding="utf-8",
                          errors="replace").stdout


def status() -> tuple[set, set]:
    """(new code files, changed existing code files) since the last commit."""
    new, changed = set(), set()
    # in a merge, a file staged just as the other branch holds it was built and checked there: not this commit's
    merging = git("rev-parse", "-q", "--verify", "MERGE_HEAD").strip()
    theirs = set(git("diff", "--cached", "--name-only", merging).splitlines()) if merging else set()
    for line in git("status", "--porcelain", "--untracked-files=all").splitlines():
        rel = line[3:].strip().strip('"').split(" -> ")[-1]
        if merging and line[0] != "?" and rel not in theirs:
            continue
        parts = rel.split("/")
        if Path(rel).suffix in guard.CODE and not set(parts) & guard.SKIP and not any(p.startswith(".") for p in parts) \
                and (guard.ROOT / rel).is_file():
            (new if (line[:2] == "??" or line[0] == "A") and rel not in theirs else changed).add(rel)
    return new, changed


def module(rel: str) -> str:
    """What other code calls a file: its name, or its folder's name for an __init__ or index file."""
    path = Path(rel)
    return path.parent.name if path.stem in ("__init__", "index", "mod") else path.stem


def named(text: str) -> tuple[set, set]:
    """(every word on an import line, every word of two parts or more anywhere) in a file's text."""
    imported = {word for line in text.splitlines() if IMPORT.search(line) for word in WORD.findall(line)}
    return imported, {word for word in WORD.findall(text) if len(guard.words(word)) > 1}


def lines(text: str) -> int:
    return sum(1 for line in text.splitlines() if line.strip())


def islands() -> list[tuple[int, list]]:
    """(lines, files) for each block of new code that is joined to nothing, biggest first."""
    new, changed = status()
    new = {rel for rel in new if not guard.allowed(rel, Path(rel).name, *Path(rel).parent.as_posix().split("/"))
           and not any(guard.allowed(parent.as_posix()) for parent in Path(rel).parents)}
    if not new:
        return []
    old = [path.relative_to(guard.ROOT).as_posix() for path in guard.live() if path.suffix in guard.CODE]
    old = [rel for rel in old if rel not in new]
    if sum(lines(guard.read(guard.ROOT / rel)) for rel in old) < MIN_REPO:
        return []
    texts = {rel: named(guard.read(guard.ROOT / rel)) for rel in new | changed}
    old_modules = {module(rel) for rel in old} | {part for rel in old for part in Path(rel).parent.parts}
    old_names = {name for name, files in guard.index().items() if len(guard.words(name)) > 1 and files - new}

    def uses(rel: str, modules: set, names: set) -> bool:
        imported, specific = texts[rel]
        return bool(imported & modules or specific & (names | {m for m in modules if len(guard.words(m)) > 1}))

    block = {rel: rel for rel in new}                     # new files that name each other are one block

    def top(rel: str) -> str:
        while block[rel] != rel:
            rel = block[rel]
        return rel

    for rel in new:
        for other in new:
            if rel != other and uses(rel, {module(other)}, set()):
                block[top(rel)] = top(other)
    joined = {top(rel) for rel in new if uses(rel, old_modules, old_names)}
    joined |= {top(rel) for rel in new if any(uses(file, {module(rel)}, set()) for file in changed)}
    blocks: dict[str, list] = {}
    for rel in new:
        if top(rel) not in joined:
            blocks.setdefault(top(rel), []).append(rel)
    sized = [(sum(lines(guard.read(guard.ROOT / rel)) for rel in files), sorted(files)) for files in blocks.values()]
    return sorted((item for item in sized if item[0] >= MIN_ISLAND), reverse=True)


def check(strict: bool) -> int:
    found = islands()
    if not found:
        return 0
    state = (guard.home() or guard.ROOT / ".git") / STATE
    mark = hashlib.sha1(json.dumps(found).encode()).hexdigest()
    if not strict and state.parent.is_dir():
        if mark in json.loads(guard.read(state) or "[]"):
            return 0
        state.write_text(json.dumps([mark]), encoding="utf-8")
    known = guard.index()
    for size, files in found:
        print(f"ISLAND: {size} lines of new code in {len(files)} file(s) use nothing this repo already had, and "
              f"nothing here uses them:\n" + "\n".join("  " + rel for rel in files[:12]))
        close = [hit for rel in files[:6] for hit in guard.nearest(
            Path(rel).stem, guard.TOP.findall(guard.read(guard.ROOT / rel)), known) if hit[0] not in files]
        for file, shared, _ in sorted(set((f, tuple(s), ()) for f, s, _ in close))[:5]:
            print(f"  existing code with the same words ({', '.join(shared)}): {file}")
    print("That is what a rebuild looks like. Three ways out. If existing code already does this job, use it and "
          "delete the new files. If this is new work, join it to the code that will call it. If it is a deliberate "
          f"second build, that is {guard.OWNER}'s decision, not yours: they add its folder to {guard.ALLOWED}. Ask them, say "
          "so in your final message, and do not build further on it until they answer."
          + ("" if strict else " Reported once; it will not block again unless the island changes."))
    return 1


def selftest() -> int:
    import contextlib
    import io
    import tempfile
    for name in [name for name in os.environ if name.startswith("GIT_")]:   # a pre-commit hook's index is not the fixture's
        del os.environ[name]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = guard.ROOT = Path(tmp).resolve()
        (root / "src/app").mkdir(parents=True)
        (root / "config").mkdir()
        filler = "".join(f"    total_{i} = value + {i}\n" for i in range(170))
        (root / "src/app/price_store.py").write_text("def load_prices(value):\n" + filler * 2 + "    return value\n", encoding="utf-8")
        # 2026-12-04: a fixture repo must not take the machine's signing, hooks, template or line-end config
        for args in (["init", "-q", "--template="], ["add", "."], ["commit", "-qm", "x"]):
            subprocess.run(["git", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=" + os.devnull, "-c", "core.autocrlf=false",
                            "-c", "core.safecrlf=false", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=root, capture_output=True)

        def run(strict=False):
            with contextlib.redirect_stdout(io.StringIO()):
                return check(strict)

        (root / "src/fast").mkdir()
        (root / "src/fast/engine.py").write_text("def fetch(value):\n" + filler + "    return value\n", encoding="utf-8")
        (root / "src/fast/runner.py").write_text("from fast import engine\n\ndef go(value):\n    return engine.fetch(value)\n", encoding="utf-8")
        cases = [("a block of new code that uses nothing", run(), 1),
                 ("the same island again, already reported", run(), 0),
                 ("the same island, --strict", run(True), 1)]
        (root / guard.ALLOWED).write_text("src/fast\n", encoding="utf-8")
        cases.append(("an island the owner allowed", run(True), 0))
        (root / guard.ALLOWED).unlink()
        (root / "src/fast/runner.py").write_text(
            "from fast import engine\nfrom app import price_store\n\ndef go(value):\n    return engine.fetch(price_store.load_prices(value))\n",
            encoding="utf-8")
        cases.append(("one file imports existing code, so its block is joined", run(True), 0))
        (root / "src/fast/runner.py").unlink()
        (root / "src/fast/engine.py").write_text("def fetch(value):\n    return value\n", encoding="utf-8")
        cases.append(("a small new file that uses nothing", run(True), 0))
        # in a git worktree .git is a file: an island there must still be reported once, not at every reply's end
        subprocess.run(["git", "worktree", "add", "-q", str(root / "tree"), "-b", "tree"], cwd=root, capture_output=True)
        guard.ROOT = root / "tree"
        (guard.ROOT / "src/fast").mkdir(parents=True)
        (guard.ROOT / "src/fast/engine.py").write_text("def fetch(value):\n" + filler + "    return value\n", encoding="utf-8")
        cases += [("an island in a git worktree", run(), 1), ("the same island there, already reported", run(), 0)]
        # a merge under way: a stand-alone file the other branch brings in is not this session's new code; one of its own is
        mine = lambda *args: subprocess.run(["git", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=" + os.devnull, "-c", "core.autocrlf=false",  # noqa: E731
                                             "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=guard.ROOT, capture_output=True)
        mine("add", "."), mine("commit", "-qm", "theirs")
        mine("checkout", "-q", "-b", "ours", "HEAD~1"), mine("commit", "-q", "--allow-empty", "-m", "ours")
        mine("merge", "-q", "--no-commit", "--no-ff", "tree")
        cases += [("a merge is under way, with the file in it", int((guard.ROOT / "src/fast/engine.py").is_file()), 1),
                  ("a stand-alone file a merge brings in", run(True), 0)]
        (guard.ROOT / "src/slow").mkdir()
        (guard.ROOT / "src/slow/motor.py").write_text("def fetch(value):\n" + filler + "    return value\n", encoding="utf-8")
        cases.append(("an island of the session's own, written during a merge", run(True), 1))
        # 2026-12-26: merging master into a branch staged master's own new files as "A"; they were built and checked
        # there, so a merge must not stand them up as this commit's island
        guard.ROOT = root
        (root / "src/fast").mkdir(exist_ok=True)
        (root / "src/fast/engine.py").write_text("def fetch(value):\n" + filler + "    return value\n", encoding="utf-8")
        g = ["git", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=" + os.devnull, "-c", "user.name=t", "-c", "user.email=t@t"]
        for args in (["checkout", "-qb", "side"], ["add", "src"], ["commit", "-qm", "side"], ["checkout", "-q", "-"],
                     ["merge", "-q", "--no-ff", "--no-commit", "side"]):
            subprocess.run([*g, *args], cwd=root, capture_output=True)
        cases.append(("a merge that brings the other branch's new file", run(True), 0))
        problems = [f"{label}: wanted {want}, got {got}" for label, got, want in cases if got != want]
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("ISLAND CHECK " + ("FAILED" if problems else f"OK ({len(cases)} cases)"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(selftest() if "--selftest" in sys.argv else check("--strict" in sys.argv))
