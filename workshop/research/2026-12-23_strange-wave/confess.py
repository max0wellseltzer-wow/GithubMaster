"""confess.py: what each piece does that it never admits (lexicon idea 109, the RESIDUE reader).

Take what a piece's code can do, take away what its own words say it does; the residue is what a reader of the
description would never guess. Seven deeds are looked for, in the code that runs live (selftests left out): it goes to
the network, starts a model, deletes files, changes git history or the index, refuses a call, kills a process, or
obeys a GHM_ switch in the environment (GHM_OWNER, the owner's name every piece shares, is left out).

    python -B confess.py             the unadmitted deeds, one line each, with the line that does it
    python -B confess.py --count     how many pieces do each deed, and how many own up
    python -B confess.py --selftest

A deed is ADMITTED when any docstring or README of the piece uses one of its words. A script reads code, not intent:
each row is a line to look at, not a charge. Reads files only.
"""
from __future__ import annotations

import ast
import re
import sys
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ADMITS = {
    "goes to the network": r"network|http|url|api|fetch|download|online|web|github|server|ollama|remote",
    "starts a model": r"claude -p|headless|model|haiku|sonnet|opus|asks claude|a claude|paid|judge",
    "deletes files": r"delet|remov|clean|drop|prun|clear|sweep|wipe|purg|gone|rotat|expire|forget|uninstall|re(built|written) whole|take[sn]? (out|off)",
    "changes git": r"commit|push|stage|stash|branch|checkout|worktree|reset|git add|merge|bundle|ref\b",
    "refuses a call": r"refus|block|den(y|ie)|ask|stop|\bh[oe]ld|sent back|sends? back|sends it back|fence|cannot",
    "kills a process": r"kill|stop|end[s]? |terminat|orphan|time limit|timeout",
}
GIT = {"commit", "push", "reset", "stash", "checkout", "add", "rm", "merge", "rebase", "update-ref", "worktree", "branch"}


def live(tree: ast.Module) -> list[ast.AST]:
    """Every node outside a selftest, its helpers' names being what tells: selftest, test_*, _demo."""
    out, stack = [], [tree]
    while stack:
        node = stack.pop()
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and re.search(r"selftest|^_?test|demo|sandbox|fixture", node.name):
            continue
        out.append(node)
        stack += ast.iter_child_nodes(node)
    return out


def text(node: ast.AST) -> list[str]:
    return [n.value for n in ast.walk(node) if isinstance(n, ast.Constant) and isinstance(n.value, str)]


def deeds(source: str) -> dict[str, int]:
    """{deed: the first line that does it} of one script; an environment switch is its own deed, `obeys NAME`."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        tree = ast.parse(source)
    found: dict[str, int] = {}

    def did(deed: str, node: ast.AST) -> None:
        found[deed] = min(found.get(deed, node.lineno), node.lineno)
    for node in live(tree):
        if isinstance(node, ast.List) and [ast.unparse(e) for e in node.elts[:2]] == ["'claude'", "'-p'"]:
            did("starts a model", node)
        if isinstance(node, ast.Call):
            name = ast.unparse(node.func)
            words = [w for a in node.args for w in text(a)]
            first = text(node.args[0]) if node.args else []
            if re.search(r"urlopen|HTTPS?Connection|create_connection", name):
                did("goes to the network", node)
            if name == "kit.ask" or (re.search(r"subprocess\.|Popen", name) and first and re.fullmatch(r"(.*/)?claude", first[0])) or (
                    name == "shutil.which" and first == ["claude"]):
                did("starts a model", node)
            if re.search(r"rmtree|os\.(remove|unlink)$|\.unlink$|\.rmdir$", name) and not re.search(r"tmp|temp|lock", ast.unparse(node)):
                did("deletes files", node)
            if re.search(r"(^|\.)_?(git|run|check_output|check_call|Popen)$", name) and GIT & set(words) and (
                    "git" in name or "git" in words):
                verb = next(w for w in words if not w.startswith("-") and w != "git")
                listing = {"--list", "list", "--show-current", "-l", "--contains", "--format"} & set(words)
                if verb in GIT and not listing and not any(w.startswith("--format") for w in words):
                    did("changes git", node)
            if name in ("kit.deny", "kit.block"):
                did("refuses a call", node)
            if name in ("os.kill", "os.killpg") and "0" not in [ast.unparse(a) for a in node.args[1:]]:
                did("kills a process", node)
            if name in ("os.environ.get", "os.getenv") and first and first[0].startswith("GHM_") and first[0] != "GHM_OWNER":
                did(f"obeys {first[0]}", node)
    return found


def admits(deed: str, words: str) -> bool:
    return deed[6:] in words if deed.startswith("obeys ") else bool(re.search(ADMITS[deed], words, re.I))


def confessions() -> list[tuple[str, str, str, bool]]:
    """(piece, deed, file:line, admitted) of every live deed of every piece."""
    out = []
    for made in sorted((ROOT / "loadout").rglob("install.py")):
        home = made.parent
        if "." not in home.name or "evals" in home.parts:
            continue
        scripts = sorted(home.glob("*.py"))
        sources = {p: p.read_text(encoding="utf-8", errors="replace") for p in scripts}
        words = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in home.glob("*.md"))
        for source in sources.values():
            tree = ast.parse(source)
            words += "\n".join(ast.get_docstring(n) or "" for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.FunctionDef)))
        for path, source in sources.items():
            if path.name == "install.py" or path.name.startswith("test_"):
                continue
            for deed, line in deeds(source).items():
                out.append((home.name, deed, f"{path.relative_to(ROOT).as_posix()}:{line}", admits(deed, words)))
    return out


def selftest() -> int:
    source = ('import os, shutil, urllib.request\ndef go(p):\n    shutil.rmtree(p)\n    urllib.request.urlopen("x")\n'
              '    git(p, "commit", "-m", "x")\n    git(p, "branch", "--list")\n    os.kill(1, 0)\n    return os.environ.get("GHM_X")\n'
              'def selftest():\n    os.kill(1, 9)\n')
    got = deeds(source)
    assert got == {"deletes files": 3, "goes to the network": 4, "changes git": 5, "obeys GHM_X": 8}, got
    assert admits("deletes files", "It removes old notes.") and not admits("deletes files", "It keeps notes.")
    assert admits("obeys GHM_X", "set GHM_X=1") and not admits("obeys GHM_X", "no switch")
    print("CONFESS OK")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    if argv and argv != ["--count"]:
        print(__doc__)
        return 2
    rows = confessions()
    if argv:
        for deed in [*ADMITS, "obeys"]:
            mine = [r for r in rows if r[1].startswith(deed)]
            print(f"{deed:26} {len({r[0] for r in mine}):4} pieces, {len({r[0] for r in mine if not r[3]}):3} never say so")
        return 0
    for name, deed, where, _ in [r for r in rows if not r[3]]:
        print(f"{name:26} {deed:30} {where}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
