"""index.rank: Ranks the definitions of a Python file by what this session has read, and prints them cut to a token budget.

    python -S -B .claude/hooks/index_rank.py <file> [--budget N]   one line each, "line  signature", best first (N tokens, 400 by default)
    python -S -B .claude/hooks/index_rank.py read <file>           adds a file to the read log
    python index_rank.py --selftest

The read log is index.reads.json in the git folder: the files this session read, added by `read`. A definition scores
one point for each logged file whose text names it as a whole word, and one more when its name is public (no leading
underscore). Definitions print in score order, ties in file order, and stop at the first one that would pass the
budget (a token is 4 characters). A file with no definitions prints nothing.
Why: card 189 (index.defs x reads.search, heterosis): definitions ranked by what the session just read, not only by
global counts. Parents: index.defs (card 022) and reads.search (the read log).
Cost every session: nothing at start; N tokens only when a person or a preset runs it.
Quality floor (card 189): every public definition of a named file stays findable. Not met below the budget that fits
them all, since the lowest-scored lines are cut first. Kill test: the top 10 hold the needed definition less often
than index.defs does, on 20 edits.
Measured: not measured.
Builds the core only: the read log is fed by `read` alone, not by reads.search, and the definitions come from ast.
"""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

RECORD = "index.reads.json"


def rank_defs(source: str) -> list:
    """(line, name, head) for each def and class in the source, at any depth, in file order."""
    lines = source.splitlines()
    found = [(node.lineno, node.name, lines[node.lineno - 1].strip())
             for node in ast.walk(ast.parse(source))
             if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
    return sorted(found)


def rank_score(name: str, logged: list) -> int:
    seen = sum(1 for text in logged if re.search(rf"\b{re.escape(name)}\b", text))
    return seen + (0 if name.startswith("_") else 1)


def rank_pick(top: Path, path: Path, budget: int) -> list:
    defs = rank_defs(path.read_text(encoding="utf-8", errors="replace"))
    logged = [(top / rel).read_text(encoding="utf-8", errors="replace")
              for rel in kit.load(top, RECORD, []) if (top / rel).is_file()]
    order = sorted(defs, key=lambda d: (-rank_score(d[1], logged), d[0]))
    picked, used = [], 0
    for line, _name, head in order:
        cost = max(1, len(head) // 4)
        if used + cost > budget:
            break
        picked.append((line, head))
        used += cost
    return picked


def rank_read(top: Path, path: Path) -> None:
    rel = path.relative_to(top).as_posix()
    log = kit.load(top, RECORD, [])
    if rel not in log:
        log.append(rel)
    kit.save(top, RECORD, log)


def rank_cli(argv: list) -> int:
    if not argv:
        print("index.rank: give a file, or: read <file>")
        return 2
    if argv[0] == "read":
        path = Path(argv[1]).resolve()
        rank_read(kit.root({"cwd": str(path.parent)}).resolve(), path)
        return 0
    budget = int(argv[argv.index("--budget") + 1]) if "--budget" in argv else 400
    path = Path(argv[0]).resolve()
    top = kit.root({"cwd": str(path.parent)}).resolve()
    for line, head in rank_pick(top, path, budget):
        print(f"{argv[0]}:{line}  {head}")
    return 0


def selftest() -> int:
    top, bad = kit.sandbox().resolve(), []
    code = top / "mod.py"
    code.write_text("def public_one():\n    pass\n\ndef _private_two():\n    pass\n\n"
                    "def public_three():\n    pass\n", encoding="utf-8")
    if len(rank_pick(top, code, 1000)) != 3:
        bad.append("expected 3 definitions with a large budget")
    other = top / "notes.py"
    other.write_text("public_three is used here\n", encoding="utf-8")
    rank_read(top, other)
    if rank_pick(top, code, 1000)[0][1] != "def public_three():":
        bad.append("the definition the read log names did not rank first")
    if len(rank_pick(top, code, 5)) >= 3:
        bad.append("a budget of 5 tokens did not cut the list")
    plain = top / "plain.py"
    plain.write_text("x = 1\n", encoding="utf-8")
    if rank_pick(top, plain, 1000):
        bad.append("a file with no definitions printed some")
    return kit.report("index.rank", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(rank_cli(sys.argv[1:]))
