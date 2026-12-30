"""cache.stub: Moves the long sections of a start file into docs/ and leaves a one-line pointer in their place.

    python -S -B cache_stub.py FILE --over N            prints the sections over N bytes and the pointer that would replace each
    python -S -B cache_stub.py FILE --over N --apply    writes each such section to docs/<file stem>.<slug>.md, then the pointer
    python cache_stub.py --selftest

Card 160, bred from cache.startfile x reads.outline (graft: startfile guards the size by warning; this writes the fix).
A section is the text from a "## " heading to the next one, a `## ` inside a code block being no heading; text before
the first heading never moves. Dry run by default: the file is not touched unless --apply is given. The moved text is
not lost: it stays in docs/, which is read when a question needs it, in a file of its own (one that is there with other
text is never written over). A pointer is one line of about 100 bytes that keeps the heading. The dry run marks a
section that holds rules (never, must, do not): a rule nobody reads protects nothing, so such a one is better shortened
by hand. Silent when no section is over N.
Builds the core only: it splits on level-2 headings only and does not check that the pointers are followed; the card's
dies-if (pointers not followed on 5 of 10 questions) is the test. Cost every session: saves the bytes of each moved
section at start, costs about 100 bytes a moved section; nothing runs at start. Measured: not measured.
"""

from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path

HEAD = re.compile(r"^## (.+)$", re.M)
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})", re.M)
RULES = re.compile(r"\b(never|always|must|do not|don't|forbidden|not allowed)\b", re.I)


def fenced(text: str) -> list:
    """(start, end) of every code block; one that is never closed runs to the end, as Markdown has it."""
    out, opened = [], None
    for mark in FENCE.finditer(text):
        if opened is None:
            opened = mark
        elif mark[1].startswith(opened[1]) and not text[mark.end():].split("\n", 1)[0].strip():
            out.append((opened.start(), mark.end()))
            opened = None
    return out + ([(opened.start(), len(text))] if opened else [])


def sections(text: str) -> list:
    """(heading, body) for each "## " section, in order; the body runs to the next heading."""
    blocks = fenced(text)
    marks = [m for m in HEAD.finditer(text) if not any(a <= m.start() < b for a, b in blocks)]
    out = []
    for n, mark in enumerate(marks):
        end = marks[n + 1].start() if n + 1 < len(marks) else len(text)
        out.append((mark.group(1).strip(), text[mark.start():end]))
    return out


def slug(heading: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", heading.lower()).strip("-") or "section"


def plan(path: Path, over: int, text: str) -> list:
    """(heading, bytes, pointer file name, body) for each section over the limit."""
    out, taken = [], set()
    for head, body in sections(text):
        if len(body.encode("utf-8")) <= over:
            continue
        n, target = 1, f"docs/{path.stem}.{slug(head)}.md"
        while target in taken or (path.parent / target).is_file() and (path.parent / target).read_text(encoding="utf-8", errors="replace") != body:
            n += 1
            target = f"docs/{path.stem}.{slug(head)}-{n}.md"
        taken.add(target)
        out.append((head, len(body.encode("utf-8")), target, body))
    return out


def pointer(target: str, size: int, head: str) -> str:
    return f"## {head}\nRead {target} ({size} bytes) before anything this heading is about.\n\n"


def run(path: Path, over: int, apply: bool) -> int:
    text = path.read_text(encoding="utf-8")
    moves = plan(path, over, text)
    for head, size, target, body in moves:
        print(f"{head}: {size} bytes -> {target}")
        print("  pointer: " + " / ".join(pointer(target, size, head).split("\n")[:2]))
        if RULES.search(body):
            print("  holds rules (never, must...): shorten it by hand, or keep it")
        if apply:
            dest = path.parent / target
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(body, encoding="utf-8")
            text = text.replace(body, pointer(target, size, head), 1)
    if apply and moves:
        path.write_text(text, encoding="utf-8")
    return 0


def selftest() -> int:
    bad = []
    work = Path(tempfile.mkdtemp())
    start = work / "START.md"
    small = "## Small\nshort\n"
    big = "## Big Part\n" + "line of the long section\n" * 40
    start.write_text("intro line\n" + small + big, encoding="utf-8")
    original = start.read_text(encoding="utf-8")
    moves = plan(start, 200, original)
    bad += [f"{len(moves)} sections over 200 bytes, not 1"] * (len(moves) != 1)
    bad += ["the wrong section was picked"] * (moves and moves[0][0] != "Big Part")
    bad += ["a dry run changed the file"] * (run(start, 200, apply=False) != 0 or start.read_text(encoding="utf-8") != original)
    run(start, 200, apply=True)
    now = start.read_text(encoding="utf-8")
    bad += ["the small section was moved"] * ("## Small" not in now)
    bad += ["the moved section is still in the start file"] * ("line of the long section" in now)
    bad += ["the moved section is not in docs/"] * (not (work / "docs" / "START.big-part.md").is_file())
    bad += ["the pointer or its heading is missing"] * ("## Big Part\nRead docs/START.big-part.md" not in now)
    code = "## Never\nnever push\n```sh\n## not a heading\necho a\n```\n" + "more\n" * 60
    (work / "CODE.md").write_text("top\n" + code + "## Notes\n" + "a\n" * 200 + "## Notes\n" + "b\n" * 200, encoding="utf-8")
    run(work / "CODE.md", 200, apply=True)
    now = (work / "CODE.md").read_text(encoding="utf-8")
    bad += [f"a code block was cut at its own `## `, or the word Never is gone: {now[:200]!r}"] * (
        now.count("## Never\nRead docs/CODE.never.md") != 1 or (work / "docs/CODE.never.md").read_text(encoding="utf-8") != code)
    kept = [(work / f"docs/CODE.{n}.md").read_text(encoding="utf-8") if (work / f"docs/CODE.{n}.md").is_file() else "" for n in ("notes", "notes-2")]
    bad += ["of two sections with one name one was lost"] * (["a\n" in k for k in kept] != [True, False] or "b\n" not in kept[1])
    quiet = work / "QUIET.md"
    quiet.write_text("## Only\nshort\n", encoding="utf-8")
    bad += ["a file with no long section was changed"] * (run(quiet, 200, apply=True) != 0 or
                                                          quiet.read_text(encoding="utf-8") != "## Only\nshort\n")
    print("cache.stub " + ("FAILED" if bad else "OK"))
    for item in bad:
        print("  " + item)
    return 1 if bad else 0


def main(argv: list) -> int:
    if not argv or "--over" not in argv:
        print("usage: cache_stub.py FILE --over N [--apply]")
        return 2
    over = int(argv[argv.index("--over") + 1])
    return run(Path(argv[0]), over, apply="--apply" in argv)


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv[1:]))
