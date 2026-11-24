"""A check line for a compressed note: three facts code counted from the note, kept as its last line.

    python check_line.py add <file>      # writes or renews the last line: check: decisions=3 sum=95/2 neg=never:1,not:2
    python check_line.py verify <file>   # exit 0 the note still matches, 1 a field differs (named), 2 no check line

decisions  lines that hold one of the words pick, use, keep, drop, never, not
sum        every number in the note added up, exact (a fraction when it is not whole)
neg        each negation word in the note and how often it stands there

Not caught: two numbers changed so the sum stays, a decision word swapped for another (keep for drop), a
"not" moved to another line, words reordered. Standard library only; stands alone.
"""

import argparse
import re
import sys
from fractions import Fraction
from pathlib import Path

DECIDES = re.compile(r"\b(?:pick|use|keep|drop|never|not)\b", re.I)
NEGATES = re.compile(r"\b(?:not|never|no|none|without|cannot)\b|n['’]t\b", re.I)
NUMBER = re.compile(r"\d+(?:\.\d+)?")
LINE = re.compile(r"(?:\A|\n)check: decisions=(\S+) sum=(\S+) neg=(\S+)\s*\Z")
FIELDS = ("decisions", "sum", "neg")


def fields(note: str) -> tuple:
    words = [word.lower().replace("’", "'") for word in NEGATES.findall(note)]
    return (str(sum(1 for line in note.splitlines() if DECIDES.search(line))),
            str(sum(map(Fraction, NUMBER.findall(note)))),
            ",".join(f"{word}:{words.count(word)}" for word in sorted(set(words))) or "-")


def split(text: str) -> tuple:
    """(the note without its check line, the three fields that line held or None)."""
    found = LINE.search(text)
    return (text[:found.start()], found.groups()) if found else (text, None)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["add", "verify"])
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        with open(args.file, encoding="utf-8", newline="") as handle:      # newline="": line ends stay as they are
            text = handle.read()
    except (OSError, UnicodeDecodeError) as error:
        print(f"check_line: cannot read {args.file}: {error}")
        return 2
    note, held = split(text)
    now = fields(note)
    if args.command == "add":
        end = "\r\n" if "\r\n" in text else "\n"
        line = "check: " + " ".join(f"{name}={value}" for name, value in zip(FIELDS, now))
        with open(args.file, "w", encoding="utf-8", newline="") as handle:
            handle.write(note.rstrip("\r\n") + end + line + end)
        print(line)
        return 0
    if held is None:
        print(f"UNCHECKED: {args.file} has no check line; nothing says it still reads as written")
        return 2
    differs = [f"{name} was {was}, is now {value}" for name, was, value in zip(FIELDS, held, now) if was != value]
    print(f"CHANGED: {args.file}: " + "; ".join(differs) if differs else f"OK: {args.file} matches its check line")
    return 1 if differs else 0


if __name__ == "__main__":
    sys.exit(main())
