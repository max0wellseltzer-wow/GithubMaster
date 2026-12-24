"""Mask secrets in text. Usage: python3 -I scrub.py FILE|- [--names "A,B"] [--scan]
Default: print masked text on stdout, counts per kind on stderr.
--scan: print nothing masked; print CLEAN (exit 0) or the kinds still found (exit 1). Never prints a secret."""
import re
import sys

RULES = [
    ("KEY", r"\b(?:sk-[A-Za-z0-9_\-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9\-]{10,}|AIza[0-9A-Za-z_\-]{30,})"),
    ("KEY", r"(?i)(?<![^\W_])(?:api[_-]?key|token|secret|passw(?:or)?d|pwd)(?:[_-](?!(?:count|limit|type|usage|policy|length|rounds)\b)[\w-]*)?[\"']?\s*[:=]\s*[\"']?[^\s\"',;]{6,}"),
    ("EMAIL", r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}"),
    ("PATH", r"(?:/home/|/Users/)[^/\s\"']+|[A-Za-z]:\\Users\\[^\\\s\"']+"),
    ("SEED-PHRASE", r"(?:\b[a-z]{3,8}\b[ ]+){11,}\b[a-z]{3,8}\b"),
]


def build(names):
    rules = [(k, re.compile(p)) for k, p in RULES]
    for n in names:
        if n.strip():
            rules.append(("NAME", re.compile(re.escape(n.strip()), re.I)))
    return rules


def scrub(text, rules):
    counts = {}
    for kind, rx in rules:
        text, n = rx.subn("[" + kind + "]", text)
        if n:
            counts[kind] = counts.get(kind, 0) + n
    return text, counts


def main(argv):
    args = argv[1:]
    names, scan = [], False
    if "--names" in args:
        i = args.index("--names")
        names = args[i + 1].split(",")
        del args[i:i + 2]
    if "--scan" in args:
        scan = True
        args.remove("--scan")
    if len(args) != 1:
        print(__doc__)
        return 2
    text = sys.stdin.read() if args[0] == "-" else open(args[0], encoding="utf-8", errors="replace").read()
    out, counts = scrub(text, build(names))
    if scan:
        # tags we wrote ourselves are not leftovers: scan the text, not the masked copy
        _, found = scrub(re.sub(r"\[(?:KEY|EMAIL|PATH|SEED-PHRASE|NAME)\]", "", text), build(names))
        if found:
            print("FOUND: " + ", ".join(f"{k} x{v}" for k, v in found.items()))
            return 1
        print("CLEAN")
        return 0
    sys.stdout.write(out)
    print("masked: " + (", ".join(f"{k} x{v}" for k, v in counts.items()) or "nothing"), file=sys.stderr)
    return 0


if __name__ == "__main__":
    if {"-h", "--help"} & set(sys.argv[1:]):
        sys.exit(print(__doc__))
    try:
        sys.exit(main(sys.argv))
    except OSError as e:
        sys.exit(f"scrub: {e.strerror}: {e.filename}\nusage: python3 -I scrub.py FILE|- [--names \"A,B\"] [--scan]")
