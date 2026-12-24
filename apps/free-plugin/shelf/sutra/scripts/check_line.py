"""Check line for a compressed note: facts counted by code, kept as the note's last line.

    python3 check_line.py add NOTE      write or renew the last line
    python3 check_line.py verify NOTE   exit 0 matches, 1 a field changed (named), 2 no check line

Fields: decisions (lines holding a decision word), sum (all numbers added), neg (negation word counts),
words (decision words in order; a flip keep -> drop changes the words but not the count).
Not caught: swapped numbers with equal sum, changed sign or unit, inflected words (dropped, kept).
Standard library only.
"""
import re
import sys
from fractions import Fraction

DECIDE = re.compile(r"\b(?:pick|choose|use|keep|drop|avoid|skip|reject|add|remove|allow|deny|enable|disable|always|never|not)\b", re.I)
NEG = re.compile(r"\b(?:not|never|no|none|without|cannot)\b|n't\b", re.I)
TAG = "check: "
NAMES = ("decisions", "sum", "neg", "words")


def measure(note):
    lines = note.splitlines()
    negs = {}
    for w in NEG.findall(note):
        negs[w.lower()] = negs.get(w.lower(), 0) + 1
    total = sum((Fraction(n) for n in re.findall(r"\d+(?:\.\d+)?", note)), Fraction(0))
    total = str(total.numerator) if total.denominator == 1 else f"{total.numerator}/{total.denominator}"
    return [str(sum(1 for ln in lines if DECIDE.search(ln))), total,
            ",".join(f"{k}:{negs[k]}" for k in sorted(negs)) or "-",
            ",".join(w.lower() for w in DECIDE.findall(note)) or "-"]


def parts(text):
    """(note text, stored values or None)."""
    lines = text.rstrip("\n").split("\n")
    if lines and lines[-1].startswith(TAG):
        vals = dict(p.split("=", 1) for p in lines[-1][len(TAG):].split() if "=" in p)
        return "\n".join(lines[:-1]) + "\n", [vals.get(n) for n in NAMES]
    return text if text.endswith("\n") else text + "\n", None


def cli(argv):
    if len(argv) != 2 or argv[0] not in ("add", "verify"):
        print(__doc__)
        return 2
    try:
        text = open(argv[1], encoding="utf-8").read()
    except OSError as err:
        print(f"cannot read: {err}")
        return 2
    note, stored = parts(text)
    now = measure(note)
    line = TAG + " ".join(f"{n}={v}" for n, v in zip(NAMES, now))
    if argv[0] == "add":
        open(argv[1], "w", encoding="utf-8").write(note + line + "\n")
        print(line)
        return 0
    if stored is None:
        print("no check line")
        return 2
    bad = [f"{n} was {o}, is now {v}" for n, o, v in zip(NAMES, stored, now) if o != v]
    print("CHANGED: " + "; ".join(bad) if bad else "OK: matches its check line")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(cli(sys.argv[1:]))
