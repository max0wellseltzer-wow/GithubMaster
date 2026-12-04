"""index.inverted: Prints the heading path that holds a word, from one word table and one section table.

    python -S -B .claude/hooks/index_inverted.py build <file.md> ...   reads the files, keeps both tables in the git folder (index.inverted.json)
    python -S -B .claude/hooks/index_inverted.py <word>                one "file: heading > heading" line per distinct place; nothing on a miss
    python index_inverted.py --selftest

The section table lists each markdown heading with its line and its path (the headings above it, joined by " > ").
The word table lists, for each word of two or more letters, the file and line of each line holding it. A word's place
is the heading nearest above its line; a word on a heading line belongs to that heading.
Why: card 191 (index.words x index.sections, crossover): a word answers with its heading, not a line. Parents:
index.words (the word table, rebuilt here) and index.sections (the heading table, rebuilt here).
Cost every session: 0 at start; the build reads each named file once; a query reads the saved tables only.
Quality floor (card 191): every word hit maps to one heading (by construction). Kill test: the heading is wrong in
more than 2 of 30 spot checks.
Measured: not measured.
Builds the core only: its own tables, not the index.words and index.sections pieces; a "#" line inside a code fence counts as a heading.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

RECORD = "index.inverted.json"
HEAD = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")
WORD = re.compile(r"[a-z][a-z0-9_]+")


def inv_sections(lines: list) -> list:
    """[(line, heading path)] for each markdown heading, the path being its parents' titles joined by ' > '."""
    stack, out = [], []
    for n, line in enumerate(lines, 1):
        found = HEAD.match(line)
        if found:
            stack = stack[: len(found.group(1)) - 1] + [found.group(2)]
            out.append((n, " > ".join(stack)))
    return out


def inv_heading_at(sections: list, n: int) -> str:
    found = ""
    for line, path in sections:
        if line > n:
            break
        found = path
    return found


def inv_build(top: Path, names: list) -> int:
    record = {"sections": {}, "words": {}}
    for name in names:
        lines = (top / name).read_text(encoding="utf-8", errors="replace").splitlines()
        record["sections"][name] = inv_sections(lines)
        for n, line in enumerate(lines, 1):
            for word in set(WORD.findall(line.lower())):
                record["words"].setdefault(word, []).append([name, n])
    kit.save(top, RECORD, record)
    return len(names)


def inv_find(top: Path, word: str) -> list:
    record = kit.load(top, RECORD)
    places = {f"{name}: {inv_heading_at(record.get('sections', {}).get(name, []), n) or '(no heading above)'}"
              for name, n in record.get("words", {}).get(word.lower(), [])}
    return sorted(places)


def inv_cli(argv: list) -> int:
    top = kit.root({"cwd": str(Path.cwd())})
    if argv[0] == "build":
        names = [str(Path(name).resolve().relative_to(top)) for name in argv[1:]]
        print(f"index.inverted: {inv_build(top, names)} file(s) indexed")
        return 0
    for place in inv_find(top, argv[0]):
        print(place)
    return 0


def selftest() -> int:
    top, bad = kit.sandbox().resolve(), []
    (top / "doc.md").write_text("# Guide\nintro text about tokens\n## Setup\ninstall the widget\n"
                                "## Usage\nrun widget now\n### Options\nthe flag widget\n", encoding="utf-8")
    inv_build(top, ["doc.md"])
    if inv_find(top, "install") != ["doc.md: Guide > Setup"]:
        bad.append(f"install gave {inv_find(top, 'install')}")
    if inv_find(top, "intro") != ["doc.md: Guide"]:
        bad.append(f"intro gave {inv_find(top, 'intro')}")
    if inv_find(top, "flag") != ["doc.md: Guide > Usage > Options"]:
        bad.append(f"flag gave {inv_find(top, 'flag')}")
    if len(inv_find(top, "widget")) != 3:
        bad.append(f"widget gave {inv_find(top, 'widget')}, want three headings")
    if inv_find(top, "zebra"):
        bad.append("a word in no file was reported")
    return kit.report("index.inverted", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(inv_cli(sys.argv[1:]) if sys.argv[1:] else 2)
