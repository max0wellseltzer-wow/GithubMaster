"""cache.stub: Moves the long sections of a start file into docs/ and leaves a one-line pointer in their place.

    python -S -B cache_stub.py FILE --over N            prints the sections over N bytes and the pointer that would replace each
    python -S -B cache_stub.py FILE --over N --apply    writes each such section to docs/<file stem>.<slug>.md, then the pointer
    python cache_stub.py --selftest

Card 160, bred from cache.startfile x reads.outline (graft: startfile guards the size by warning; this writes the fix).
A section is the text from a "## " heading to the next one; text before the first heading never moves. Dry run by
default: the file is not touched unless --apply is given. The moved text is not lost: it stays in docs/, which is read
when a question needs it. A pointer is one line, about 80 bytes. Silent when no section is over N.
Builds the core only: it splits on level-2 headings only and does not check that the pointers are followed; the card's
dies-if (pointers not followed on 5 of 10 questions) is the test. Cost every session: saves the bytes of each moved
section at start, costs about 80 bytes a moved section; nothing runs at start. Measured: not measured.
"""

from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path

HEAD = re.compile(r"^## (.+)$", re.M)


def sections(text: str) -> list:
    """(heading, body) for each "## " section, in order; the body runs to the next heading."""
    marks = list(HEAD.finditer(text))
    out = []
    for n, mark in enumerate(marks):
        end = marks[n + 1].start() if n + 1 < len(marks) else len(text)
        out.append((mark.group(1).strip(), text[mark.start():end]))
    return out


def slug(heading: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", heading.lower()).strip("-") or "section"


def plan(path: Path, over: int, text: str) -> list:
    """(heading, bytes, pointer file name, body) for each section over the limit."""
    stem = path.stem
    return [(head, len(body.encode("utf-8")), f"docs/{stem}.{slug(head)}.md", body)
            for head, body in sections(text) if len(body.encode("utf-8")) > over]


def pointer(target: str, size: int) -> str:
    return f"## moved: see {target} ({size} bytes)\n"


def run(path: Path, over: int, apply: bool) -> int:
    text = path.read_text(encoding="utf-8")
    moves = plan(path, over, text)
    for head, size, target, body in moves:
        print(f"{head}: {size} bytes -> {target}")
        print("  pointer: " + pointer(target, size).rstrip())
        if apply:
            dest = path.parent / target
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(body, encoding="utf-8")
            text = text.replace(body, pointer(target, size), 1)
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
    bad += ["the pointer is missing"] * ("## moved: see docs/START.big-part.md" not in now)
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
