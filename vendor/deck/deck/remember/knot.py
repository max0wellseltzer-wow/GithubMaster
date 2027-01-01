"""Knot: a word language that ties Deck's look blocks into one call.

Today's lessons: a model turn re-reads the whole context (~$0.11 each, measured on Max's PC), so turns, not bytes,
are the cost; and plain words cost fewer tokens than symbols or JSON (6-8 tokens a command as words, 9 as glyphs,
21 as JSON). A look streak (find, then open three hits, then read one function) is four turns. Knot is that streak
written as one line, run by code in one call, with the C++ engine under each block when it is built:

    find slot give | files | top 3 | outline
    outline deck/sessions/live.py | grep slot ; show deck/sessions/live.py give
    find fuse admit then files then show admit          (`then` is `|`, `and` is `;`: words all the way)

A stage gets the rows of the stage before it. A verb that takes a FILE and is given none runs once per file in its
input (outline, show NAME, find WORDS within those files). `deck knot words` prints the vocabulary; `deck knot cost
LINE` says how many separate calls the line stands for.
"""
import os
import re
import sys

from deck.remember import blocks

CAP = 300
LOC = re.compile(r"^(?P<path>[^\s:]+\.\w+)(?::\d+)?(?::|$)")

WORDS = {  # verb: (what it does, how it takes input)
    "find": ("find WORDS: names, definitions, lines holding every word; given files, only inside them", "source/filter"),
    "map": ("map [DIR]: folders two deep, files one deep, with line counts", "source"),
    "where": ("where: branch, ahead/behind, changed files, last commits", "source"),
    "outline": ("outline [FILE]: classes, functions, headings with line numbers; per input file", "per file"),
    "show": ("show [FILE] NAME: just that definition's body; per input file", "per file"),
    "files": ("files: the distinct files the rows point at, in order", "rows"),
    "top": ("top N: the first N rows", "rows"),
    "grep": ("grep WORD...: rows holding every word (any case)", "rows"),
    "drop": ("drop WORD...: rows holding none of the words", "rows"),
    "defs": ("defs: rows that are definitions (def, class, function, heading)", "rows"),
    "count": ("count: how many rows", "rows"),
}


def split(line: str) -> list:
    """Pipelines (by ; or `and`), each a list of stages (by | or `then`), each a list of words."""
    out = []
    for pipe in re.split(r"\s*;\s*|\s+and\s+", line.strip()):
        stages = [s.split() for s in re.split(r"\s*\|\s*|\s+then\s+", pipe) if s.split()]
        if stages:
            out.append(stages)
    return out


def _text(b) -> list:
    s = b.decode("utf-8", "replace") if isinstance(b, bytes) else str(b)
    return [r for r in s.split("\n") if r != ""]


def _paths(rows: list) -> list:
    seen = []
    for r in rows:
        m = LOC.match(r.lstrip("= "))
        p = m.group("path") if m else ""
        if p and p not in seen and os.path.isfile(p):
            seen.append(p)
    return seen


def _block(args: list) -> list:
    """One block call (the engine when built, its Python twin otherwise); counted as one call a session would make."""
    _block.calls += 1
    return _text(blocks.run(args))


_block.calls = 0


def stage(words: list, rows: list | None) -> list:
    verb, args = words[0].lower(), words[1:]
    has_input = rows is not None
    files_in = _paths(rows or [])
    if verb == "find":
        if has_input and files_in:  # inside the given files only: what a grep per file would answer
            ws = [blocks.lower(blocks.enc(w)) for w in args]
            out = []
            for p in files_in:
                _block.calls += 1
                b = blocks.read(p) or b""
                out += [f"{p}:{i}: " + ln.strip().decode("utf-8", "replace")[:160]
                        for i, ln in enumerate(blocks.lines(b), 1) if all(w in blocks.lower(ln) for w in ws)]
            return out or ["none"]
        return _block(["find"] + args)
    if verb == "map":
        return _block(["map"] + args[:1])
    if verb == "where":
        return _block(["where"])
    if verb == "outline":
        targets = args[:1] or files_in
        if len(targets) == 1 and args:
            return _block(["outline", targets[0]])
        return [row for p in targets for row in [f"== {p}"] + _block(["outline", p])]
    if verb == "show":
        if len(args) >= 2:
            return _block(["show", args[0], args[1]])
        if not args:
            return ["knot: show NAME (after files) or show FILE NAME"]
        out = []
        for p in files_in:
            got = _block(["show", p, args[0]])
            if got and not got[0].startswith("deck x show:"):
                out += [f"== {p}"] + got
        return out or [f"knot: no definition of {args[0]} in the {len(files_in)} file(s) given"]
    rows = rows or []
    if verb == "files":
        return files_in
    if verb == "top":
        return rows[:int(args[0]) if args and args[0].isdigit() else 10]
    if verb == "grep":
        ws = [w.lower() for w in args]
        return [r for r in rows if all(w in r.lower() for w in ws)]
    if verb == "drop":
        ws = [w.lower() for w in args]
        return [r for r in rows if not any(w in r.lower() for w in ws)]
    if verb == "defs":
        return [r for r in rows if re.search(r"(^|:\s|L\d+\s+)\s*(async def|def|class|function|fn|struct|#+)\s", r)]
    if verb == "count":
        return [str(len(rows))]
    near = min(WORDS, key=lambda w: _dist(w, verb))
    return [f"knot: no verb {verb!r} (did you mean {near}?); deck knot words"]


def _dist(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def run(line: str) -> tuple:
    """(text, block calls it made). Each pipeline's rows pass stage to stage; pipelines print one after another."""
    _block.calls = 0
    out = []
    for stages in split(line):
        rows = None
        for words in stages:
            rows = stage(words, rows)
        if len(split(line)) > 1:
            out.append("## " + " | ".join(" ".join(w) for w in stages))
        out += rows or ["none"]
    if len(out) > CAP:
        out = out[:CAP] + [f"... {len(out) - CAP} more rows (add `top N` or `grep WORD`)"]
    return "\n".join(out), _block.calls


def main(a: list) -> int:
    if not a or a[0] in ("words", "help"):
        for w, (what, how) in WORDS.items():
            print(f"  {what:<84} [{how}]")
        print("  join stages with | or then; pipelines with ; or and")
        return 0
    if a[0] == "cost":
        text, calls = run(" ".join(a[1:]))
        print(f"one knot call stood for {calls} block call(s): {max(0, calls - 1)} turn(s) saved")
        return 0
    text, _ = run(" ".join(a))
    sys.stdout.buffer.write(text.encode("utf-8", "replace") + b"\n")
    return 0
