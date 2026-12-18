"""Check that each line of a quotes file appears verbatim in a source file.
Usage: python3 -I check_quotes.py SOURCE QUOTES   (a leading '- ', '* ' or quote marks on a quote line are stripped)
Exit 0 if all found, 1 if any is made up, 2 on bad usage."""
import re
import sys

TR = {ord(c): "'" for c in "\u2018\u2019"}
TR.update({ord(c): '"' for c in "\u201c\u201d"})


def norm(t):
    return re.sub(r"\s+", " ", t.translate(TR)).strip().lower()


def clean(line):
    line = re.sub(r"^\s*(?:[-*\u2022]|\d+[.)])\s+", "", line).strip()
    return line.strip("\"'")


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    src = norm(open(argv[1], encoding="utf-8", errors="replace").read())
    bad = 0
    total = 0
    for raw in open(argv[2], encoding="utf-8", errors="replace"):
        q = clean(raw)
        if not q:
            continue
        total += 1
        ok = norm(q) in src
        bad += not ok
        print(("OK       " if ok else "MADE UP  ") + q[:100])
    print(f"{total - bad} of {total} quotes found verbatim")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
