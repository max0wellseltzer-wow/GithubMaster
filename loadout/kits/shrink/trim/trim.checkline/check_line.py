"""A check line for a compressed note: four facts code took from the note, kept as its last line.

    python check_line.py add <file>      # writes or renews the last line: check: decisions=3 sum=95/2 neg=never:1,not:2 words=keep,not,pick
    python check_line.py verify <file>   # exit 0 the note still matches, 1 a field differs (named), 2 nothing was verified

decisions  lines that hold a decision word: pick, choose, use, keep, drop, avoid, skip, reject, add, remove, allow,
           deny, enable, disable, always, never, not
sum        every number in the note added up, exact (a fraction when it is not whole)
neg        each negation word in the note and how often it stands there
words      the decision words themselves, in the order they stand. A count does not change when a decision is
           flipped (a test on 2026-11-24: 0 of 5 flips caught by the count); the words do (keep -> drop)

The note is the whole file except its last check line, so text added after that line counts as a change.
Exit 2 means no check line, a file that cannot be read, or the tool failed; it never means the note is valid.
Not caught: two numbers swapped or changed so the sum stays (keep 5, not 60 -> keep 60, not 5), a sign or a
unit suffix changed (-5 -> 5, 12k -> 12M), inflected decision words (dropped, kept, picked, using are not
counted), a decision flipped with a word not in the list (ship -> hold), what a decision is about (pick jq -> pick
sed). A check line written before `words` existed says nothing about the words: verify reports it, add renews it.
Standard library only; stands alone.
"""

import argparse
import os
import re
import shutil
import sys
from fractions import Fraction
from pathlib import Path

DECIDES = re.compile(r"\b(?:pick|choose|use|keep|drop|avoid|skip|reject|add|remove|allow|deny|enable|disable|always|never|not)\b", re.I)
NEGATES = re.compile(r"\b(?:not|never|no|none|without|cannot)\b|n['’]t\b", re.I)
NUMBER = re.compile(r"\d+(?:\.\d+)?")
LINE = re.compile(r"^check: decisions=(\S+) sum=(\S+) neg=(\S+)(?: words=(\S+))?[ \t]*\r?(?:\n|\Z)", re.M)
FIELDS = ("decisions", "sum", "neg", "words")


def fields(note: str) -> tuple:
    words = [word.lower().replace("’", "'") for word in NEGATES.findall(note)]
    return (str(sum(1 for line in note.splitlines() if DECIDES.search(line))),
            str(sum(map(Fraction, NUMBER.findall(note)))),
            ",".join(f"{word}:{words.count(word)}" for word in sorted(set(words))) or "-",
            ",".join(word.lower() for word in DECIDES.findall(note)) or "-")


def split(text: str) -> tuple:
    """(the note without its last check line, the fields that line held or None; `words` is None in an older line)."""
    found = None
    for found in LINE.finditer(text):
        pass
    return (text[:found.start()] + text[found.end():], found.groups()) if found else (text, None)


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
        if note and not note.endswith("\n"):
            note += end
        real = args.file.resolve()                 # a note reached through a link stays a link; its mode is kept
        spare = real.with_name(real.name + ".tmp")                     # the note is replaced whole or not at all
        with open(spare, "w", encoding="utf-8", newline="") as handle:
            handle.write(note + line + end)
        shutil.copymode(real, spare)
        os.replace(spare, real)
        print(line)
        return 0
    if held is None:
        print(f"UNCHECKED: {args.file} has no check line; nothing says it still reads as written")
        return 2
    differs = [f"{name} was {was or 'not recorded (an older check line)'}, is now {value}"
               for name, was, value in zip(FIELDS, held, now) if was != value]
    print(f"CHANGED: {args.file}: " + "; ".join(differs) if differs else f"OK: {args.file} matches its check line")
    return 1 if differs else 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(errors="backslashreplace")              # a path the console cannot print still prints
        getattr(sys, "set_int_max_str_digits", int)(0)                 # a long digit run is a number, not a crash
        code = main()
    except Exception as error:                                         # exit 1 is kept for "a field differs"
        print(f"check_line: failed, nothing verified: {error!r}")
        code = 2
    sys.exit(code)
